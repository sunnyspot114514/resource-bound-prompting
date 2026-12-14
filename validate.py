"""Independent offline checks for this release. Does not make any network requests."""

import hashlib
import json
import re
from collections import Counter, deque
from decimal import Decimal as D
from itertools import combinations, product

from analyze import ARMS, MODELS, ROOT, inputs, load, read

IDS = {
    "astra": "gpt-6.3-astra",
    "deepseek": "deepseek-flash",
    "kimi": "k3.1-pro",
    "minimax": "MiniMax-M4",
}
DEV = {
    1: {"dev": MODELS[1]},
    2: {
        "dev1": ("astra", "deepseek", "minimax"),
        "dev2": ("astra",),
        "dev3": ("astra", "deepseek", "minimax"),
    },
}


def volume_after(caps, moves):
    state = [0, 0, 0]
    for step in moves:
        assert re.fullmatch(r"(?:fill|empty) [ABC]|pour [ABC]->[ABC]", step)
        op, labels = step.split()
        i = "ABC".index(labels[0])
        if op == "fill":
            state[i] = caps[i]
        elif op == "empty":
            state[i] = 0
        else:
            j = "ABC".index(labels[-1])
            assert i != j
            volume = state[i] + state[j]
            state[j] = min(volume, caps[j])
            state[i] = volume - state[j]
    return state


def shortest(caps, goal):
    start = (0, 0, 0)
    queue = deque([(start, 0)])
    seen = {start}
    while queue:
        v, d = queue.popleft()
        if goal(v):
            return d
        for i in range(3):
            candidates = [v[:i] + (x,) + v[i + 1 :] for x in (0, caps[i])]
            for j in range(3):
                if i == j:
                    continue
                w = min(v[i], caps[j] - v[j])
                t = list(v)
                t[i] -= w
                t[j] += w
                candidates.append(tuple(t))
            for t in candidates:
                if t not in seen:
                    queue.append((t, d + 1))
                    seen.add(t)
    raise AssertionError("Unreachable jug target")


def reference(n, q):
    # Round 1 benchmark labels are retained as published. Only generated items have a solver.
    gold = q["gold"]
    if n == 1:
        if q["kind"] == "jugs":
            assert (
                shortest(gold["jug_capacities"], lambda v: gold["target"] in v)
                == gold["min_moves"]
            )
        return
    t, d = q["task"], q["data"]
    if t == "jugs":
        assert (
            shortest(d["caps"], lambda v: list(v) == d["goal"])
            == gold["shortest"]
            <= d["limit"]
        )
        assert volume_after(d["caps"], gold["certificate"]) == d["goal"]
    elif t in ("switch_cost", "panels"):
        # Positive fees make pressing the same button twice redundant.
        prices = d.get("prices", [1] * len(d["masks"]))
        dist = {0: 0}
        for m, price in zip(d["masks"], prices):
            for z, value in list(dist.items()):
                dist[z ^ m] = min(dist.get(z ^ m, float("inf")), value + price)
        if t == "panels":
            assert (d["target"] in dist) == (gold == "yes")
        else:
            assert dist[d["target"]] == int(gold)
    elif t == "colors":
        states = {tuple(d["start"])}
        for _ in range(d["limit"]):
            # One layer per move. States reached here cannot move until the next iteration.
            for v in states.copy():
                for i, j in combinations(range(3), 2):
                    if v[i] and v[j]:
                        w = list(v)
                        w[i] -= 1
                        w[j] -= 1
                        w[3 - i - j] += 2
                        states.add(tuple(w))
        assert (tuple(d["goal"]) in states) == (gold == "yes")
    elif t == "packing":
        offers = d["offers"]

        def feasible(counts):
            return all(
                sum(k * o[i] for k, o in zip(counts, offers)) <= cap
                for i, cap in enumerate(d["cap"])
            )

        scores = (
            sum(k * o[3] for k, o in zip(counts, offers))
            for counts in product(*(range(o[4] + 1) for o in offers))
            if feasible(counts)
        )
        assert max(scores) == int(gold)
    else:
        assert t == "cover_" + d["mode"]
        # Buying one function at a time permits reuse of the same offer.
        if d["mode"] == "single":
            value = sum(
                min(price for price, m in d["offers"] if m >> i & 1)
                for i in range(d["n"])
            )
        else:
            dist = {0: 0}
            for price, m in d["offers"]:
                for z, cost in list(dist.items()):
                    dist[z | m] = min(dist.get(z | m, float("inf")), cost + price)
            value = dist[2 ** d["n"] - 1]
        assert value == int(gold)


def grade(n, q, r):
    # Every final answer in this release is either a scalar or a canonical move list.
    s = r["answer"].strip()
    if not s:
        assert r["finish"] in ("length", "incomplete")
        return "truncated"
    assert r["finish"] in ("stop", "completed")
    if q["kind"] != "jugs":
        assert re.fullmatch(
            "yes|no" if q["kind"] == "bool" else "[0-9]+", s, re.IGNORECASE
        )
        return (
            "correct"
            if s.lower() == q["gold"]
            else ("wrong" if n == 1 else "wrong_value")
        )
    if s.upper() == "IMPOSSIBLE":
        return "false_impossible"
    moves = json.loads(s)
    assert isinstance(moves, list)
    if n == 1:
        g = q["gold"]
        ok = g["target"] in volume_after(g["jug_capacities"], moves)
    else:
        d = q["data"]
        ok = volume_after(d["caps"], moves) == d["goal"]
        if len(moves) > d["limit"]:
            return "over_limit"
    return "correct" if ok else "wrong_state"


def check_price(r):
    i, h, w, o = [D(r[k] or 0) for k in ("input", "cached", "writes", "output")]
    ordinary, hit, write, out = {
        "astra": ("8", ".4", "10", "40"),
        "deepseek": ("1", ".02", "0", "4"),
        "kimi": ("13", "1.3", "0", "68"),
        "minimax": ("5", ".3", "0", "20"),
    }[r["model"]]
    assert i >= h + w and h >= 0 and w >= 0 and o >= r["reasoning"] >= 0
    value = ((i - h - w) * D(ordinary) + h * D(hit) + w * D(write) + o * D(out)) / 10**6
    assert value == D(r["price"]) and r["total"] == i + o
    assert r["currency"] == ("USD" if r["model"] == "astra" else "CNY")


def validate(n):
    specs, rows = inputs(n)
    keyset = set()
    expected = set()
    for phase, spec in specs.items():
        questions = spec["items"]
        assert len(questions) == (60 if phase == "test" else 3 if n == 1 else 20)
        for q in questions:
            assert q["question"] not in keyset
            keyset.add(q["question"])
            reference(n, q)
        models = MODELS[n] if phase == "test" else DEV[n][phase]
        arms = ARMS[n] if phase == "test" else "A"
        expected.update(
            (phase, p, q["id"], a) for p in models for q in questions for a in arms
        )
    observed = {(r["phase"], r["model"], r["id"], r["arm"]) for r in rows}
    assert observed == expected and len(observed) == len(rows)
    for r in rows:
        spec = specs[r["phase"]]
        q = next(x for x in spec["items"] if x["id"] == r["id"])
        fragments = [
            "Solve the following problem.",
            spec["arms"][r["arm"]],
            q["question"],
            spec["formats"][q["kind"]],
        ]
        text = "\n\n".join(filter(None, fragments))
        digest = hashlib.sha256(text.encode()).hexdigest()
        assert (
            digest == r["request_sha256"] == spec["prompts_sha256"][q["id"]][r["arm"]]
        )
        assert r["model_id"] == IDS[r["model"]] and r["effort"] == "low"
        assert r["cap"] == (6144 if n == 1 or r["phase"] == "dev1" else 8192)
        assert grade(n, q, r) == r["score_reason"], (q["id"], r["arm"])
        assert r["hit"] == (r["score_reason"] == "correct")
        check_price(r)
    out = ROOT / "results" / f"round{n}"
    pairs = read(out / "pairs.csv")
    by_key = {(r["model"], r["id"], r["arm"]): r for r in rows if r["phase"] == "test"}
    for pair in pairs:
        for a in ARMS[n]:
            assert int(pair[a]) == by_key[pair["model"], pair["id"], a]["hit"]
    assert len(pairs) == 60 * len(MODELS[n])
    summary = load(out / "summary.json")
    assert sum(r["total"] for r in rows) == summary["all_tokens"]
    for c in summary["comparisons"]:
        a, b = c["contrast"]
        changes = Counter(int(r[a]) - int(r[b]) for r in pairs)
        assert (changes[1], changes[-1]) == (c["gains"], c["losses"])
    assert [sum(int(r[a]) for r in pairs) for a in ARMS[n]] == (
        [227, 224, 227] if n == 1 else [90, 85, 94, 92, 95, 92, 90]
    )
    if n == 2:
        assert specs["dev3"]["levels"] == specs["test"]["levels"]
        for p in MODELS[n]:
            hits = sum(
                r["hit"] for r in rows if r["phase"] == "dev3" and r["model"] == p
            )
            assert 10 <= hits <= 16
        assert len(read(out / "minimax_development.csv")) == 40
    print(f"Round {n}: {len(rows)} prompt hashes, outcomes and usage records verified.")
    return keyset


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O")
    for name, digest in load(ROOT / "data" / "hashes.json").items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest, name
    assert not (validate(1) & validate(2))
    print("All checks passed.")
