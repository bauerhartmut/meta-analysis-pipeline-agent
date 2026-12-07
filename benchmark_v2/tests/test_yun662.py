"""Tests fuer das 662er-Volltext-Set (73) und den Trockenlauf (74)."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
AUS = ROOT / "audits" / "goldluecken_20261205"


def lade(name: str, datei: str):
    spez = importlib.util.spec_from_file_location(name, SCRIPTS / datei)
    modul = importlib.util.module_from_spec(spez)
    spez.loader.exec_module(modul)
    return modul


def test_set_ist_662_mit_654_jats_und_8_markdown():
    b = json.loads((AUS / "yun662_volltext_set.json").read_text(encoding="utf-8"))
    z = b["zaehler"]
    assert z["verbleibend"] == 662
    assert z["aufrufe"] == 662
    assert z["je_route"] == {"jats_xml": 654, "markdown": 8}
    assert z["je_grund"] == {"ohne_gold": 31, "ohne_text": 0, "ohne_beleg": 6}
    assert z["goldzellen_verbleibend"] == 2759
    assert z["goldzellen_material"] == 2555
    assert z["goldzellen_input"] == 2431
    assert z["goldzellen_tabellen"] == 1768
    ids = {r["record_id"] for r in b["records"]}
    aus = {a["record_id"] for a in b["ausgeschlossen"]}
    assert len(ids) == 662 and len(aus) == 37
    assert len(ids | aus) == 699
    assert not (ids & aus)


def test_markdown_route_ist_pmc5079604_und_ausschluesse_sind_die_sechs():
    b = json.loads((AUS / "yun662_volltext_set.json").read_text(encoding="utf-8"))
    md = {r["record_id"] for r in b["records"] if r["route"] == "markdown"}
    assert md == {f"yun2024:{i}" for i in range(167, 175)}
    ohne = {a["record_id"] for a in b["ausgeschlossen"] if a["grund"] == "ohne_beleg"}
    assert ohne == {"yun2024:8", "yun2024:9", "yun2024:362",
                    "yun2024:514", "yun2024:515", "yun2024:624"}


def test_trockenlauf_baut_alle_662_prompts(tmp_path, monkeypatch):
    s74 = lade("yun74", "74_yun662_lauf.py")
    monkeypatch.setattr(sys, "argv", ["74", "--out-dir", str(tmp_path)])
    assert s74.main() == 0
    bericht = json.loads((tmp_path / "pruefung.json").read_text(encoding="utf-8"))["bericht"]
    assert bericht["records"] == 662
    assert bericht["je_route"] == {"jats_xml": 654, "markdown": 8}
    assert bericht["zielfelder_ok"] == 662
    assert bericht["felder_wie_manifest"] == 662
    assert bericht["evidence_ok"] == 662
    assert bericht["budget_ok"] == 662
    assert bericht["prompt_limit_ok"] == 662
    assert bericht["eingabe_max"] <= 14000


def test_v2_baseline_auf_662_ist_buchhalterisch_sauber(tmp_path, monkeypatch):
    s75 = lade("yun75", "75_yun662_v2_baseline.py")
    monkeypatch.setattr(sys, "argv", ["75", "--out-dir", str(tmp_path)])
    assert s75.main() == 0
    b = json.loads((tmp_path / "yun662_v2_baseline.json").read_text(encoding="utf-8"))
    assert (b["gesamt"]["tp"], b["gesamt"]["fp"], b["gesamt"]["fn"]) == (2023, 360, 736)
    assert b["gesamt"]["tp"] + b["gesamt"]["fn"] == 2759
    assert sum(b["fn_klassen"].values()) == 736
    assert b["records"] == 662


def test_73_baut_das_set_aus_den_rohdaten_neu(tmp_path, monkeypatch):
    s73 = lade("yun73", "73_yun662_volltext_set.py")
    monkeypatch.setattr(sys, "argv", ["73", "--out-dir", str(tmp_path)])
    assert s73.main() == 0
    b = json.loads((tmp_path / "yun662_volltext_set.json").read_text(encoding="utf-8"))
    assert b["zaehler"]["verbleibend"] == 662
    assert b["zaehler"]["je_route"] == {"jats_xml": 654, "markdown": 8}
    assert b["zaehler"]["goldzellen_input"] == 2431
    va = b["vergleich_abstract"]["auf_662"]
    assert (va["im_input"], va["gewinn_input"], va["gewinn_material"]) == (2338, 93, 217)


def test_77_variante_ist_zellschonend(tmp_path, monkeypatch):
    s77 = lade("yun77", "77_yun662_variante.py")
    monkeypatch.setattr(sys, "argv", ["77", "--out-dir", str(tmp_path)])
    assert s77.main() == 0
    b = json.loads((tmp_path / "yun662_volltext_set_v2.json").read_text(encoding="utf-8"))
    assert b["zaehler"]["records"] == 662
    assert b["zaehler"]["gold_input"] == 2471
    assert b["zaehler"]["gold_material"] == 2555
    assert b["zaehler"]["verloren"] == 0
    assert b["zaehler"]["max_eingabe"] <= 14000
    assert b["vergleich"]["plus"] == 40


def test_74_trockenlauf_auf_v2_ist_vollstaendig(tmp_path, monkeypatch):
    s74 = lade("yun74", "74_yun662_lauf.py")
    monkeypatch.setattr(sys, "argv", ["74", "--out-dir", str(tmp_path)])
    assert s74.main() == 0
    b = json.loads((tmp_path / "pruefung.json").read_text(encoding="utf-8"))["bericht"]
    assert b["records"] == 662 and b["auftraege"] == 662
    assert b["budget_ok"] == 662 and b["prompt_limit_ok"] == 662
    assert b["eingabe_wie_manifest"] == 662 and b["tabellen_wie_manifest"] == 662
    assert b["tabellen_records"] == 534 and b["eingabe_max"] <= 14000


def test_74_basis_schreibt_in_das_basis_verzeichnis(tmp_path, monkeypatch):
    s74 = lade("yun74b", "74_yun662_lauf.py")
    monkeypatch.setattr(s74, "LAUF_BASIS", tmp_path / "basis")
    monkeypatch.setattr(sys, "argv", ["74", "--basis"])
    assert s74.main() == 0
    b = json.loads((tmp_path / "basis" / "pruefung.json").read_text(encoding="utf-8"))["bericht"]
    assert b["records"] == 662 and b["budget_ok"] == 662
    assert b["eingabe_wie_manifest"] == 662
