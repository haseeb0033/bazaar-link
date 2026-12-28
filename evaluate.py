"""Synthetic stress suite. Use separate brand families for tuning and reporting."""
import json
from link import reconcile, similarity, parse


def fixture(brands):
    ref, rows, target = {}, {}, {}
    for b in brands:
        for k, (item, size) in enumerate([
                ("Milk", "1 L"), ("Milk", "2x500ml"), ("Rice", "1kg"),
                ("Sugar", "1kg"), ("Salt", "1kg"), ("Red Chilli", "100g"),
                ("Tea", "500g"), ("Tea Gold", "500g"), ("Flour", "5kg")]):
            ref[f"{b}-{k}"] = f"{b} {item} {size}"
        noisy = b[:2] + b[3:]
        for i, (title, k) in enumerate([
                (f"Doodh {b} 1000ml", 0), (f"{b} milk 2 x 500ml", 1),
                (f"{b} chawal 1000g", 2), (f"{noisy} sugar 1 kg", 3),
                (f"{b} namak 1kg", 4), (f"Laal mirch {noisy} 100gm", 5),
                (f"{b} premium tea 500g", 6), (f"Gold chai {b} 500gm", 7),
                (f"{noisy} whole wheat atta 5kg", 8),
                (f"{b} beans 1kg", None), (f"{b} milk 500ml", None),
                (f"{b} tea", None), (f"{b} lactose free milk 1l", None)]):
            key = f"line-{len(rows)}"
            rows[key] = title
            target[key] = None if k is None else f"{b}-{k}"
    return ref, rows, target


def baseline(ref, rows, floor):
    names = list(ref)
    scores = similarity(list(ref.values()), list(rows.values()), analyzer="char_wb", ngram_range=(2, 5))
    result = {}
    for (key, title), values in zip(rows.items(), scores):
        pack = parse(title)[1]
        viable = [i for i, r in enumerate(ref.values()) if pack and pack == parse(r)[1]]
        j = max(viable, key=values.__getitem__) if viable else None
        result[key] = names[j] if j is not None and values[j] > floor else None
    return result


def pipeline(ref, rows, floor):
    return {r["row"]: r["suggestion"] for r in reconcile(ref, rows, floor)}


def measure(method, batch, floor):
    ref, rows, target = batch
    pred = method(ref, rows, floor)
    correct = sum(v is not None and v == target[k] for k, v in pred.items())
    wrong = sum(v is not None and v != target[k] for k, v in pred.items())
    return dict(correct=correct, wrong=wrong, deferred=len(rows)-correct-wrong,
                utility=correct-4*wrong)


if __name__ == "__main__":
    dev = fixture("Amberfield Pebbleton Greenvale Moonbank".split())
    test = fixture("Rivermint Copperlake Mapleford Pinebrook Winterhill Stonecrest".split())
    for method in [baseline, pipeline]:
        scores = {t: measure(method, dev, t) for t in [.4, .5, .55, .6, .7, .8, .9]}
        best = max(scores, key=lambda t: (scores[t]["utility"], t))
        print(json.dumps(dict(method=method.__name__, cutoff=best, dev=scores[best],
                              test=measure(method, test, best))))
