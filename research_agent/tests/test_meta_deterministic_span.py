"""Regressionstest: der deterministische Leser speichert reproduzierbare Spans.

Befund aus dem Reproduktionslauf 2026-12-08 (arXiv 2512.01431): `regression_zeilen`
speicherte `quote=roh.strip()`, den Span aber ueber die **ungestrippte** Zeile.
Damit begann `quote_start` auf dem fuehrenden Leerraum, und
`validation.run_validation` konnte den Beleg nicht reproduzieren - vier
`quote_mismatch`-Blocker, obwohl der Text unversehrt war.

Der Vertrag ist einfach und wird hier in beide Richtungen geprueft:
`fulltext[quote_start:quote_end] == quote`. Ein Test, der nur die neue Zeile
liest, wuerde den alten Fehler nicht beweisen; deshalb baut der zweite Fall
die alte Span-Konvention nach und verlangt den Blocker.
"""

from __future__ import annotations

import unittest

from research_agent.database import Database
from research_agent.meta import validation
from research_agent.meta.deterministic import regression_zeilen

# Fuehrende Leerzeichen UND ein Tab: genau die Form, die den Fehler ausloest.
KOPF_LEERRAUM = """
Table A.11: Study 2, Pooling Across Issues

        Category    Chatbot vs. Human Coefficient  SE        p-value

        Binary DVs  -0.001                         0.010     0.896
\t\tScale DVs   -0.059                         0.025     0.018
"""

# CRLF: `splitlines` trennt hier mit zwei Zeichen, waehrend der Positionszaehler
# einen Ein-Zeichen-Umbruch annimmt. Der Span muss trotzdem stimmen.
KOPF_CRLF = KOPF_LEERRAUM.replace("\n", "\r\n")


def _abweichungen(text: str, rows) -> list:
    return [(r.outcome, r.quote_start, r.quote_end, r.quote)
            for r in rows
            if text[r.quote_start:r.quote_end] != r.quote]


class SpanVertragTest(unittest.TestCase):
    def test_span_deckt_genau_das_zitat(self):
        rows = regression_zeilen(KOPF_LEERRAUM, "S002", "t1")
        self.assertEqual(len(rows), 2)
        self.assertEqual(_abweichungen(KOPF_LEERRAUM, rows), [])

    def test_span_beginnt_nicht_auf_dem_leerraum(self):
        rows = regression_zeilen(KOPF_LEERRAUM, "S002", "t1")
        for row in rows:
            self.assertEqual(row.quote, row.quote.strip())
            self.assertFalse(KOPF_LEERRAUM[row.quote_start - 1:row.quote_start].strip(),
                             "Span beginnt auf Leerraum: %r" % (row.outcome,))
            self.assertEqual(KOPF_LEERRAUM[row.quote_start], row.quote[0])

    def test_crlf_zeugt_keinen_verschobenen_span(self):
        rows = regression_zeilen(KOPF_CRLF, "S002", "t1")
        self.assertEqual(len(rows), 2)
        self.assertEqual(_abweichungen(KOPF_CRLF, rows), [])


class ValidierungsGateTest(unittest.TestCase):
    """Ende-zu-Ende: der gespeicherte Span muss die Pruefschicht bestehen."""

    @staticmethod
    def _db_mit(text: str, rows) -> Database:
        db = Database(":memory:")
        gespeichert = db.save_source_text("S002", text, kind="txt")
        for row in rows:
            row.source_text_id = gespeichert["id"]
            db.save_study_effect(row.to_dict())
        return db

    def test_kein_quote_mismatch_mehr(self):
        rows = regression_zeilen(KOPF_LEERRAUM, "S002", "")
        db = self._db_mit(KOPF_LEERRAUM, rows)
        ergebnis = validation.run_validation(db)
        regeln = [b.get("rule") for b in ergebnis["blockers"]]
        self.assertNotIn("quote_mismatch", regeln)
        # Der Beleg ist vollstaendig: keine Zeile ohne reproduzierbaren Span.
        self.assertEqual(ergebnis["checks"]["effect_quotes"]["unsupported"], 0)

    def test_alte_span_konvention_waere_ein_blocker(self):
        """Beweist, dass der Test den Fehler wirklich faengt."""
        rows = regression_zeilen(KOPF_LEERRAUM, "S002", "")
        self.assertTrue(rows)
        erste = rows[0]
        leerraum = len(KOPF_LEERRAUM[:erste.quote_start]
                       .splitlines()[-1])
        # Span kuenstlich auf den Zeilenanfang zuruecksetzen (alte Konvention).
        erste.quote_start -= leerraum
        erste.quote_end -= leerraum
        db = self._db_mit(KOPF_LEERRAUM, rows)
        ergebnis = validation.run_validation(db)
        regeln = [b.get("rule") for b in ergebnis["blockers"]]
        self.assertIn("quote_mismatch", regeln)


if __name__ == "__main__":
    unittest.main()
