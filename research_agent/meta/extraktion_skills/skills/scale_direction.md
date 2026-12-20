---
name: scale_direction
version: 1
tasks: correlation, group_comparison
trigger: (?i)\bscale\b|\bindex\b|questionnaire|inventory|\bscores?\b
output_key: scales
---
# Skill: scale direction

## When this applies
The result uses at least one questionnaire or rating scale.

## How to read
1. Name the instrument as printed, with its abbreviation.
2. Say whether the result uses the total score or a subscale. Name the subscale.
3. "printed_direction": what a higher score means on the original scale, according to this document.
4. "reversal": did the authors reverse the whole score before the analysis? Reversed single items are not a reversal of the score.
5. "used_direction": what a higher score means in the reported result. It equals the printed direction unless the authors reversed the score.
6. "range": lowest and highest possible total score, if printed.

## Typical mistakes
- Assuming the usual direction of a well-known instrument although this document does not print it.
- Overlooking a sentence such as "we inverted the scale".
- Declaring a reversal because the sign of the correlation looks surprising. A sign is never evidence for a reversal.
- Treating a cut-off ("a score above 5 means poor sleep") as a printed direction.

## Required evidence
The instrument, the direction, the reversal and the range each need a location and a verbatim quote from this document.

## When to abstain
- No sentence about the direction: "not_reported", even if you know the instrument.
- Only a cut-off is printed: "cutoff_only", with the quote.
- Never reverse a coefficient yourself.

## Output
"scales": [{
  "variable": "variable_a" | "variable_b",
  "instrument": "", "subscale": "total" or the printed name or "not_reported",
  "instrument_evidence": {"paragraph": "P8", "quote": ""},
  "printed_direction": "higher_is_worse" | "higher_is_better" | "higher_is_more" | "cutoff_only" | "not_reported",
  "direction_evidence": {"paragraph": "P8", "quote": ""} or null,
  "reversal": "by_authors" | "none_reported" | "unclear",
  "reversal_evidence": {"paragraph": "P9", "quote": ""} or null,
  "used_direction": "higher_is_worse" | "higher_is_better" | "higher_is_more" | "not_reported",
  "range": {"min": 0, "max": 21, "paragraph": "P8", "quote": ""} or null
}]
