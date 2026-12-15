# GLM-5.4 across two interfaces

[🇺🇸 English](README.md) | [🇨🇳 中文说明](README.zh-CN.md) · [Main study](../../README.md)

**Direct Chat Completions solved 234/420. Claude Code solved 211/420.** Both routes returned the same model ID. The direct route gained 56 solutions and lost 33 on matched questions and prompts.

![GLM-5.4 correct answers and output limits](../../figures/05_glm54_routes.png)

Direct minus client accuracy was +5.48 percentage points (pp), with a paired 95% bootstrap interval of [+1.67, +9.29]. The direct route reached the output limit 128 times and the client 129 times. Among the 265 pairs that both finished with visible answers, the direct route gained 43 and lost 27.

## 1. Does the prompt advantage change?

| Prompt | Client / 60 | Direct / 60 | Net | Client cutoffs | Direct cutoffs |
|---|---:|---:|---:|---:|---:|
| A · Basic | 30 | 30 | +0 | 21 | 20 |
| B · General | 31 | 35 | +4 | 19 | 16 |
| C · Resource bounds | 29 | 32 | +3 | 20 | 16 |
| D · Dependency cue replaced | 26 | 35 | +9 | 18 | 19 |
| E · Composition cue replaced | 32 | 34 | +2 | 16 | 19 |
| F · Bound block replaced | 31 | 33 | +2 | 17 | 19 |
| G · Rewrite | 32 | 35 | +3 | 18 | 19 |

The C minus B gap was -3.33 pp with Claude Code and -5.00 pp through the direct API. The change in this gap was **-1.67 [-20.00, +16.67] pp**. A positive value means C gained ground on B in the direct run.

| Contrast | Client (pp) | Direct (pp) | Change [95% interval] |
|---|---:|---:|---:|
| C − B | -3.33 | -5.00 | -1.67 [-20.00, +16.67] |
| C − A | -1.67 | +3.33 | +5.00 [-5.00, +15.00] |
| C − D | +5.00 | -5.00 | -10.00 [-21.67, +3.33] |
| C − E | -5.00 | -3.33 | +1.67 [-11.67, +15.00] |
| C − F | -3.33 | -1.67 | +1.67 [-13.33, +16.67] |
| G − C | +5.00 | +5.00 | +0.00 [-13.33, +13.33] |

## 2. Where did the scores change?

| Task | Pairs | Client correct | Direct correct | Gains | Losses |
|---|---:|---:|---:|---:|---:|
| Coupled switches | 84 | 0 | 3 | 3 | 0 |
| Color transitions | 84 | 72 | 78 | 12 | 6 |
| Exact jug states | 84 | 13 | 20 | 14 | 7 |
| Resource allocation | 42 | 34 | 39 | 7 | 2 |
| Coverage triplets | 126 | 92 | 94 | 20 | 18 |

One pair is one question under one prompt. The seven prompts share the same 60 questions.

## 3. How much did the two routes use?

| Route | Calls | Input | Output | Reasoning | Total | USD equivalent |
|---|---:|---:|---:|---:|---:|---:|
| Test · Claude Code | 420 | 130,950 | 1,314,371 | — | 1,445,321 | $5.9664 |
| Test · Direct | 420 | 118,854 | 1,273,271 | 1,271,451 | 1,392,125 | $5.7673 |
| Development · Claude Code | 20 | 4,972 | 68,840 | — | 73,812 | $0.3099 |
| Development · Direct | 20 | 4,396 | 61,169 | 61,059 | 65,565 | $0.2753 |
| All · Claude Code | 440 | 135,922 | 1,383,211 | — | 1,519,133 | $6.2763 |
| All · Direct | 440 | 123,250 | 1,334,440 | 1,332,510 | 1,457,690 | $6.0426 |

Test token use changed by -3.68% overall. The input difference was -12,096 tokens and the output difference was -41,100. Reasoning is included in output. A dash means the interface did not expose a complete breakdown.

Both used the same Z.AI Coding Plan. [Published API rates](https://docs.z.ai/guides/overview/pricing) were $1.40 per million regular input tokens, $0.26 for cache reads and $4.40 for output. Missing cache counts receive no discount. Dollar figures are equivalents only. Subscription deductions and invoices were not observed.

## Methods and limits

Each route ran A on the [same 20 development items](../../data/round2/dev3.json). The client scored 10/20 and the direct API 11/20. Each then used the [same 60 held-out items](../../data/round2/test.json) under all [seven prompts](../../PROMPTS.md). Development responses are excluded from the 420 pairs.

The direct request sent the full task as one user message over Chat Completions. Claude Code 2.1.284 used the Anthropic-compatible Messages endpoint, placed the opening instruction in the system message and supplied client identity, metadata and date. The task hashes match after reconstructing the base text. They do not imply identical network payloads. Both routes used low reasoning effort, an 8,192-token ceiling, no tools and separate single-turn contexts.

There is one observation per cell. The client run came first. The protocol, message framing and collection time changed together, so the difference cannot be attributed to any single wrapper or to the underlying model. Intervals use the main study's 20,000 paired bootstrap draws across 48 clusters. All prompts and both routes stay together for each sampled item. These comparisons are exploratory. A nonempty response with a normal finish counts as delivered even if its answer is wrong. Truncations without an answer and empty stops score zero.

## Reproduce the comparison

From the repository root, with dependencies installed, run the following offline.

~~~bash
python glm54_compare.py
~~~

[Responses](../../data/glm54/responses.csv) · [Review notes](../../data/glm54/review.json) · [Pairs](pairs.csv) · [Usage](usage.csv) · [Routes](routes.csv) · [Prompts](prompts.csv) · [Interactions](interactions.csv) · [SVG](../../figures/05_glm54_routes.svg)
