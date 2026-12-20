---
name: correlation_table
version: 1
tasks: correlation
trigger: (?i)correlat|pearson|spearman|kendall
output_key: correlation
---
# Skill: correlation table

## When this applies
The task asks for a correlation between two named variables, and the document mentions a correlation.
Do not use it for regression coefficients, path coefficients, odds ratios or mean differences.

## How to read
1. The document view numbers every table (T1, T2 ...), every row (R1, R2 ...) and every column (C1, C2 ...). Use these numbers. Header rows count as rows.
2. Find the row of one variable and the column of the other. If the column header is only a number ("2"), it stands for the row that carries this number. Give the header exactly as printed.
3. In a triangular matrix only one half is filled. Point to the filled cell.
4. With nested headers, read every header level above the column. A column belongs to a subgroup, wave or model if any level says so.
5. Use the total score of each instrument, not a subscale or component, unless the task names the subscale.
6. With several waves, both variables must come from the same wave. Report the wave as printed.
7. If the coefficient is only in the running text, give the paragraph number and the sentence instead of a table cell.
8. Copy the coefficient exactly as printed, with its sign. Do not round, convert or reverse it.
9. Report the type (Pearson, Spearman, Kendall) only if the document names it for this analysis.

## Typical mistakes
- Taking the neighbouring row or column, or the component "sleep quality" instead of the total score.
- Reading M, SD, alpha, skewness or a p value as a coefficient.
- Taking the pilot study, another subgroup or another wave.
- "r = 0.2 and 0.3, respectively": assigning the values in the wrong order.
- Assuming Pearson because most papers use it.

## Required evidence
- For a table: table, row and column number, and the row and column labels as printed.
- For text: paragraph number and the complete sentence, copied verbatim.
- For the type: the location and a verbatim quote that contains the name of the method.

## When to abstain
- No coefficient for exactly this pair: status "not_reported".
- More than one cell or sentence could be meant: status "unclear", and say which ones in "reason".
- Never estimate a value and never derive it from a p value, a beta or a figure.

## Output
"correlation": {
  "status": "found" | "not_reported" | "unclear",
  "reason": "",
  "coefficient": "as printed, without stars",
  "variable_a": "copied exactly from the task", "variable_b": "copied exactly from the task",
  "wave": "as printed, or empty",
  "location": {"table": "T3", "row": 4, "column": 6, "row_label": "", "column_label": ""}
           or {"paragraph": "P12", "quote": ""},
  "type": "Pearson" | "Spearman" | "Kendall" | "not_reported",
  "type_evidence": {"paragraph": "P7", "quote": ""} or {"table": "T3", "quote": ""} or null
}
