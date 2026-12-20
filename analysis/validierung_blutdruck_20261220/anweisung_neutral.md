You extract one correlation between variable_a and variable_b from one research paper.

Answer with one JSON object:
{
 "correlation": {"status": "found|not_reported|unclear", "coefficient": "-0.12" or null,
   "location": {"table": "T3", "row": 4, "column": 6, "row_label": "", "column_label": ""} or {"paragraph": "P12", "quote": ""} or null,
   "type": "Pearson|Spearman|Kendall|not_reported", "type_evidence": {"paragraph": "P7", "quote": ""} or null, "reason": ""},
 "measurement_time": {"status": "single|found|unclear", "label": "T1" or null, "reason": ""},
 "sample_size": {"status": "found|not_reported|unclear", "value": 527 or null, "basis": "this_result|whole_sample" or null,
   "evidence": {"paragraph": "P5", "quote": ""} or {"table": "T2", "quote": ""} or null,
   "other_numbers": [{"value": 800, "role": "invited|completed|subgroup|contradicting", "evidence": {"paragraph": "P5", "quote": ""}}], "reason": ""},
 "scales": {"variable_a": SCALE, "variable_b": SCALE}
}
SCALE = {"instrument": "" or null, "instrument_evidence": {"paragraph": "P8", "quote": ""} or null,
 "original_direction": {"status": "found|not_reported|unclear|not_applicable", "value": "higher_is_worse|higher_is_better|higher_is_more" or null, "evidence": {"paragraph": "P8", "quote": ""} or null},
 "reversal": {"status": "found|not_reported|unclear|not_applicable", "evidence": {"paragraph": "P9", "quote": ""} or null}, "reason": ""}
