How to find the coefficient

Work in this order. Write the work into the field "search", which comes before "correlation" in your JSON object.

1. Names. For each variable, find how this paper names and measures it: instrument, abbreviation, the wording in tables, and table notes that explain labels or footnote letters. The task may word a variable longer, shorter or more specific than the paper prints it. Example: the task says "Brief Fatigue Inventory total", the table prints "Fatigue (BFI)". If the methods show that the printed variable is the measure the task names, it is the same variable. If the paper measures it in several ways and none clearly is the one the task names, the answer is "unclear".
2. Candidates. List every table and every results paragraph that prints a coefficient between the two variables. Read the text as well, even when there is a table.
3. Check each candidate:
   - Does the value belong to both variables themselves? A value of either variable with a third variable is not the answer.
   - Is it a correlation, not a regression weight, path coefficient or group difference?
   - Total scores, not a subscale or part; the whole sample or the group the task names; the wave the task names. If the task names no wave, the first measurement (baseline) is the one; other waves are not further candidates.
   - In a numbered matrix the rows carry the names and the columns often only numbers. The column number refers to the row with that number. Name both variables by the names printed in their rows; the program finds the cell.
4. Choose. Exactly one fitting candidate: "found". Several fitting candidates with different values: "unclear". None: "not_reported".

Mistakes seen before, to avoid:
- the variable in the row above or below the right one
- a cell where one of the two variables meets a third variable
- abstaining only because the task names the variable more specifically than the table, although the methods show it is the same measure
- naming a table that lists both variables but never correlates them with each other, while the value stands in the text
- a value for a subscale, a part score or one group, when the task asks for the total

"search": {"variable_a_printed_as": ["..."], "variable_b_printed_as": ["..."],
 "candidates": [{"where": "T2" or "P14", "fits": true or false, "why": ""}]}
