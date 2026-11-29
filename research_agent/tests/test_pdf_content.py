"""Tests fuer den Content-Stream-Pfad (Phase E3) - ohne PDF-Abhaengigkeit.

Geprueft werden Regeln, nicht das Layout eines bestimmten Verlags:
Gruppensegmentierung ueber ``Partial``, Zentrentest mit Trennschaerfe,
Slot-Zuordnung mit x-Toleranz, zweizeilige Labels nur bei Symmetrie,
Abstention statt Raten.
"""

from __future__ import annotations

import unittest

from research_agent.research.pdf_content import (
    _faktorlabels, _faktoren_je_gruppe, _gruppe_info, _slots_fuer,
    gruppen_aus_armzeile, zeilenlabel_bestimmen,
)
from research_agent.research.table_msd import GeoZelle


def stueck(x: float, text: str, y: float = 0.0) -> dict:
    return {"x": x, "y": y, "text": text}


def zeile(y: float, *stuecke: dict) -> dict:
    for s in stuecke:
        s["y"] = y
    return {"y": y, "stuecke": list(stuecke),
            "text": " ".join(s["text"] for s in stuecke)}


def armzeile() -> list:
    return [stueck(182.2, "Human"), stueck(247.1, "AI"), stueck(302.9, "F"),
            stueck(339.4, "Partial "), stueck(367.9, "\u0002"),
            stueck(396.7, "Human"), stueck(461.6, "AI"), stueck(517.4, "F"),
            stueck(554.0, "Partial "), stueck(582.6, "\u0002"),
            stueck(621.2, "F"), stueck(657.7, "Partial "),
            stueck(686.3, "\u0002")]


class GruppenTest(unittest.TestCase):
    def test_drei_gruppen_und_stufen(self):
        gruppen = gruppen_aus_armzeile(armzeile())
        self.assertEqual(len(gruppen), 3)
        info = _gruppe_info(gruppen)
        self.assertEqual([g["n_level"] for g in info], [2, 2, 0])
        self.assertEqual([o["text"].strip() for o in info[0]["level_ops"]],
                         ["Human", "AI"])
        self.assertTrue(info[0]["vollstaendig"])
        # Die Interaktionsspalte ist als Spalte vollstaendig (F + Partial),
        # traegt aber keine Stufen.
        self.assertTrue(info[2]["vollstaendig"])
        self.assertEqual(info[2]["n_level"], 0)

    def test_ohne_partial_eine_gruppe_ohne_stufen(self):
        gruppen = gruppen_aus_armzeile([stueck(182.0, "M (SD) or n (%)"),
                                        stueck(300.0, "M (SD) or n (%)")])
        info = _gruppe_info(gruppen)
        self.assertEqual(len(info), 1)
        self.assertEqual(info[0]["n_level"], 0)

    def test_gruppenmitte_ist_mittel_der_spaltenstaende(self):
        info = _gruppe_info(gruppen_aus_armzeile(armzeile()))
        self.assertAlmostEqual(info[0]["mitte_x"], (182.2 + 367.9) / 2.0, places=2)


class FaktorlabelTest(unittest.TestCase):
    def gruppen(self):
        return _gruppe_info(gruppen_aus_armzeile(armzeile()))

    def test_zentrierter_text_wird_zugeordnet(self):
        gruppen = self.gruppen()
        ops = [stueck(243.8, "Message Source", y=512.6)]
        labels = _faktorlabels(ops, gruppen, lambda op: 65.0)
        self.assertEqual(labels[0]["status"], "zugeordnet")
        self.assertEqual(labels[0]["gruppe"], 1)
        self.assertLessEqual(labels[0]["residuum"], 6.0)

    def test_zwischen_zwei_gruppen_wird_verworfen(self):
        gruppen = self.gruppen()
        # Mitte 382.35: 107,31 pt bis Gruppe 1, 107,31 pt bis Gruppe 2.
        ops = [stueck(357.35, "Zwischenlabel", y=512.6)]
        labels = _faktorlabels(ops, gruppen, lambda op: 50.0)
        self.assertEqual(labels[0]["status"], "verworfen")

    def test_ohne_fontmetrik_keine_zuordnung(self):
        labels = _faktorlabels([stueck(243.8, "Message Source", y=512.6)],
                               self.gruppen(), lambda op: -1.0)
        self.assertEqual(labels[0]["status"], "ohne fontmetrik")
        self.assertEqual(labels[0]["gruppe"], -1)

    def test_zwei_zeilen_nur_mit_produktzeichen(self):
        gruppen = self.gruppen()
        labels = [
            {"text": "Message Source \u00d7", "y": 518.4, "gruppe": 3,
             "status": "zugeordnet"},
            {"text": "Message Label", "y": 506.9, "gruppe": 3,
             "status": "zugeordnet"},
        ]
        faktoren, gruende = _faktoren_je_gruppe(labels, gruppen)
        self.assertEqual(faktoren[3], "Message Source \u00d7 Message Label")
        self.assertNotIn(3, gruende)

    def test_zwei_zeilen_ohne_produktzeichen_bleiben_offen(self):
        gruppen = self.gruppen()
        labels = [
            {"text": "Message Source", "y": 518.4, "gruppe": 3,
             "status": "zugeordnet"},
            {"text": "Message Label", "y": 506.9, "gruppe": 3,
             "status": "zugeordnet"},
        ]
        faktoren, gruende = _faktoren_je_gruppe(labels, gruppen)
        self.assertEqual(faktoren[3], "")
        self.assertIn("produktzeichen", gruende[3])


class SlotTest(unittest.TestCase):
    def gruppen(self):
        return _gruppe_info(gruppen_aus_armzeile(armzeile()))

    def test_naechste_stufe_gewinnt(self):
        gruppen = self.gruppen()
        faktoren = {1: "Message Source", 2: "Message Label", 3: ""}
        slots = _slots_fuer([stueck(182.0, "M (SD)"), stueck(237.5, "M (SD)")],
                            gruppen, faktoren, {})
        self.assertEqual([s["level"] for s in slots], ["Human", "AI"])
        self.assertEqual([s["faktor"] for s in slots],
                         ["Message Source", "Message Source"])

    def test_zu_weit_entfernt_bleibt_offen(self):
        gruppen = self.gruppen()
        slots = _slots_fuer([stueck(350.0, "M (SD)")], gruppen,
                            {1: "Message Source"}, {})
        self.assertEqual(slots[0]["level"], "")
        self.assertEqual(slots[0]["faktor"], "")


class ZeilenlabelTest(unittest.TestCase):
    def test_label_auf_der_grundlinie(self):
        z = zeile(400.0, stueck(80.0, "Transportation"),
                  stueck(174.8, "3.49 (0.62)"))
        erg = zeilenlabel_bestimmen(z, [z], 174.8)
        self.assertEqual(erg["text"], "Transportation")
        self.assertEqual(erg["unten_tiefe"], 0.0)

    def test_zweiszeilig_symmetrisch_wird_zusammengesetzt(self):
        oben = zeile(405.8, stueck(76.2, "Attitudes towards"))
        zahlen = zeile(400.0, stueck(174.8, "4.00 (0.74)"))
        unten = zeile(394.2, stueck(78.7, "character (Noni)"))
        erg = zeilenlabel_bestimmen(zahlen, [oben, zahlen, unten], 174.8)
        self.assertEqual(erg["text"], "Attitudes towards character (Noni)")
        self.assertAlmostEqual(erg["oben_tiefe"], 5.8, places=1)
        self.assertAlmostEqual(erg["unten_tiefe"], 5.8, places=1)

    def test_einseitige_labelzeile_bleibt_offen(self):
        oben = zeile(405.8, stueck(76.2, "Nur eine Zeile"))
        zahlen = zeile(400.0, stueck(174.8, "4.00 (0.74)"))
        erg = zeilenlabel_bestimmen(zahlen, [oben, zahlen], 174.8)
        self.assertEqual(erg["text"], "")
        self.assertIn("einseitig", erg["abstention"])

    def test_fussnote_in_messspalte_ist_kein_label(self):
        # Sternchen stehen rechts der ersten Messspalte, nicht in der
        # Labelspalte; sie duerfen kein Label bilden.
        stern = zeile(392.3, stueck(312.5, "***"))
        zahlen = zeile(400.0, stueck(174.8, "4.00 (0.74)"))
        erg = zeilenlabel_bestimmen(zahlen, [zahlen, stern], 174.8)
        self.assertEqual(erg["text"], "")

    def test_asymmetrische_tiefe_bleibt_offen(self):
        oben = zeile(405.8, stueck(76.2, "Oben"))
        zahlen = zeile(400.0, stueck(174.8, "4.00 (0.74)"))
        unten = zeile(391.0, stueck(78.7, "Unten"))
        erg = zeilenlabel_bestimmen(zahlen, [oben, zahlen, unten], 174.8)
        self.assertEqual(erg["text"], "")
        self.assertIn("nicht symmetrisch", erg["abstention"])


class GeoZelleFeldTest(unittest.TestCase):
    def test_neue_felder_stehen_im_dict(self):
        zelle = GeoZelle(tabelle="Table 2", zeile="Transportation", arm="",
                         spalte=0, mittelwert="3.49", streuung="0.62",
                         study="Study 1", study_y=482.9, paar_x=174.8,
                         slot_x=182.0, faktor="Message Source", level="Human",
                         gruppe=1, label_residuum=1.3,
                         label_zweitbester_abstand=213.3,
                         label_unterzeile_tiefe=5.76,
                         label_regel="zweiszeilig symmetrisch",
                         slot_abstand=0.16, quelle="contentstream")
        daten = zelle.to_dict()
        self.assertEqual(daten["faktor"], "Message Source")
        self.assertEqual(daten["level"], "Human")
        self.assertEqual(daten["gruppe"], 1)
        self.assertAlmostEqual(daten["label_residuum"], 1.3)
        self.assertEqual(daten["quelle"], "contentstream")
        self.assertEqual(daten["streuung_art"], "SD")

    def test_defaults_halten_den_visitor_pfad_unveraendert(self):
        zelle = GeoZelle(tabelle="Table 2", zeile="X", arm="", spalte=0,
                         mittelwert="1", streuung="2")
        daten = zelle.to_dict()
        self.assertEqual(daten["faktor"], "")
        self.assertEqual(daten["gruppe"], -1)
        self.assertEqual(daten["quelle"], "")


if __name__ == "__main__":
    unittest.main()
