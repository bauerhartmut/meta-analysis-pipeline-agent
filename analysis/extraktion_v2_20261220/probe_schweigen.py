"""Was sagt die Pruefung, wenn bei jeder der 22 Studien faelschlich "Fallzahl nicht berichtet" gemeldet wuerde?"""
from probe import GOLD, HIER, ROH, doku, json, lies_json, v2

aus = {}
for p in GOLD:
    k = (lies_json((ROH / f"{p}_skill.txt").read_bytes().decode("utf-8")).get("correlation") or {})
    b = v2.pruefe_fallzahl(doku(p), {"status": "not_reported"}, k)
    aus[p] = [b[0]["ergebnis"], b[0]["grund"]] if b else ["kein Hinweis", ""]
(HIER / "probe_schweigen.json").write_text(json.dumps(aus, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
for p, x in aus.items():
    print(p, *x)
