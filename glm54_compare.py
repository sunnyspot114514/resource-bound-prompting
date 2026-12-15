"""Reproduce the GLM-5.4 interface comparison offline, with the original Round 2 items."""

import hashlib
import json
import re
from decimal import Decimal

import numpy as np

from analyze import (
    ARMS,
    GROUPS,
    ROOT,
    TESTS,
    clusters,
    flip_p,
    load,
    member,
    read,
    resample,
    write,
)
from validate import reference, volume_after

SOURCE = ROOT / "data" / "glm54"
OUT = ROOT / "results" / "glm54"
ROUTES = ("claude_code", "direct")
TAGS = ARMS[2]
SPECS = {
    phase: load(ROOT / "data" / "round2" / (phase + ".json"))
    for phase in ("dev3", "test")
}
QUESTIONS = {q["id"]: q for spec in SPECS.values() for q in spec["items"]}


def digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def grade(q, row, reviews):
    text = row["answer"].strip()
    code = "|".join(row[k] for k in ("route", "phase", "id", "arm"))
    if code in reviews:
        review = reviews[code]
        assert digest(text) == review["sha256"]
        assert review["explanation"] and int(review["credit"]) in (0, 1)
        return int(review["credit"])
    if not text:
        assert row["finish"] in ("stop", "length")
        return 0
    if q["kind"] == "jugs":
        if text.lower() == "impossible":
            return 0
        moves = json.loads(text)
        assert isinstance(moves, list)
        d = q["data"]
        return int(
            volume_after(d["caps"], moves) == d["goal"] and len(moves) <= d["limit"]
        )
    assert re.fullmatch(
        "yes|no" if q["kind"] == "bool" else "[0-9]+", text, re.IGNORECASE
    ), code
    return int(text.lower() == q["gold"])


def verified():
    hashes = load(SOURCE / "hashes.json")
    for name, expected in hashes.items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == expected, name
    reviews = load(SOURCE / "review.json")
    for q in QUESTIONS.values():
        reference(2, q)
    rows = read(SOURCE / "responses.csv")
    expected = {
        (route, phase, qid, a)
        for route in ROUTES
        for phase, spec in SPECS.items()
        for qid, a in spec["plan"]
    }
    seen = set()
    for row in rows:
        key = tuple(row[k] for k in ("route", "phase", "id", "arm"))
        assert key in expected and key not in seen, key
        seen.add(key)
        _route, phase, qid, arm = key
        spec = SPECS[phase]
        q = QUESTIONS[qid]
        text = "\n\n".join(
            filter(
                None,
                [
                    "Solve the following problem.",
                    spec["arms"][arm],
                    q["question"],
                    spec["formats"][q["kind"]],
                ],
            )
        )
        assert digest(text) == row["prompt_sha256"] == spec["prompts_sha256"][qid][arm]
        assert row["model_id"] == "glm-5.4"
        row["hit"] = grade(q, row, reviews)
        assert row["hit"] == int(row["correct"]), key
        row["cut"] = int(row["finish"] == "length")
        row["delivered"] = int(not row["cut"] and bool(row["answer"].strip()))
        for name in ("input", "output", "total"):
            row[name] = int(row[name])
        assert row["input"] + row["output"] == row["total"]
        if row["reasoning"]:
            row["reasoning"] = int(row["reasoning"])
            assert 0 <= row["reasoning"] <= row["output"]
        hit = int(row["cached"] or 0)
        assert 0 <= hit <= row["input"]
        amount = (140 * row["input"] - 114 * hit + 440 * row["output"]) / D(100000000)
        assert amount == D(row["equivalent_usd"])
    assert seen == expected and len(seen) == 880
    assert set(reviews).issubset({"|".join(key) for key in seen})
    return rows


D = Decimal


def summarize(rows):
    sums = {k: sum(r[k] for r in rows) for k in ("input", "output", "total")}
    rt = (
        sum(r["reasoning"] for r in rows)
        if all(r["reasoning"] != "" for r in rows)
        else ""
    )
    return dict(
        n=len(rows),
        correct=sum(r["hit"] for r in rows),
        accuracy_pct=round(100 * sum(r["hit"] for r in rows) / len(rows), 4),
        truncated=sum(r["cut"] for r in rows),
        empty_stop=sum(not r["cut"] and not r["delivered"] for r in rows),
        **sums,
        reasoning=rt,
        known_cache_hits=sum(int(r["cached"] or 0) for r in rows),
        missing_cache_count=sum(r["cached"] == "" for r in rows),
        equivalent_usd=str(sum(D(r["equivalent_usd"]) for r in rows)),
    )


def inference(qs, changes, denom, draws):
    # Each entry is the sum of within-question changes across the included arms.
    # The same bootstrap indices are used for both routes and all arms.
    v = np.array(changes, dtype=np.int64)
    out = {
        "delta_pp": round(100 * int(v.sum()) / denom, 4),
        "low_pp": "",
        "high_pp": "",
        "sign_flip_p": "",
    }
    if draws is not None:
        distribution = v[draws].sum(axis=1) * 100 / denom
        units = [
            int(v[ix].sum())
            for group in clusters(2, qs).values()
            for ix in group.values()
        ]
        lo, hi = np.percentile(distribution, [2.5, 97.5])
        out.update(
            low_pp=round(float(lo), 4),
            high_pp=round(float(hi), 4),
            sign_flip_p=flip_p(units),
        )
    return out


def paired(qs, code, getpair, draws):
    cells = []
    per_question = []
    for q in qs:
        pairs = getpair(q["id"])
        cells.extend(pairs)
        per_question.append(sum(x["hit"] - y["hit"] for x, y in pairs))
    n = len(cells)
    common = [(x, y) for x, y in cells if x["delivered"] and y["delivered"]]

    def gains(pairs):
        return sum(x["hit"] > y["hit"] for x, y in pairs)

    def losses(pairs):
        return sum(x["hit"] < y["hit"] for x, y in pairs)

    return dict(
        contrast=code,
        n=n,
        first=sum(x["hit"] for x, _ in cells),
        second=sum(y["hit"] for _, y in cells),
        gains=gains(cells),
        losses=losses(cells),
        net=gains(cells) - losses(cells),
        **inference(qs, per_question, n, draws),
        delivered_both=len(common),
        delivered_gains=gains(common),
        delivered_losses=losses(common),
        cut_first_only=sum(x["cut"] and not y["cut"] for x, y in cells),
        cut_second_only=sum(y["cut"] and not x["cut"] for x, y in cells),
        cut_both=sum(x["cut"] and y["cut"] for x, y in cells),
    )


def calculate(rows):
    items = SPECS["test"]["items"]
    draws = resample(2, items)
    idx = {(r["route"], r["id"], r["arm"]): r for r in rows if r["phase"] == "test"}
    assert len(idx) == 840
    usage = []
    pairs = []
    route_comps = []
    contrasts = []
    interactions = []
    for route in ROUTES:
        for phase in ("dev3", "test", "combined"):
            for arm in ["all", *TAGS] if phase == "test" else ["all"]:
                subset = [
                    r
                    for r in rows
                    if r["route"] == route
                    and (phase == "combined" or r["phase"] == phase)
                    and (arm == "all" or r["arm"] == arm)
                ]
                usage.append(
                    dict(route=route, phase=phase, arm=arm, **summarize(subset))
                )
    for q in items:
        for a in TAGS:
            cli, direct = [idx[r, q["id"], a] for r in ROUTES]
            pairs.append(
                {
                    "id": q["id"],
                    "task": q["task"],
                    "cluster": q["cluster"],
                    "arm": a,
                    "client_correct": cli["hit"],
                    "direct_correct": direct["hit"],
                    "gain": direct["hit"] - cli["hit"],
                    "client_truncated": cli["cut"],
                    "direct_truncated": direct["cut"],
                    "both_delivered": int(cli["delivered"] and direct["delivered"]),
                    "client_tokens": cli["total"],
                    "direct_tokens": direct["total"],
                    "delta_input": direct["input"] - cli["input"],
                    "delta_output": direct["output"] - cli["output"],
                }
            )
    for task in GROUPS[2]:
        qs = [q for q in items if member(q, task)]
        sample = draws if task == "all" else None
        for tag in ["all", *TAGS]:
            subset = TAGS if tag == "all" else tag

            def routes(key, subset=subset):
                return [
                    (idx["direct", key, a], idx["claude_code", key, a]) for a in subset
                ]

            route_comps.append(
                dict(task=task, arm=tag, **paired(qs, "direct-client", routes, sample))
            )
        for a, b in TESTS[2]:
            for route in ROUTES:

                def prompts(key, route=route, a=a, b=b):
                    return [(idx[route, key, a], idx[route, key, b])]

                contrasts.append(
                    dict(task=task, route=route, **paired(qs, a + b, prompts, sample))
                )
            diffs = []
            for q in qs:

                def delta(route, qid=q["id"], a=a, b=b):
                    return idx[route, qid, a]["hit"] - idx[route, qid, b]["hit"]

                diffs.append(delta("direct") - delta("claude_code"))
            interactions.append(
                dict(
                    task=task,
                    contrast=a + b,
                    n_questions=len(qs),
                    net_delta=sum(diffs),
                    **inference(qs, diffs, len(qs), sample),
                )
            )
    return {
        "usage": usage,
        "pairs": pairs,
        "routes": route_comps,
        "prompts": contrasts,
        "interactions": interactions,
    }


def main():
    if not __debug__:
        raise RuntimeError("Run without -O")
    rows = verified()
    tables = calculate(rows)
    OUT.mkdir(exist_ok=True, parents=True)
    for tag, content in tables.items():
        write(OUT / (tag + ".csv"), content)
    from glm54_docs import render
    from plot_glm54 import draw

    draw(tables)
    render(tables)
    print("Verified 880 responses and 420 matched test pairs.")
    print(tables["routes"][0])
    print(tables["interactions"][0])


if __name__ == "__main__":
    main()
