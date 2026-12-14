# Data and analysis notes

[English overview](README.md) · [中文说明](README.zh-CN.md) · [Prompt texts](PROMPTS.md)

## Release scope

The snapshot covers the two completed comparisons from December 15, 2026. The 1,712 response rows comprise 1,560 test and 152 development calls. Test accuracy never includes development responses. The study used a single independent context for each model, question and prompt. There was no search tool, feedback from the verifier or second try after a scored response.

| Split | Questions | Models | Arms | Responses | Output cap |
|---|---:|---|---|---:|---:|
| Round 1 calibration | 3 | All four | A | 12 | 6,144 |
| Round 1 test | 60 | All four | A–C | 720 | 6,144 |
| Round 2 dev1 | 20 | Astra, DeepSeek, MiniMax | A | 60 | 6,144 |
| Round 2 dev2 | 20 | Astra | A | 20 | 8,192 |
| Round 2 dev3 | 20 | Astra, DeepSeek, MiniMax | A | 60 | 8,192 |
| Round 2 test | 60 | Astra, DeepSeek | A–G | 840 | 8,192 |

Round 1 had three one-off calibration questions. Round 2 targeted 50–80% baseline accuracy on development questions. We increased the token cap after the first batch and tried harder instances. Astra was still above the target in the second batch (17/20). For the third batch, the switch task changed from binary reachability to a minimum-cost problem. Astra reached 16/20, DeepSeek 15/20 and MiniMax 13/20. All seven MiniMax misses in dev3 were truncations. Only Astra and DeepSeek had complete Round 2 test panels at the snapshot cutoff. Development-only data cannot establish an effect of the strategy.

The two rounds contain different tasks. The panels share model names but are evaluated separately. The archived prompts and outputs support a fresh analysis without access to the original API accounts. A new API call may return a different answer.

## Files and fields

- [Round 1 manifest](data/round1/design.json) contains test items under `items` and the three calibration items under `dev`. [Upstream file hashes](data/round1/sources.json) identify the original data versions.
- [Round 2 development batches](data/round2/) and [test manifest](data/round2/test.json) store item parameters, generator seeds, the actual English questions, output instructions, scoring targets, arm assignments and message hashes. The test seed is 91021500 and the final development seed is 33021500.
- [Round 1 responses](data/round1/responses.csv) and [Round 2 responses](data/round2/responses.csv) contain one row per recorded completion. Join to a manifest on phase and item ID. The key is `phase, model, id, arm`. Round 1’s main phase is normalized to `test`.
- [Input checksums](data/hashes.json) cover the source files as stored. The Round 1 design SHA-256 is `cced718884bcc4095929970ad50112ecd16ba35cbdcd40e946a77c2fc7cda6da`. The Round 2 test SHA-256 is `f32d5a967d111fd61febd8bbd59dae3f8c654b835094d4c5c1784e3173676d05`.
- The ledgers exclude credentials, account identifiers, request timestamps, hidden reasoning and raw transport logs. A blank final answer with a length stop is a recorded failure at the output limit. Failed transport attempts have no score. The request digest covers the task text, including instructions, before API serialization.

| Field | Meaning |
|---|---|
| `model`, `model_id` | Short analysis label and returned API model name |
| `id`, `arm` | Item key and prompt assignment |
| `answer`, `finish` | Visible output after outer whitespace cleanup and termination reason |
| `correct`, `score_reason` | Success flag and verifier outcome |
| `input`, `cached`, `writes` | Total input, reported cache hits and cache writes |
| `output`, `reasoning`, `total` | Output including reasoning, reasoning subset, and input plus output |
| `price`, `currency`, `basis` | Estimated list price or subscription equivalent and currency |
| `effort`, `cap` | Requested reasoning effort and maximum output tokens |
| `request_sha256` | Digest of the assembled user message |

The results folders contain task and arm scores, question-level pairs, contrasts, token usage and summary JSON. In `pairs.csv`, each arm is an indicator. A two-letter column such as `CB` is the first indicator minus the second. Rows labeled `all` or `combined` are rollups. Avoid summing them together with their components.

## Verification rules

Round 1 uses 10 test items from each of ACPBench's Boolean reach, areach and land subsets, balanced by answer. It also uses 15 three-jug problems with minimum solution lengths of 6–13 moves and five complete Unpuzzles triplets. Benchmark answers follow the released labels. The script checks each jug instance and the states reached by the submitted moves.

Round 2 includes 12 coupled-switch problems, 12 bounded color transformations, 12 exact-state jug problems, six bounded integer allocation problems and six coverage triplets. Each triplet contains the single-item purchase rule, the shared purchase rule and an equivalent shared rule in another setting. The 18 questions enter the point estimate individually and stay together by family during resampling.

| Round 2 family | Reference and scoring |
|---|---|
| Switches | Minimize fees over joint bit masks. Each press toggles the same bits each time and costs a positive amount, so at most one press per button is necessary. |
| Colors | Explore reachable count triples up to the stated move budget, allowing an early stop. |
| Jugs | Verify the reference minimum by breadth-first search. Replay each submitted sequence and check the move limit and all three final volumes. Round 1 instead accepts the target in any jug, with no step cap. |
| Allocation | Enumerate integer recipe counts subject to all three stocks and copy limits. |
| Coverage | For separate purchases use the cheapest offer per function. For shared purchases minimize total cost over unions of covered sets. |

The Round 2 references were cross-checked before use with independent methods, including inverse state search and shortest paths. The offline validator re-solves the generated instances and replays the released answers. A different legal action sequence gets the same credit. No model judges are used. Only the answer forms actually present in this snapshot are parsed by the offline checker.

## Paired analysis

The primary comparison uses C minus B. A is the basic baseline. C minus D, E and F are replacements of specific cues, and G minus C is a separate rewrite. The group-level estimates average equally over the included model–question pairs. Positive differences favor the first arm. Missing final answers at the cap count as misses. The paired completion sensitivity check drops the pair if either arm was truncated.

For each of 20,000 bootstrap replicates, the same sampled question indices are used for all models and arms. Round 1 resamples ACPBench within task and answer, jugs within difficulty, and Unpuzzles by family. Round 2 resamples each task within its generator level and keeps coverage triplets intact. The generators for the bootstrap use seeds 20261215 and 2026121502. Reported endpoints are the 2.5th and 97.5th percentiles.

For the exploratory sign-flip test, differences are summed within a cluster across models and variants. Under the assumption that the signs of cluster differences are exchangeable, the two-sided probability is the fraction of sign assignments whose absolute sum is at least the observed absolute sum. The three removal contrasts are adjusted using Holm's method within each overall model scope. Task breakdowns are descriptive. No correction is made for all possible exploratory comparisons.

## Token accounting

Rates are per million tokens on the run date. The disjoint categories are ordinary input, cache hits, cache writes and all output. Missing cache counts get no discount. Reasoning tokens are a subset of output. Estimates exclude failed requests without token receipts. CNY and USD are kept separate.

| Provider | Ordinary input | Cache hit | Output | Basis |
|---|---:|---:|---:|---|
| [OpenAI](https://developers.openai.com/api/docs/models/gpt-6.3-astra) | $8 | $0.40 | $40 | Standard API rate. [30-minute cache writes](https://developers.openai.com/api/docs/guides/prompt-caching) cost $10 per million. |
| [DeepSeek](https://api-docs.deepseek.com/zh-cn/quick_start/pricing/) | ¥1 | ¥0.02 | ¥4 | All included calls fell within off-peak hours. [The December 14 release](https://api-docs.deepseek.com/news/news261214/) identifies the version behind `deepseek-flash`. |
| [MiniMax](https://platform.minimax.cn/docs/pricing/overview) | ¥5 | ¥0.30 | ¥20 | M4 subscription usage valued at the standard API rate. |
| [Kimi](https://platform.kimi.com/) | ¥13 | ¥1.30 | ¥68 | Kimi Code subscription usage valued at the K3.1 Pro API rate. |

[Round 1](results/round1/usage.csv) includes 616,647 tokens across all recorded responses. [Round 2](results/round2/usage.csv) includes 2,266,822 tokens for the published subset, including MiniMax development. These totals exclude incomplete panels outside the snapshot.

## Source materials

- **ACPBench.** Harsha Kokel et al., IBM Research. [Dataset snapshot](https://huggingface.co/datasets/ibm-research/acp_bench/tree/05e5883d9afbcfa3bdc8f270cb345ef0b9526d4a), [CDLA-Permissive-2.0](licenses/CDLA-Permissive-2.0.txt). We selected Boolean items, joined each context with its question and retained the original source ID and answer.
- **Unpuzzles and Simple Reasoning.** Alan Malek et al. Copyright 2025 Google LLC. [Source data](https://github.com/google-deepmind/unpuzzles_and_simple_reasoning/blob/39bc520a2f4c243eb04ce1cc27f28c7c61d12e42/datasets/shifted_unpuzzles.json) · [upstream terms](https://github.com/google-deepmind/unpuzzles_and_simple_reasoning/blob/39bc520a2f4c243eb04ce1cc27f28c7c61d12e42/README.md#license-and-disclaimer) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The selected prompts were trimmed, organized into family variants and given a uniform answer format. No endorsement is implied.
- **Reasoning Gym.** [Three-jug generator and verifier](https://github.com/open-thought/reasoning-gym/blob/290bfc4fdd295dca6720a87c4cf8f21a37ba6995/reasoning_gym/algorithmic/jugs.py), [Apache 2.0](licenses/Apache-2.0.txt). We generated three-jug instances and wrote neutral measurement instructions. The offline implementation in this repository checks the resulting instances.
- **Inspiration.** OpenAI, [Euclidean geometry in the asymptotic spectrum of tensors](https://github.com/openai/math/tree/main/preprints/Euclidean-geometry-in-the-asymptotic-spectrum-of-tensors-November-24-2026), November 24, 2026. The strategy prompts and Round 2 puzzles are experimental adaptations of a general idea. The paper makes no claim about their performance.

The linked licenses apply to the corresponding third-party materials.
