---
name: sample_size
version: 1
tasks: correlation, group_comparison
trigger: (?i)\bn\s*=|participants|respondents|students|patients|questionnaires|sample
output_key: sample_size
---
# Skill: sample size

## When this applies
Every extraction that needs the number of people behind one specific result.

## How to read
Keep these numbers apart. They are often all different:
1. "recruited": people invited, approached or given a questionnaire.
2. "completed": people who returned or completed it, before exclusions.
3. "analysed": people left after exclusions, the final or valid sample.
4. "for_result": the number printed for exactly this result, in the table caption, table note, an N column or the same sentence.

For the result, "for_result" has priority. If the paper prints no number there, leave "for_result" empty. Do not copy the analysed sample into it.

With several waves, studies or subgroups, report only the numbers of the wave, study or subgroup the result comes from.

## Typical mistakes
- Taking the completed questionnaires although some were excluded later.
- Taking the planned size from the power calculation.
- Taking the baseline number for a result from a later wave.
- Abstract and table print different numbers and only one is reported.

## Required evidence
Each number needs its location and a verbatim quote that contains the number.

## When to abstain
- A number that is not printed stays null.
- Never add, subtract or convert percentages to get a number.
- If two printed numbers contradict each other, report both in "conflicts" with their locations and do not choose.

## Output
"sample_size": {
  "recruited":  {"value": 800, "paragraph": "P5", "quote": ""} or null,
  "completed":  {"value": 719, "paragraph": "P5", "quote": ""} or null,
  "analysed":   {"value": 527, "paragraph": "P5", "quote": ""} or null,
  "for_result": {"value": 527, "table": "T2", "quote": ""} or {"value": 527, "paragraph": "P9", "quote": ""} or null,
  "conflicts": [{"value": 231, "paragraph": "P1", "quote": ""}],
  "reason": ""
}
