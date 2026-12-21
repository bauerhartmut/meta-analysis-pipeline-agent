"""Tests der Kontrolle an erfundenen Tabellen, deren Titel keine Korrelation nennt."""
import pytest

import kontrolle_ohne_wert as k
from auswahl_erweitert import regeln


@pytest.mark.parametrize("zeilen, soll", [
    (["Variable|1|2", "1. Loneliness|1|-0.47", "2. Sleep|-0.47|1"], (True, True, True)), (["Variable|Loneliness", "Sleep|0.47 (0.33)"], (True, True, False)),
    (["Variable|Loneliness", "Sleep|0.33"], (True, False, False)), (["Variable|Mean", "Loneliness|0.47", "Sleep|0.33"], (False, False, False))])
def test_kontrolle(zeilen, soll):
    kopf, *rest = [z.split("|") for z in zeilen]
    t = "<thead><tr>" + "".join(f"<th>{c}</th>" for c in kopf) + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in z) + "</tr>" for z in rest) + "</tbody>"
    d = regeln.dokument.lade(f"<article><front/><body><p>Adults.</p><table-wrap><label>Table 1</label><caption><p>Bivariate associations</p></caption><table>{t}</table></table-wrap></body></article>")
    vorher = regeln.korrelationstabellen
    assert regeln.ohne_korrelation(d) and k.kontrolle(regeln, d, "sleep", "0.47") == soll and regeln.korrelationstabellen is vorher
