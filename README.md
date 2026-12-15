# Resource-Bound Prompting

[🇺🇸 English](README.md) | [🇨🇳 中文说明](README.zh-CN.md)

**A 65-word reasoning prompt helped most when one action changed two targets at once.**

Can a short instruction inspired by [Euclidean geometry in the asymptotic spectrum of tensors](https://github.com/openai/math/blob/main/preprints/Euclidean-geometry-in-the-asymptotic-spectrum-of-tensors-November-24-2026/build/intro.tex) help a model solve constrained problems? We tested whether preserving dependencies, looking for a resource bound and checking how parts combine helps beyond a similarly long instruction to reason carefully.

**2 rounds · 120 test questions · 1,560 test responses · 4 models in the pilot · 2 complete models in the harder round**

**Supplement · [GLM-5.4 through direct API and Claude Code](results/glm54/README.md)** — 420 matched pairs on the same Round 2 items. These runs are reported separately from the main comparison.

## 1. The size of the gain depends on the comparison

![Correct responses for the basic instruction, general control and resource-bound prompt in each round](figures/01_rounds.png)

Each model answered the same questions under **A** (basic instruction), **B** (64-word general strategy) and **C** (65-word resource-bound strategy). Our primary comparison is C against B. [Read the exact prompts](PROMPTS.md).

| Round | Model | A | B | C | C vs. B, gains / losses |
|---|---|---:|---:|---:|---:|
| 1 | Kimi K3.1 Pro | 57/60 | 53/60 | 55/60 | 3 / 1 |
| 1 | MiniMax M4 | 55/60 | 56/60 | 58/60 | 2 / 0 |
| 1 | DeepSeek V4.1 Flash 1214 | 56/60 | 56/60 | 55/60 | 1 / 2 |
| 1 | GPT-6.3 Astra | 59/60 | 59/60 | 59/60 | 0 / 0 |
| **1** | **All four** | **227/240** | **224/240** | **227/240** | **6 / 3** |
| 2 | DeepSeek V4.1 Flash 1214 | 39/60 | 37/60 | 39/60 | 3 / 1 |
| 2 | GPT-6.3 Astra | 51/60 | 48/60 | 55/60 | 8 / 1 |
| **2** | **Both models** | **90/120** | **85/120** | **94/120** | **11 / 2** |

In the pilot, C tied A and beat B by 1.25 percentage points (pp). Five of the six cases that C recovered from B were already correct under A.

In Round 2, **C solved 78.33% against B's 70.83%, a gain of 7.50 pp**. The paired 95% bootstrap interval was +2.50 to +12.50 pp. Against A, the difference was smaller at +3.33 pp (−2.50 to +9.17 pp). The rounds used different questions, model lineups and output limits. Compare prompts within a round.

## 2. Coupled switches account for eight of the nine extra solutions

![Round 2 gains and losses by task, including eight gains and no losses on coupled switches](figures/02_tasks.png)

Each button toggles a fixed pattern on two panels and carries a single fee. A sequence must reach both targets simultaneously. Optimizing the two panels separately can give a price that no joint sequence can achieve.

| Round 2 task | Pairs | A solved | B solved | C solved | C minus B |
|---|---:|---:|---:|---:|---:|
| Coupled switches | 24 | 8 | 6 | 14 | +8 |
| Exact jug states | 24 | 10 | 7 | 8 | +1 |
| Color transitions | 24 | 24 | 24 | 24 | 0 |
| Resource allocation | 12 | 12 | 12 | 12 | 0 |
| Coverage triplets | 36 | 36 | 36 | 36 | 0 |

**Astra solved 12/12 switch questions with C, 7/12 with A and 6/12 with B.** On these 12 questions C used 13,766 tokens, slightly below B's 13,845. On the jug questions A led C by one solution for Astra. Three other tasks left no headroom for improvement over B.

For example, on `test_switch_cost_08`, Astra answered 44 under A, 18 under B and 48 under C. Of 16,384 button subsets, 16 reached the joint target. The unique cheapest subset presses buttons 1, 2, 7, 8, 9 and 13 for a cost of **48**. Positive fees and pairwise cancellation make repeated presses unnecessary. [Question and reference data](data/round2/test.json) · [Recorded answers](data/round2/responses.csv)

## 3. The ablations do not isolate a single decisive cue

![Paired differences and 95 percent bootstrap intervals for controls, three cue replacements and a rewrite](figures/03_ablations.png)

We replaced one part of C at a time, keeping the revised prompts at 65 words. D removes the explicit dependency cue, E replaces the composition check and F replaces a larger passage about finding and using a bound. G is a separate rewrite inspired by the paper's distinction between shared and independent resources.

| Round 2 strategy | Astra | DeepSeek | Combined | Total tokens |
|---|---:|---:|---:|---:|
| A · Basic instruction | 51 | 39 | 90/120 | 274,698 |
| B · General control | 48 | 37 | 85/120 | 282,848 |
| C · Resource bounds | 55 | 39 | 94/120 | 286,308 |
| D · Dependency cue replaced | 53 | 39 | 92/120 | 283,426 |
| E · Composition cue replaced | 56 | 39 | 95/120 | 281,674 |
| F · Bound block replaced | 53 | 39 | 92/120 | 292,371 |
| G · Paper-inspired rewrite | 52 | 38 | 90/120 | 287,214 |

C led D and F by two solutions each and trailed E by one. **All three paired intervals include zero.** F also changes the caution and fallback language, so its comparison cannot separate those effects. G solved four fewer cases than C. The [candidate skill](skills/compose-resource-bounds/SKILL.md) preserves the tested rewrite for inspection.

## 4. An output cap can change the result

![Correct, incorrect and truncated responses for each prompt on Astra and DeepSeek](figures/04_budget.png)

DeepSeek reached the 8,192-token cap without a final answer on **148/420** calls. It solved two more questions under C than B. Every pair where their scores differed involved a truncation. The 36 pairs that returned both answers all tied. Astra had no truncations and contributed seven of the nine net gains.

C used **1.22% more total tokens than B** in Round 2. Counts include reasoning tokens once. Tokenization and the meaning of a low reasoning setting vary by provider.

| Round | Model | Test responses | Test tokens | Estimated test cost |
|---|---|---:|---:|---:|
| 1 | Kimi K3.1 Pro | 180 | 110,425 | ¥3.37 equivalent |
| 1 | MiniMax M4 | 180 | 182,092 | ¥2.07 equivalent |
| 1 | DeepSeek V4.1 Flash 1214 | 180 | 253,633 | ¥0.82 |
| 1 | GPT-6.3 Astra | 180 | 64,483 | $0.66 |
| 2 | DeepSeek V4.1 Flash 1214 | 420 | 1,687,947 | ¥6.37 |
| 2 | GPT-6.3 Astra | 420 | 300,592 | $8.34 |

Subscription rows use published API rates as equivalents. Actual subscription charges, credits and invoices were not observed. [Rates and assumptions](DATA.md#token-accounting) · [Round 1 usage](results/round1/usage.csv) · [Round 2 usage](results/round2/usage.csv)

## Methods and reproducibility

### Data

- **Round 1** paired 30 Boolean [ACPBench](https://huggingface.co/datasets/ibm-research/acp_bench) questions, 15 solvable three-jug constructions and five [Unpuzzles](https://github.com/google-deepmind/unpuzzles_and_simple_reasoning) triplets. The output cap was 6,144 tokens. Twelve calibration calls were excluded.
- **Round 2** used new synthetic instances. We calibrated A on development sets, targeting 10–16 correct out of 20. The final development scores were Astra 16, DeepSeek 15 and MiniMax M4 13. The test set used a new seed and unchanged difficulty settings. Astra scored 51/60 (85%) under A on the held-out set. We kept that result.
- This snapshot includes 140 Round 2 development responses, including [40 MiniMax M4 responses](results/round2/minimax_development.csv). Only complete seven-prompt panels enter Round 2 comparisons. Kimi's incomplete calibration and M4's unfinished test panel are excluded.
- All questions were sent individually with low reasoning effort and default provider sampling. The prompts specify the same final-answer format within each task. Only visible final answers and numerical usage fields are released. [Data dictionary and provenance](DATA.md)

### Estimands

For each model and question, subtract the second prompt's correctness indicator from the first. A gain is +1 and a loss is −1. The mean times 100 gives the paired difference in percentage points. A response without a final answer at the cap scores zero. The separate complete-pair analysis conditions on both responses finishing.

We used 20,000 stratified paired bootstrap draws, sampling the same questions across models and keeping each triplet together. Round 1 has 50 independent resampling units and Round 2 has 48. The comparison tables also report two-sided cluster sign-flip tests and Holm adjustments for the three ablations. [Statistical conventions](DATA.md#paired-analysis)

### Run

```bash
python -m pip install -r requirements.txt
python analyze.py
python plot.py
python validate.py
```

The analysis runs offline after dependency installation. It requires no GPU, API key or paid model calls. Validation checks the input hashes, recorded scores, token accounting and reference solvers. Each jug sequence is executed against the task rules. Any valid sequence earns credit.

| File | Purpose |
|---|---|
| [PROMPTS.md](PROMPTS.md) | Exact strategies and input assembly |
| [Round 1 data](data/round1/) · [Round 2 data](data/round2/) | Frozen manifests, final answers and token counts |
| [Round 1 tables](results/round1/) · [Round 2 tables](results/round2/) | Scores, contrasts, item pairs and costs |
| [Round 2 comparisons](results/round2/comparisons.csv) | Paired changes, intervals and completion sensitivity |
| [figures/](figures/) | Four PNG figures and SVG versions with selectable text |

## Attribution

The prompt draws on OpenAI's November 24, 2026 [tensor geometry preprint](https://github.com/openai/math/tree/main/preprints/Euclidean-geometry-in-the-asymptotic-spectrum-of-tensors-November-24-2026). Using the paper's ideas as a reasoning strategy is our own experimental hypothesis.

Round 1 draws on IBM Research's ACPBench, [Reasoning Gym](https://github.com/open-thought/reasoning-gym) and Google DeepMind's Unpuzzles. See [upstream licenses and changes](DATA.md#source-materials) for attribution. The layout follows [AI Attitudes Across Languages](https://github.com/sunnyspot114514/ai-attitudes-across-languages).

## Limitations

- Every model–question–prompt cell has one sample. The intervals describe question variation and omit generation randomness and calibration selection.
- The study is exploratory. The switch result is based on 12 distinct questions. Three task groups were already at ceiling under B.
- Complete-pair results favor questions that fit the output budget. Provider aliases can change, and equal token limits need not buy equal amounts of computation.
- Round 1 retains the original benchmark labels. The numerical solvers in Round 2 establish correctness under the stated synthetic rules. Generalization to open-ended tasks remains untested.

The next test should vary how many switches are shared across panels while keeping panel size and the number of feasible solutions comparable.
