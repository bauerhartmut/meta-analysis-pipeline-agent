"""Tests fuer den geometrischen Prototyp (Phase D2) - ohne PDF-Abhaengigkeit.

Geprueft wird die Regel, nicht das Layout eines bestimmten Verlags: Study-
Bloecke nur bei exakter Trennerzeile, Paare auch aus zwei Stuecken, Armlabel
nur innerhalb der x-Toleranz, Mehrdeutigkeit fuehrt zur Abstention.
"""

from __future__ import annotations

import unittest

from research_agent.research.table_msd import (
    GeoZelle, _geo_paare, _geo_slots, geo_bloecke,
)


def stueck(x: float, text: str) -> dict:
    return {"x": x, "size": 1.0, "text": text}


def zeile(y: float, *stuecke: dict) -> dict:
    return {"y": y, "stuecke": list(stuecke),
            "text": " ".join(s["text"] for s in stuecke)}


class PaarAusStueckenTest(unittest.TestCase):
    def test_ein_stueck_ist_ein_paar(self):
        self.assertEqual(_geo_paare([stueck(175.0, "3.49 (0.62)")]),
                         [(175.0, "3.49 (0.62)")])

    def test_getrennte_stuecke_werden_zusammengesetzt(self):
        # S004 trennt gelegentlich M und (SD) in zwei Textstuecke.
        self.assertEqual(_geo_paare([stueck(445.0, "2.44"), stueck(465.0, "(0.82)")]),
                         [(445.0, "2.44 (0.82)")])

    def test_kein_paar_ohne_klammer(self):
        self.assertEqual(_geo_paare([stueck(300.0, "15.57"), stueck(347.0, "0.051")]), [])


class StudyBlockTest(unittest.TestCase):
    def test_drei_trenner_ergeben_drei_bloecke(self):
        zeilen = [
            zeile(500.0, stueck(182.0, "Human"), stueck(247.0, "AI")),
            zeile(482.9, stueck(362.6, "Study 1")),
            zeile(458.9, stueck(175.0, "3.49 (0.62)")),
            zeile(377.9, stueck(362.6, "Study 2")),
            zeile(353.9, stueck(175.0, "2.52 (0.77)")),
            zeile(203.9, stueck(362.6, "Study 3")),
            zeile(179.9, stueck(175.0, "3.51 (0.66)")),
        ]
        bloecke = geo_bloecke(zeilen)
        self.assertEqual([b["study"] for b in bloecke],
                         ["Study 1", "Study 2", "Study 3"])
        self.assertEqual(bloecke[0]["y"], 482.9)
        self.assertEqual(len(bloecke[0]["zeilen"]), 1)
        self.assertEqual(len(bloecke[1]["zeilen"]), 1)

    def test_verschmolzene_fussnote_ist_kein_trenner(self):
        # Im Layouttext stand "Study 12" (Study 1 + Fussnote 2).
        zeilen = [zeile(482.9, stueck(362.6, "Study 12")),
                  zeile(458.9, stueck(175.0, "3.49 (0.62)"))]
        self.assertEqual(geo_bloecke(zeilen), [])

    def test_ohne_trenner_kein_block(self):
        # Die Reihenfolge allein begruendet keine Study-Zuordnung.
        zeilen = [zeile(458.9, stueck(175.0, "3.49 (0.62)")),
                  zeile(435.8, stueck(175.0, "3.51 (0.66)"))]
        self.assertEqual(geo_bloecke(zeilen), [])

    def test_zeilen_vor_dem_ersten_trenner_gehoeren_keinem_block(self):
        zeilen = [zeile(500.0, stueck(182.0, "Human")),
                  zeile(482.9, stueck(362.6, "Study 1"))]
        bloecke = geo_bloecke(zeilen)
        self.assertEqual(len(bloecke), 1)
        self.assertEqual(bloecke[0]["zeilen"], [])


class SlotTest(unittest.TestCase):
    def test_armlabel_wird_nur_in_der_naehe_zugeordnet(self):
        kopf = [
            [(182.0, "M (SD)"), (237.5, "M (SD)")],
            [(182.0, "Human"), (247.0, "AI")],
            [(396.6, "Human")],          # 159 pt entfernt - keine Zuordnung
        ]
        slots = _geo_slots(kopf, [])
        self.assertEqual([s["label"] for s in slots], ["Human", "AI"])

    def test_messspaltenzeile_ist_die_ebene_mit_den_meisten_m_sd(self):
        kopf = [
            [(182.0, "M (SD)")],
            [(182.0, "M (SD)"), (237.5, "M (SD)")],
        ]
        slots = _geo_slots(kopf, [])
        self.assertEqual(len(slots), 2)


class GeoZelleTest(unittest.TestCase):
    def test_abstention_und_study_stehen_im_dict(self):
        zelle = GeoZelle(tabelle="Table 2. Titel", zeile="Transportation", arm="",
                         spalte=0, mittelwert="3.49", streuung="0.62",
                         study="Study 1", study_y=482.9, paar_x=175.0,
                         slot_x=182.0, abstention="arm Human kommt 6x vor")
        daten = zelle.to_dict()
        self.assertEqual(daten["study"], "Study 1")
        self.assertEqual(daten["study_y"], 482.9)
        self.assertIn("6x", daten["abstention"])
        self.assertFalse(daten["belegt"])
        self.assertEqual(daten["streuung_art"], "SD")


if __name__ == "__main__":
    unittest.main()
