"""Regenerate all public result tables from the two frozen response ledgers."""

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
MODELS = {1: ("kimi", "minimax", "deepseek", "astra"), 2: ("deepseek", "astra")}
LABELS = {
    "kimi": "Kimi K3.1 Pro",
    "minimax": "MiniMax M4",
    "deepseek": "DeepSeek V4.1 Flash 1214",
    "astra": "GPT-6.3 Astra",
    "all": "All models",
}
ARMS = {1: "ABC", 2: "ABCDEFG"}
TESTS = {
    1: ("CB", "CA", "BA"),
    2: ("CB", "CA", "BA", "CD", "CE", "CF", "GC", "GA", "GB"),
}
GROUPS = {
    1: (
        "all",
        "acp",
        "jugs",
        "unpuzzles",
        "reach",
        "areach",
        "land",
        "original",
        "unpuzzle",
        "shifted_unpuzzle",
    ),
    2: (
        "all",
        "switch_cost",
        "colors",
        "jugs",
        "packing",
        "cover",
        "cover_single",
        "cover_shared",
        "cover_shift",
    ),
}


def load(path):
    return json.loads(path.read_text(encoding="utf8"))


def read(path):
    with path.open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def write(path, rows):
    with path.open("w", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def inputs(n):
    base = ROOT / "data" / f"round{n}"
    if n == 1:
        src = load(base / "design.json")
        specs = {"test": src, "dev": dict(src, items=src["dev"])}
    else:
        specs = {
            k: load(base / (k + ".json")) for k in ("dev1", "dev2", "dev3", "test")
        }
    rows = read(base / "responses.csv")
    for r in rows:
        assert r["correct"] in ("True", "False")
        r["hit"] = int(r["correct"] == "True")
        r["cut"] = int(r["score_reason"] == "truncated")
        for k in ("input", "output", "reasoning", "total", "writes", "cap"):
            r[k] = int(r[k])
    return specs, rows


def member(q, g):
    return g in ("all", q["task"], q.get("group")) or (
        g == "cover" and q["task"].startswith("cover_")
    )


def clusters(n, items):
    bins = defaultdict(lambda: defaultdict(list))
    for i, q in enumerate(items):
        if n == 1:
            if q["group"] == "unpuzzles":
                block, key = "un", q["family"]
            else:
                block, key = (q["task"], str(q.get("difficulty", q["gold"]))), q["id"]
        else:
            block, key = (q["task"].split("_")[0], q["level"]), q["cluster"]
        bins[block][key].append(i)
    return bins


def resample(n, items):
    # Keep each triplet intact. Indexing by item synchronizes the draws across models.
    rng = np.random.default_rng({1: 20261215, 2: 2026121502}[n])
    blocks = []
    for group in clusters(n, items).values():
        indexes = np.array(list(group.values()), dtype=int)
        picks = rng.integers(len(indexes), size=(20000, len(indexes)))
        blocks.append(indexes[picks].reshape(20000, -1))
    return np.concatenate(blocks, axis=1)


def flip_p(diffs):
    """Exact two-sided test conditional on exchangeable signs at the cluster level."""
    counts = Counter({0: 1})
    for v in diffs:
        if not v:
            continue
        nxt = Counter()
        for s, k in counts.items():
            nxt[s - v] += k
            nxt[s + v] += k
        counts = nxt
    threshold = abs(sum(diffs))
    return sum(k for s, k in counts.items() if abs(s) >= threshold) / sum(
        counts.values()
    )


def compare(n, ps, items, idx, ab, draws):
    first, second = ab
    unit_deltas = Counter()
    hits = [0, 0]
    tokens = [0, 0]
    by_item = []
    changes = Counter()
    complete = Counter()
    for q in items:
        delta = 0
        for p in ps:
            a, b = (idx[p, q["id"], tag] for tag in ab)
            for i, r in enumerate((a, b)):
                hits[i] += r["hit"]
                tokens[i] += r["total"]
            d = a["hit"] - b["hit"]
            changes[d] += 1
            delta += d
            if not a["cut"] and not b["cut"]:
                complete[d] += 1
        by_item.append(delta)
        key = q.get("family", q["id"]) if n == 1 else q["cluster"]
        unit_deltas[key] += delta
    count = sum(changes.values())
    net = changes[1] - changes[-1]
    assert net == hits[0] - hits[1]
    out = {
        "contrast": first + second,
        "n": count,
        "first": hits[0],
        "second": hits[1],
        "gains": changes[1],
        "losses": changes[-1],
        "net": net,
        "delta_pp": round(100 * net / count, 4),
        "token_change_pct": round(100 * (tokens[0] / tokens[1] - 1), 4),
        "both_finished": sum(complete.values()),
        "finished_gains": complete[1],
        "finished_losses": complete[-1],
        "clusters": len(unit_deltas),
        "low_pp": "",
        "high_pp": "",
        "sign_flip_p": "",
        "holm_p": "",
    }
    if draws is not None:
        values = np.array(by_item)[draws].sum(axis=1) * 100 / count
        lo, hi = np.percentile(values, [2.5, 97.5])
        out.update(
            low_pp=round(float(lo), 4),
            high_pp=round(float(hi), 4),
            sign_flip_p=flip_p(list(unit_deltas.values())),
        )
    return out


def aggregate(rs):
    return dict(
        n=len(rs),
        correct=sum(r["hit"] for r in rs),
        accuracy_pct=round(100 * sum(r["hit"] for r in rs) / len(rs), 4),
        truncated=sum(r["cut"] for r in rs),
        **{k: sum(r[k] for r in rs) for k in ("input", "output", "reasoning", "total")},
    )


def analyze(n):
    specs, rows = inputs(n)
    out = ROOT / "results" / f"round{n}"
    out.mkdir(parents=True, exist_ok=True)
    items = specs["test"]["items"]
    models = MODELS[n]
    test = [r for r in rows if r["phase"] == "test"]
    idx = {(r["model"], r["id"], r["arm"]): r for r in test}
    assert len(idx) == len(test) == len(models) * len(items) * len(ARMS[n])
    draws = resample(n, items)
    contrasts = []
    scores = []
    pairs = []
    for p in (*models, "all"):
        ps = models if p == "all" else (p,)
        for group in GROUPS[n]:
            qs = [q for q in items if member(q, group)]
            group_rows = [
                dict(
                    model=p,
                    task=group,
                    **compare(n, ps, qs, idx, k, draws if group == "all" else None),
                )
                for k in TESTS[n]
            ]
            if group == "all" and n == 2:
                family = [r for r in group_rows if r["contrast"] in ("CD", "CE", "CF")]
                top = 0
                for rank, r in enumerate(
                    sorted(family, key=lambda x: x["sign_flip_p"])
                ):
                    top = max(top, min(1, (3 - rank) * r["sign_flip_p"]))
                    r["holm_p"] = top
            contrasts.extend(group_rows)
            for arm in ARMS[n]:
                rs = [idx[m, q["id"], arm] for m in ps for q in qs]
                scores.append(dict(model=p, task=group, arm=arm, **aggregate(rs)))
        if p != "all":
            for q in items:
                panel = {a: idx[p, q["id"], a] for a in ARMS[n]}
                pairs.append(
                    dict(
                        model=p,
                        id=q["id"],
                        task=q["task"],
                        cluster=q.get("cluster", q.get("family", q["id"])),
                        **{a: r["hit"] for a, r in panel.items()},
                        **{
                            a + b: panel[a]["hit"] - panel[b]["hit"]
                            for a, b in TESTS[n]
                        },
                        truncated_arms="".join(a for a, r in panel.items() if r["cut"]),
                    )
                )
    usage = []
    for p in sorted({r["model"] for r in rows}):
        single = [r for r in rows if r["model"] == p]
        for phase in [*sorted({r["phase"] for r in single}), "combined"]:
            for tag in ("all", *ARMS[n]) if phase == "test" else ("all",):
                rs = [
                    r
                    for r in single
                    if (phase == "combined" or r["phase"] == phase)
                    and (tag == "all" or r["arm"] == tag)
                ]
                usage.append(
                    dict(
                        model=p,
                        phase=phase,
                        arm=tag,
                        **aggregate(rs),
                        known_cache_hits=sum(int(r["cached"] or 0) for r in rs),
                        missing_cache_fields=sum(r["cached"] == "" for r in rs),
                        cache_writes=sum(r["writes"] for r in rs),
                        price=round(sum(float(r["price"]) for r in rs), 9),
                        currency=rs[0]["currency"],
                        basis=rs[0]["basis"],
                    )
                )
    for name, entries in (
        ("scores", scores),
        ("comparisons", contrasts),
        ("pairs", pairs),
        ("usage", usage),
    ):
        write(out / (name + ".csv"), entries)
    if n == 2:
        qmap = {q["id"]: q for spec in specs.values() for q in spec["items"]}
        mm = []
        for r in rows:
            if r["model"] != "minimax":
                continue
            q = qmap[r["id"]]
            gold = (
                q["gold"]
                if q["kind"] != "jugs"
                else f"Target {q['data']['goal']} within {q['data']['limit']} moves"
            )
            mm.append(
                dict(
                    phase=r["phase"],
                    id=q["id"],
                    task=q["task"],
                    question=q["question"],
                    reference=gold,
                    **{
                        k: r[k]
                        for k in (
                            "answer",
                            "score_reason",
                            "input",
                            "output",
                            "reasoning",
                            "total",
                            "cap",
                            "price",
                            "currency",
                            "basis",
                        )
                    },
                )
            )
        write(out / "minimax_development.csv", mm)
    summary = {
        "round": n,
        "models": models,
        "questions": len(items),
        "arms": ARMS[n],
        "clusters": sum(len(x) for x in clusters(n, items).values()),
        "test_calls": len(test),
        "development_calls": len(rows) - len(test),
        "test_tokens": sum(r["total"] for r in test),
        "all_tokens": sum(r["total"] for r in rows),
        "accuracy": [r for r in scores if r["task"] == "all" and r["model"] == "all"],
        "comparisons": [
            r for r in contrasts if r["task"] == "all" and r["model"] == "all"
        ],
    }
    (out / "summary.json").write_text(
        json.dumps(summary, indent=2, allow_nan=False) + "\n",
        encoding="utf8",
        newline="\n",
    )
    print(
        f"Round {n}: {len(test)} test calls, {len(rows) - len(test)} development calls."
    )
    print([(r["arm"], r["correct"], r["n"]) for r in summary["accuracy"]])


if __name__ == "__main__":
    analyze(1)
    analyze(2)
