"""Read-only catalog reconciliation for two unique product lists."""
import argparse
import csv
import json
import re
import unicodedata
from decimal import Decimal
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment
from sklearn.feature_extraction.text import TfidfVectorizer

ALIASES = dict(cheeni="sugar", chini="sugar", namak="salt", doodh="milk",
               chawal="rice", atta="flour", chai="tea", tel="oil", laal="red",
               mirch="chilli", masoor="lentil", sabun="soap", haldi="turmeric")
UNITS = {"kg": ("g", 1000), "g": ("g", 1), "gm": ("g", 1),
         "l": ("ml", 1000), "litre": ("ml", 1000), "ml": ("ml", 1)}
PACK = re.compile(r"(?<![\w.])(?:(\d+)\s*[x×*]\s*)?(\d+(?:\.\d+)?)\s*(kg|gm|g|litre|ml|l)\b")


def parse(title):
    normalized = unicodedata.normalize("NFKC", title)
    if any(unicodedata.category(c)[0] in "LM" and not c.isascii() for c in normalized):
        return "", None
    text = normalized.casefold()
    hits = list(PACK.finditer(text))
    words = re.findall("[a-z]+", PACK.sub(" ", text))
    name = " ".join(ALIASES.get(w, w) for w in words)
    if len(hits) != 1 or re.search(r"\d", PACK.sub("", text)) or not name:
        return name, None
    count, amount, unit = hits[0].groups()
    base, factor = UNITS[unit]
    count = int(count or 1)
    size = Decimal(amount) * factor
    if count <= 0 or size <= 0:
        return name, None
    return name, (base, count, size)


def similarity(ref, query, **options):
    tf = TfidfVectorizer(**options)
    matrix = tf.fit_transform(ref)
    return (tf.transform(query) @ matrix.T).toarray()


def assign(scores, floor):
    # An independent dummy column per row makes abstention feasible.
    n, m = scores.shape
    weights = np.column_stack((scores, np.full((n, n), floor)))
    return linear_sum_assignment(weights, maximize=True)[1]


def qualifiers(name):
    compact = name.replace(" ", "")
    return tuple(tag in compact for tag in ("uht", "lactosefree", "lowfat"))


def reconcile(catalog, incoming, floor=.80, margin=.12):
    keys = list(catalog)
    ref, sizes = zip(*(parse(v) for v in catalog.values()))
    names, packs = zip(*(parse(v) for v in incoming.values()))
    if not any(ref):
        return [dict(row=k, candidates=[], reason="check catalog", suggestion=None)
                for k in incoming]
    chars = similarity(ref, names, analyzer="char_wb", ngram_range=(2, 5))
    words = similarity(ref, names, token_pattern=r"(?u)\b\w+\b")
    scores = .65 * chars + .35 * words
    allowed = np.array([[bool(p and p == s) for s in sizes] for p in packs])
    tags = np.asarray([qualifiers(n) for n in ref])
    for i, name in enumerate(names):
        allowed[i] &= (tags == qualifiers(name)).all(axis=1)
    scores[~allowed] = -1
    # Ambiguous rows must not reserve a SKU from a better match.
    ranked = np.argsort(-scores, axis=1, kind="stable")
    ready = scores.copy()
    results = []
    for i, row in enumerate(incoming):
        top = [j for j in ranked[i] if allowed[i, j]][:2]
        candidates = [(keys[j], round(float(scores[i, j]), 4)) for j in top]
        reason = None
        if not packs[i]:
            reason = "check name or pack"
        elif not top:
            reason = "no compatible pack" if packs[i] not in sizes else "check qualifiers"
        elif scores[i, top[0]] <= floor:
            reason = "weak match"
        elif len(top) > 1 and scores[i, top[0]] - scores[i, top[1]] < margin:
            reason = "ambiguous"
        if reason:
            ready[i] = -1
        results.append(dict(row=row, candidates=candidates, reason=reason, suggestion=None))
    for i, j in enumerate(assign(ready, floor)):
        if results[i]["reason"]:
            continue
        if j < len(keys) and np.sum(ready[:, j] >= ready[i, j] - margin) > 1:
            results[i]["reason"] = "competing rows"
            continue
        if j != ranked[i, 0] or j >= len(keys):
            results[i]["reason"] = "competing rows"
        else:
            results[i].update(suggestion=keys[j], reason="verify suggestion")
    return results


def read(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        if next(reader, []) != ["id", "title"]:
            raise ValueError("Expected id,title header")
        rows = {}
        for i, fields in enumerate(reader, 2):
            if len(fields) != 2 or not fields[0].strip() or fields[0].strip() in rows:
                raise ValueError(f"Check ID or columns at record {i}")
            rows[fields[0].strip()] = fields[1]
        if not 1 <= len(rows) <= 2000:
            raise ValueError("Expected 1 to 2000 rows per file")
        return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog")
    parser.add_argument("incoming")
    args = parser.parse_args()
    try:
        print(json.dumps(reconcile(read(args.catalog), read(args.incoming)), indent=2))
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))
