"""Tests fuer research.table_msd (Phase 3, S004).

Deterministisch, ohne Netz und ohne Goldwerte: die Beispiele sind
synthetische Layoutzeilen im Format von pypdf ``extraction_mode="layout"``.
"""

import unittest

from research_agent.research.table_msd import (
    MsdZelle,
    ist_paar,
    msd_zellen,
    spalten_aus_kopf,
    zahl,
)

EINFACH = (
    "Table 1\n"
    "Group                       M (SD)            M (SD)\n"
    "Treatment                   3.6 (0.64)        3.32 (0.78)\n"
)

MEHRZEILIG = (
    "Table 2\n"
    "                            Message Source\n"
    "                            Human             AI\n"
    "                            M (SD)            M (SD)\n"
    "Transportation              3.6 (0.64)        3.32 (0.78)\n"
    "Counterarguing              1.69 (0.85)       1.84 (0.99)\n"
)


class PaarErkennungTest(unittest.TestCase):
    def test_paar_mit_punkt_und_klammer(self):
        self.assertTrue(ist_paar("3.6 (0.64)"))
        self.assertTrue(ist_paar("4.21 (0.51)"))

    def test_einzelne_zahl_ist_kein_paar(self):
        self.assertFalse(ist_paar("3.6"))
        self.assertFalse(ist_paar("13.42***"))

    def test_f_statistik_ist_kein_paar(self):
        self.assertFalse(ist_paar("F (1,290)"))

    def test_zahl_mit_komma_und_minus(self):
        self.assertAlmostEqual(zahl("\u22120,05"), -0.05)
        self.assertAlmostEqual(zahl("0,812"), 0.812)
        self.assertIsNone(zahl("k. A."))


class SpaltenzuordnungTest(unittest.TestCase):
    def test_zwei_gleiche_koepfe_bleiben_ohne_arm(self):
        """Ohne Armzeile sind die Spalten nicht unterscheidbar - dann bleibt
        ``arm`` leer, statt einen Arm zu erfinden."""
        zellen = msd_zellen(EINFACH)
        self.assertEqual(len(zellen), 2)
        self.assertEqual([z.arm for z in zellen], ["", ""])
        # Spalte 0 traegt das Zeilenlabel ("Group"), die Messspalten folgen.
        self.assertEqual([z.spalte for z in zellen], [1, 2])

    def test_mehrzeiliger_kopf_trennt_die_arme(self):
        zellen = msd_zellen(MEHRZEILIG)
        self.assertEqual(len(zellen), 4)
        self.assertEqual(zellen[0].arm, "Human")
        self.assertEqual(zellen[1].arm, "AI")
        self.assertNotEqual(zellen[0].arm, zellen[1].arm)
        # Die Messspalte selbst bleibt im Spaltenlabel erhalten.
        self.assertTrue(zellen[0].spalte != zellen[1].spalte)

    def test_zeilenlabel_wird_getrennt_vom_paar(self):
        zellen = msd_zellen(MEHRZEILIG)
        self.assertEqual(zellen[0].zeile, "Transportation")
        self.assertEqual(zellen[2].zeile, "Counterarguing")

    def test_spalten_aus_kopf_ohne_ueberlappung(self):
        spalten = spalten_aus_kopf([[(0, 5, "X")], [(40, 50, "M (SD)")]])
        self.assertEqual(spalten[0].label, "M (SD)")


class ZitatbelegTest(unittest.TestCase):
    def test_paar_im_text_wird_belegt(self):
        text = "Transportation 3.6 (0.64) 3.32 (0.78) 13.42***"
        zellen = msd_zellen(MEHRZEILIG, text)
        self.assertTrue(zellen[0].belegt)
        self.assertIn("3.6 (0.64)", zellen[0].zitat)
        self.assertGreaterEqual(zellen[0].offset, 0)

    def test_fehlender_beleg_bleibt_leer(self):
        zellen = msd_zellen(MEHRZEILIG, "ein Text ohne die Zahlen")
        self.assertFalse(zellen[0].belegt)
        self.assertEqual(zellen[0].zitat, "")
        self.assertEqual(zellen[0].offset, -1)

    def test_beleg_toleriert_abweichende_leerzeichen(self):
        text = "Counterarguing 1.69   (0.85)   1.84 (0.99)"
        zellen = msd_zellen(MEHRZEILIG, text)
        self.assertTrue(zellen[2].belegt)


class KeineUmdeutungTest(unittest.TestCase):
    def test_streuung_bleibt_als_sd_gekennzeichnet(self):
        zelle = msd_zellen(MEHRZEILIG)[0]
        self.assertEqual(zelle.to_dict()["streuung_art"], "SD")
        self.assertAlmostEqual(zelle.m, 3.6)
        self.assertAlmostEqual(zelle.sd, 0.64)

    def test_prosa_beendet_den_kopf(self):
        layout = (
            "Table 4\n"
            "                            Human             AI\n"
            "                            M (SD)            M (SD)\n"
            "Dieser Absatz beschreibt die Tabelle ausfuehrlich und endet mit einem Punkt. "
            "Danach folgen keine Spaltenkoepfe mehr in dieser Zeile.\n"
            "Transportation              3.6 (0.64)        3.32 (0.78)\n"
        )
        zellen = msd_zellen(layout)
        self.assertEqual(len(zellen), 2)
        self.assertEqual([z.arm for z in zellen], ["", ""])

    def test_neue_caption_startet_eine_neue_tabelle(self):
        layout = MEHRZEILIG + (
            "Table 3\n"
            "                            M (SD)            M (SD)\n"
            "Transportation              1.0 (0.10)        1.1 (0.11)\n"
        )
        zellen = msd_zellen(layout)
        self.assertEqual(zellen[0].tabelle, "Table 2")
        self.assertEqual(zellen[-1].tabelle, "Table 3")

    def test_ohne_kopf_keine_arme(self):
        zellen = msd_zellen("                    3.6 (0.64)     3.32 (0.78)\n")
        self.assertEqual(len(zellen), 2)
        self.assertEqual([z.arm for z in zellen], ["", ""])
        self.assertEqual(zellen[0].spalte, -1)

    def test_leere_eingabe(self):
        self.assertEqual(msd_zellen(""), [])
        self.assertIsInstance(MsdZelle("", "", "", -1, "0", "0"), MsdZelle)


HIERARCHISCH = (
    "Table 7\n"
    "                        Study 1            Study 2\n"
    "                        M (SD)             M (SD)\n"
    "Transportation          3.6 (0.64)         3.32 (0.78)\n"
)

DOPPELT = (
    "Table 8\n"
    "                        Human              AI                 Human              AI\n"
    "Transportation          3.6 (0.64)         3.32 (0.78)        3.5 (0.6)          3.3 (0.7)\n"
)


class HierarchieTest(unittest.TestCase):
    """Gruppenlabel ueber mehreren Messspalten (Folgeauftrag Phase 2)."""

    def test_gruppe_ueber_einer_messspalte_wird_zugeordnet(self):
        zellen = msd_zellen(HIERARCHISCH)
        self.assertEqual([z.arm for z in zellen], ["Study 1", "Study 2"])
        self.assertTrue(all(z.eindeutig for z in zellen))

    def test_zuordnung_traegt_ihre_herkunft(self):
        zelle = msd_zellen(HIERARCHISCH)[0]
        self.assertEqual(zelle.gruppe_raw, "Study 1")
        self.assertNotEqual(zelle.gruppe_spanne, (-1, -1))
        self.assertNotEqual(zelle.spalte_spanne, (-1, -1))
        self.assertIn("messspalte", zelle.regel)
        self.assertTrue(zelle.belegt or not zelle.zitat)

    def test_gleiches_gruppenlabel_zweimal_bleibt_offen(self):
        """Human/AI stehen in zwei Studienbloecken. Ohne die obere Ebene ist
        die Spalte mehrdeutig - dann wird nichts zugeordnet."""
        zellen = msd_zellen(DOPPELT)
        self.assertEqual([z.arm for z in zellen], ["", "", "", ""])
        self.assertTrue(all(not z.eindeutig for z in zellen))
        self.assertEqual([z.gruppe_raw for z in zellen],
                         ["Human", "AI", "Human", "AI"])

    def test_angehaengte_ziffer_ist_nicht_unterscheidbar(self):
        """Bekannte Grenze: pypdf liefert Superscripts als normales Zeichen,
        "Study 12" (Study 1, Fussnote 2) ist von "Study 12" (zwoelf) nicht zu
        trennen. Im echten S004 deckt so ein Label keine Messspalte und wird
        deshalb nicht zugeordnet - hier haelt der Test das Verhalten fest.
        """
        layout = (
            "Table 9\n"
            "                        Study 12           Study 22\n"
            "                        M (SD)             M (SD)\n"
            "Transportation          3.6 (0.64)         3.32 (0.78)\n"
        )
        zellen = msd_zellen(layout)
        self.assertEqual([z.arm for z in zellen], ["Study 12", "Study 22"])
        self.assertTrue(all(z.eindeutig for z in zellen))


if __name__ == "__main__":
    unittest.main()
