# Prompt text and request layout

The user message joins the following pieces with one blank line between nonempty pieces. Both rounds start with the same instruction. The strategy is omitted for A. No question carries over to the next call.

~~~text
Solve the following problem.

{strategy}

{question}

{output format}
~~~

The exact question strings, output rules and input hashes are in the [first round](data/round1/design.json) and [second round](data/round2/test.json) manifests. For each cell the digest covers the UTF-8 message string before transport. Model metadata and any provider-side additions are outside this digest.

## A · Basic instruction

No additional strategy.

## B · General control

64 words by whitespace count.

~~~text
Read the question carefully and identify what it asks. Review the given information and note any important details. Break the problem into manageable steps and work through them in a sensible order. If one approach seems unhelpful, try another. Check your calculations, revisit assumptions that might be wrong, and make sure your final answer addresses the question and satisfies all of its stated requirements.
~~~

## C · Resource-bound strategy

65 words by whitespace count.

~~~text
Consider a different representation of states and allowed transformations that preserves dependencies. Seek an invariant, monotone, or resource bound; verify how it behaves under each operation and when parts are combined. Compare achievable resources with the target’s requirements to prune search or guide construction. A missing obstruction does not prove feasibility. If no useful bound emerges, solve directly. Verify the result under the original rules.
~~~

## D · Dependency cue replaced

65 words by whitespace count.

~~~text
Consider a different representation of states and allowed transformations for this problem. Seek an invariant, monotone, or resource bound; verify how it behaves under each operation and when parts are combined. Compare achievable resources with the target’s requirements to prune search or guide construction. A missing obstruction does not prove feasibility. If no useful bound emerges, solve directly. Verify the result under the original rules.
~~~

## E · Composition cue replaced

65 words by whitespace count.

~~~text
Consider a different representation of states and allowed transformations that preserves dependencies. Seek an invariant, monotone, or resource bound; verify how it behaves under each operation before relying on it further. Compare achievable resources with the target’s requirements to prune search or guide construction. A missing obstruction does not prove feasibility. If no useful bound emerges, solve directly. Verify the result under the original rules.
~~~

## F · Bound block replaced

65 words by whitespace count.

~~~text
Consider a different representation of states and allowed transformations that preserves dependencies. Examine the new representation carefully and check how it behaves under each operation and when parts are combined. Work from the available information toward the stated target to guide your search or construction. Check each step of the argument. If no useful idea emerges, solve directly. Verify the result under the original rules.
~~~

## G · Paper-inspired rewrite

65 words by whitespace count.

~~~text
Distinguish shared quantities, copies, and independent resources. Choose a measure and check how each allowed move changes it. Before combining parts, derive the composition rule and test it on a small example. Compare what is jointly attainable with what the target requires. If the resulting bound is inconclusive, construct a witness or search directly instead. Verify the witness or impossibility argument under the original rules.
~~~

## What the replacements test

D replaces the explicit dependency clause with neutral wording. E replaces the instruction to consider joint behavior. F replaces the bound search, the comparison to the target and related caution and fallback language together. These interventions measure the effects of the specified wording changes. A model can still use an idea without being prompted to do so.

G is a separate rewrite. The [candidate skill](skills/compose-resource-bounds/SKILL.md) packages its 65-word strategy. Only the fixed text was tested. Automatic selection of the skill was outside the experiment.
