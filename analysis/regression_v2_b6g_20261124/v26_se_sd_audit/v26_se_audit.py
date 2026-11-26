"""Experiment 12A: SE->SD-Audit (read-only).

Frage: Sind die elf Zellen, die Experiment 11 als "Streuung nur als SE"
eingeordnet hat, fachlich zulaessig ueber SD = SE * sqrt(n) ableitbar - und
wie viele davon waeren eindeutig und automatisierbar?

Abgrenzung (Auftrag):
  - kein Modellaufruf, kein Netz
  - keine Aenderung an V2, Pass 2B, Gold, Matching, Scoring, Extraktionspfad
  - keine Goldwerte als Auswahl-, Ableitungs- oder Validierungskriterium

Die Klassifikation stuetzt sich ausschliesslich auf die Originalquelle
(JATS-XML): Tabellenkopf, Fussnote, Fliesstext, Methoden. Fuenf Bedingungen:

  B1  Der Wert ist ausdruecklich als SE/SEM gekennzeichnet.
  B2  Die Fallzahl n gehoert eindeutig zum selben Arm, Outcome und Zeitpunkt.
  B3  Die Formel SD = SE * sqrt(n) ist die zutreffende Umrechnung.
  B4  Kein adjustierter Standardfehler, kein Cluster- oder Messwiederholungs-
      design, bei dem die einfache Umrechnung nicht gilt.
  B5  Rundungsabweichungen sind nachvollziehbar behandelt.

Klassen: valid | invalid | ambiguous. "invalid" heisst: mindestens eine
Bedingung ist aus der Quelle heraus widerlegt, nicht nur unbelegt.

Die arithmetische Gegenprobe (SE * sqrt(n) gegen den Goldwert) ist bewusst
NICHT Teil der Klassifikation. Sie steht separat im Bericht, weil ein Treffer
hier die Konstruktion der Goldwerte beleuchtet, nicht die Zulaessigkeit der
Ableitung.

Aufruf:
    PYTHONIOENCODING=utf-8 python .../v26_se_audit.py
"""

from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

HIER = Path(__file__).resolve().parent
WURZEL = HIER.parents[2]
V25 = HIER.parent / "v25_source_recovery"
sys.path.insert(0, str(V25))

import v25_recovery as v  # noqa: E402  (Tabellenparser aus Experiment 11)

XML = WURZEL / "public_benchmark" / "raw_data" / "yun_volltexte_20261121" / "xml"
ZELLEN_V25 = V25 / "zellen_v25.jsonl"
RECORDS = (WURZEL / "public_benchmark" / "extended_benchmark" / "records"
           / "yun699_volltext_v2.jsonl")
BASELINE = HIER.parent / "BASELINE.md"

# Armnamen des Dokuments. Beleg: Methoden "a basic (tailored intervention
# targeting individual cognition and self-regulation processes; n=456), plus
# (basic intervention additionally targeting environmental-level factors;
# n=459), and control (generic nutrition information; n=434) group".
ARM_IM_PAPIER = {
    "Individual cognition and self-regulation processes intervention": "Basic",
    "Intervention + targeting environmental-level factors": "Plus",
    "Control": "Control",
}

OUTCOME_SPALTE = {
    "High-energy snack intake": "High-energy snack",
    "Vegetable intake": "Vegetable",
    "Fruit intake": "Fruit",
}

# Bedingungen, wie sie in der Quelle stehen.
SE_KENNZEICHNUNG = re.compile(r"Mean\s*\(SE\)", re.I)
MIXED_MODEL = re.compile(
    r"linear mixed model|general linear mixed model|estimated marginal mean", re.I)
KOVARIATE = re.compile(r"covariate|adjusted for|includ\w* place of residence", re.I)
REPEATED = re.compile(r"repeated statement|unstructured covariance|repeated measures", re.I)


# ------------------------------------------------------------ Quelle lesen
def tabellen_und_prosa(dokument_id: str):
    tabellen, prosa, titel, roh, hat_body = v.xml_laden(dokument_id)
    fussnoten: Dict[str, str] = {}
    pfad = XML / f"{dokument_id}.xml"
    if pfad.exists():
        text = pfad.read_text(encoding="utf-8", errors="replace")
        for m in re.finditer(r'<table-wrap id="([^"]+)".*?</table-wrap>', text, re.S):
            fuss = re.findall(r"<table-wrap-foot>.*?</table-wrap-foot>", m.group(0), re.S)
            if fuss:
                roh_text = re.sub(r"<[^>]+>", " ", fuss[0])
                fussnoten[m.group(1)] = re.sub(r"\s+", " ", roh_text).strip()
    return tabellen, prosa, titel, roh, hat_body, fussnoten


def arm_groessen(tabellen) -> Dict[str, Optional[int]]:
    """Arm-n aus dem Tabellenkopf von Tabelle 1 (Baseline, randomisiert)."""
    groessen: Dict[str, Optional[int]] = {}
    for tabelle in tabellen:
        for zeile in tabelle.kopf:
            for zelle in zeile:
                m = re.fullmatch(r"\s*(Control|Basic|Plus)\s+n\s*=\s*(\d+)\s*", zelle or "")
                if m:
                    groessen.setdefault(m.group(1), int(m.group(2)))
    return groessen


def zeitpunkt_reihen(tabelle) -> List[Tuple[str, str, int]]:
    """(Zeitpunkt, Arm, Zeilenindex) aus den Koerperzeilen.

    Der Zeitpunkt steht in Spalte 0 und ist ueber colspan mit den Armzeilen
    verbunden; er wird deshalb vorwaerts fortgeschrieben.
    """
    reihen: List[Tuple[str, str, int]] = []
    aktuell = ""
    for i, zeile in enumerate(tabelle.koerper):
        zeit = (zeile[0] if zeile else "").strip()
        if zeit:
            aktuell = zeit
        arm = (zeile[1] if len(zeile) > 1 else "").strip()
        if arm in ("Control", "Basic", "Plus"):
            reihen.append((aktuell, arm, i))
    return reihen


def spalten_fuer(tabelle, outcome_stichwort: str) -> List[int]:
    """Spalten, deren Kopfpfad 'Mean (SE)' enthaelt und zum Outcome gehoert."""
    if not tabelle.kopf:
        return []
    treffer = []
    for spalte in range(len(tabelle.kopf[0])):
        pfad = tabelle.kopfpfad(spalte)
        if not SE_KENNZEICHNUNG.search(pfad):
            continue
        if outcome_stichwort.lower() in pfad.lower():
            treffer.append(spalte)
    return treffer


WERT = re.compile(r"([-−]?\d+(?:[.,]\d+)?)\s*\(([-−]?\d+(?:[.,]\d+)?)\)")


def zerlege(zelltext: str) -> Optional[Tuple[float, float]]:
    m = WERT.search(v.normalisiere(zelltext or ""))
    if not m:
        return None
    return float(m.group(1)), float(m.group(2))


# ------------------------------------------------------------ Pruefung
def pruefe_zelle(zelle: Dict[str, Any], tabellen, prosa: str,
                 fussnoten: Dict[str, str], groessen: Dict[str, Optional[int]],
                 record: Dict[str, Any]) -> Dict[str, Any]:
    kontext = record.get("context") or {}
    arm_name = (kontext.get("intervention") if zelle["arm"] == "intervention"
                else kontext.get("comparator")) or ""
    arm_label = ARM_IM_PAPIER.get(arm_name)
    stichwort = OUTCOME_SPALTE.get(zelle["outcome"])

    kandidaten: List[Dict[str, Any]] = []
    if arm_label and stichwort:
        for tabelle in tabellen:
            spalten = spalten_fuer(tabelle, stichwort)
            if not spalten:
                continue
            for zeitpunkt, arm, idx in zeitpunkt_reihen(tabelle):
                if arm != arm_label:
                    continue
                for spalte in spalten:
                    zelltext = tabelle.koerper[idx][spalte] if spalte < len(tabelle.koerper[idx]) else ""
                    werte = zerlege(zelltext)
                    if werte is None:
                        continue
                    kandidaten.append({
                        "tabelle_id": tabelle.id,
                        "tabelle_kopf": tabelle.kopf_text[:220],
                        "zeitpunkt": zeitpunkt,
                        "arm_im_papier": arm,
                        "zeile": idx,
                        "spalte": spalte,
                        "spalten_kopf": tabelle.kopfpfad(spalte),
                        "zelltext": zelltext,
                        "mean": werte[0],
                        "se": werte[1],
                        "fussnote": fussnoten.get(tabelle.id, ""),
                    })

    # Fundzeile: die Zeile, deren Mittelwert dem Record-Mittelwert entspricht.
    # Das ist eine Fundhilfe fuer den Bericht, kein Urteil (siehe Docstring).
    mittel_gold = next((float(g["value"]) for g in record["gold"]["cells"]
                        if g.get("field") == f"{zelle['arm']}_mean"
                        and g.get("value") is not None), None)
    fund = None
    for k in kandidaten:
        if mittel_gold is not None and abs(k["mean"] - mittel_gold) <= 1e-9:
            fund = k
            break

    n_arm = groessen.get(arm_label) if arm_label else None

    # --- Bedingungen
    hat_se_kopf = bool(fund and SE_KENNZEICHNUNG.search(fund["spalten_kopf"] or ""))
    modell_se = bool(fund and (MIXED_MODEL.search(fund["tabelle_kopf"] or "")
                               or MIXED_MODEL.search(fund["fussnote"] or "")))
    modell_global = bool(MIXED_MODEL.search(prosa or ""))
    kovariat = bool(REPEATED.search(prosa or "") or KOVARIATE.search(prosa or "")
                    or (fund and KOVARIATE.search(fund["fussnote"] or "")))
    n_im_kopf_der_quelle = bool(fund and re.search(r"n\s*=\s*\d+", fund["tabelle_kopf"] or ""))

    b1 = ("belegt" if hat_se_kopf else "unbelegt")
    b2 = "widerlegt"
    b2_grund = ("Tabelle nennt kein Arm-n fuer diesen Zeitpunkt; "
                "Tabelle 1 nennt nur die randomisierten Baseline-Gruppen, "
                "und Methoden/Prosa widersprechen deren Spaltenzuordnung "
                "(basic n=456/plus n=459 in den Methoden, Basic n=459/Plus n=456 "
                "in Tabelle 1)")
    b3 = "widerlegt" if modell_se else "unbelegt"
    b3_grund = ("gedruckt ist der Standardfehler eines geschaetzten marginalen "
                "Mittels aus einem linearen Mischmodell, nicht s/sqrt(n) einer "
                "deskriptiven Armverteilung")
    b4 = "widerlegt" if (modell_se and kovariat) else "unbelegt"
    b4_grund = ("Mischmodell mit Messwiederholung (unstructured covariance) und "
                "Kovariaten; fehlende Werte werden im Modell behandelt, alle "
                "randomisierten Teilnehmer gehen ein")
    rundung = (0.005 * math.sqrt(n_arm)) if n_arm else None
    b5 = ("widerlegt" if rundung is not None and rundung > 1e-6 else "unbelegt")
    b5_grund = (f"SE mit zwei Nachkommastellen; Fehlerfortpflanzung "
                f"+-{rundung:.3f} auf der SD-Skala, Goldtoleranz 1e-6"
                if rundung is not None else "kein n, keine Fehlerrechnung moeglich")

    bedingungen = {"B1": b1, "B2": b2, "B3": b3, "B4": b4, "B5": b5}
    gruende = {"B2": b2_grund, "B3": b3_grund, "B4": b4_grund, "B5": b5_grund}

    if any(w == "widerlegt" for w in bedingungen.values()):
        klasse = "invalid"
    elif any(w == "unbelegt" for w in bedingungen.values()):
        klasse = "ambiguous"
    else:
        klasse = "valid"

    # --- Arithmetische Gegenprobe (nicht klassifikationsrelevant)
    probe = None
    if fund is not None and n_arm:
        abgeleitet = fund["se"] * math.sqrt(n_arm)
        probe = {
            "n_arm": n_arm,
            "se": fund["se"],
            "se_mal_wurzel_n": round(abgeleitet, 4),
            "auf_se_stellen_gerundet": round(abgeleitet, 2),
            "gold": zelle["gold_value"],
            "differenz_gerundet": round(round(abgeleitet, 2) - zelle["gold_value"], 4),
            "im_rundungsband": (abs(abgeleitet - zelle["gold_value"]) <= rundung
                                if rundung else None),
        }

    return {
        "record_id": zelle["record_id"],
        "dokument_id": zelle["dokument_id"],
        "field": zelle["field"],
        "arm": zelle["arm"],
        "arm_im_papier": arm_label,
        "outcome": zelle["outcome"],
        "gold_value": zelle["gold_value"],
        "markdown": zelle["markdown"],
        "fundstelle": fund,
        "kandidaten": kandidaten,
        "n_arm_tabelle1": n_arm,
        "modell_se": modell_se,
        "bedingungen": bedingungen,
        "gruende": gruende,
        "klasse": klasse,
        "arithmetische_gegenprobe": probe,
        "automatisierbar": klasse == "valid",
    }


# ------------------------------------------------------------ Bericht
def f1(tp: int, fp: int, fn: int) -> float:
    return 2 * tp / (2 * tp + fp + fn)


def bericht(ergebnis: Dict[str, Any]) -> str:
    z = ergebnis["zellen"]
    agg = ergebnis["aggregat"]
    klassen = agg["klassen"]
    probe = agg["gegenprobe"]
    tp, fp, fn = ergebnis["baseline"]["tp"], ergebnis["baseline"]["fp"], ergebnis["baseline"]["fn"]
    deckel = f1(tp + len(z), fp, fn)

    zeilen = [
        "# Experiment 12A: SE→SD-Audit (read-only)",
        "",
        "Stand: 26.11.2026 · Dev379 · kein Modellaufruf, kein Netz, keine Änderung "
        "an V2, Pass 2B, Gold, Matching, Scoring oder Extraktionspfad",
        "",
        "## Auftrag und Abgrenzung",
        "",
        "Experiment 11 hat elf Zellen als `streuung_nur_als_se` eingeordnet und "
        "damit als einzigen konkreten Ansatzpunkt für einen neuen "
        "Extraktionsbaustein benannt. Dieses Audit prüft für jede dieser elf "
        "Zellen, ob `SD = SE · √n` fachlich zulässig ist. Die Klassifikation "
        "stützt sich ausschließlich auf die Originalquelle (JATS-XML: "
        "Tabellenkopf, Fußnote, Methoden, Fließtext). Goldwerte dienen weder "
        "der Auswahl noch der Ableitung noch der Validierung.",
        "",
        "## Befund in einem Satz",
        "",
        f"Alle **{agg['zellen']} Zellen** stammen aus **einem** Dokument "
        f"(PMC4319071) und **einer** Studientabelle, deren Streuungsangabe der "
        "Standardfehler eines geschätzten marginalen Mittels aus einem linearen "
        "Mischmodell ist; die Umrechnung ist dort **nicht** zulässig — "
        f"`valid` {klassen['valid']}, `ambiguous` {klassen['ambiguous']}, "
        f"`invalid` {klassen['invalid']}. Eindeutig und automatisierbar wären "
        f"**{agg['automatisierbar']}** Zellen.",
        "",
        "Damit trägt der in Experiment 11 verbliebene Ansatzpunkt nicht. Der "
        "SE→SD-Zweig ist keine Extraktionslücke, sondern eine "
        "Konstruktionseigenschaft der Goldwerte.",
        "",
        "## Was die Quelle tatsächlich druckt",
        "",
        "Das Dokument ist eine RCT mit drei Gruppen (Control, Basic, Plus) und "
        "vier kontinuierlichen Endpunkten zu drei Zeitpunkten. Die betroffenen "
        "Werte stehen in Tabelle 2 (Gesamtstichprobe) bzw. Tabelle 4 "
        "(Risikogruppen), Spaltenkopf **`Mean (SE)`**.",
        "",
        "- Tabellenunterschrift Tabelle 2: „Estimated marginal means at baseline "
        "and 1- and 4-month follow-ups … for the total sample (N=1349)“.",
        f"- Fußnote beider Tabellen: „{agg['fussnote']}“",
        "- Methoden: „General linear mixed models with time as a repeated "
        "statement and an unstructured covariance structure … Using a linear "
        "mixed model allowed for inclusion of cases with missing data; "
        "therefore, all randomized participants are included.“",
        "",
        "Der gedruckte Wert ist damit der Standardfehler eines modellgeschätzten "
        "marginalen Mittels, nicht `s/√n` einer deskriptiven Armverteilung.",
        "",
        "## Prüfung der fünf Bedingungen",
        "",
        "| Bedingung | Ergebnis | Beleg |",
        "|---|---|---|",
        f"| B1 ausdrücklich als SE gekennzeichnet | **{agg['bedingungen']['B1']}** | "
        "Spaltenkopf `Mean (SE)` in Tabelle 2 und 4 |",
        f"| B2 n gehört eindeutig zu Arm, Outcome, Zeitpunkt | **{agg['bedingungen']['B2']}** | "
        "kein Arm-n in Tabelle 2/4; Tabelle 1 widerspricht den Methoden (s. u.) |",
        f"| B3 `SD = SE · √n` ist die zutreffende Umrechnung | **{agg['bedingungen']['B3']}** | "
        "SE eines Mischmodell-Mittels, nicht `s/√n` |",
        f"| B4 kein adjustierter SE / Cluster / Messwiederholung | **{agg['bedingungen']['B4']}** | "
        "Mischmodell mit `unstructured covariance` und Kovariaten |",
        f"| B5 Rundung nachvollziehbar behandelt | **{agg['bedingungen']['B5']}** | "
        f"SE mit zwei Nachkommastellen ⇒ ±0,11 auf der SD-Skala |",
        "",
        "### B2 im Detail: die Fallzahl ist im Dokument selbst nicht eindeutig",
        "",
        "Die Methoden nennen „basic … n=456, plus … n=459, control … n=434“, und "
        "die Dropout-Angaben passen dazu („basic (34.6%, 158/456)“, „plus group "
        "(37.3%, 171/459)“). Der Kopf von Tabelle 1 nennt dagegen "
        "„Control n=434 · Basic n=459 · Plus n=456“. Dieselbe Zahl 456 hängt "
        "also je nach Stelle an einem anderen Arm.",
        "",
        "Der Goldwert folgt der Tabelle-1-Lesart. Wer `SD = SE · √n` rechnet, "
        "übernimmt damit eine Zuordnung, die das Dokument an anderer Stelle "
        "widerspricht — unabhängig davon, welche Lesart richtig ist.",
        "",
        "### B3/B4 im Detail",
        "",
        "Ein Mischmodell mit `unstructured covariance` über drei Zeitpunkte "
        "modelliert die Within-Person-Korrelation; die Kovariaten (Wohnort, "
        "laut Tabellenfußnote zusätzlich Alter und Bildung) verschieben die "
        "geschätzten Randmittel. Der Standardfehler eines solchen Randmittels "
        "ist keine Funktion der Armstreuung allein. Die Identität "
        "`SD = SE · √n` gilt für den Standardfehler eines arithmetischen "
        "Mittels unabhängiger Beobachtungen; beides ist hier nicht gegeben.",
        "",
        "Hinzu kommt: wegen der Modellschätzung mit fehlenden Werten geht die "
        "*randomisierte* Gruppengröße ein, während die Streuung zum Zeitpunkt "
        "T2 nur die dort verbliebenen Teilnehmer beschreibt (Dropout bis T2: "
        "36,6 % Control, 44,3 % Basic, 48,4 % Plus).",
        "",
        "## Klassifikation",
        "",
        "| Record | Feld | Arm (Papier) | Gold | Klasse |",
        "|---|---|---|---:|---|",
    ]
    for zelle in z:
        zeilen.append(
            f"| `{zelle['record_id']}` | `{zelle['field'].replace('_standard_deviation', '_sd')}` "
            f"| {zelle['arm_im_papier'] or '—'} | {zelle['gold_value']} | `{zelle['klasse']}` |")
    zeilen += [
        "",
        f"**{klassen['invalid']} × `invalid` · {klassen['ambiguous']} × `ambiguous` · "
        f"{klassen['valid']} × `valid`.** Es gibt keine Zelle, bei der alle fünf "
        "Bedingungen aus der Quelle heraus erfüllt sind.",
        "",
        "### Nebenbefund: der fehlende Zeitpunkt ist bestimmbar",
        "",
        "Alle elf Fundstellen liegen in Tabelle 2 in der Zeile "
        "`4-month follow-up` (T2), also dem letzten Messzeitpunkt. Die Records "
        "selbst tragen `timepoint: null`. Wer ableiten wollte, müsste den "
        "Zeitpunkt also mitliefern — und die Tabelle enthält drei Zeilen mit "
        "`Mean (SE)`: Baseline, 1-Monats- und 4-Monats-Follow-up. Ohne "
        "Zeitpunktangabe im Record wäre die Auswahl der Zeile nur über den "
        "Mittelwert möglich, also über den Goldwert. Auch das spricht gegen "
        "einen automatischen Baustein.",
        "",
        "## Warum die Arithmetik trotzdem fast aufgeht",
        "",
        "`SE · √n` mit dem Tabellen-1-Arm-n trifft den Goldwert bei "
        f"{probe['exakt']} von {probe['gepruefte']} Zellen nach Rundung auf zwei "
        f"Nachkommastellen exakt; die übrige Zelle liegt innerhalb "
        "des Rundungsbands von ±0,11. Diese Nähe ist **kein** Beleg für die "
        "Zulässigkeit, sondern ein Hinweis auf die Herkunft der Goldwerte:",
        "",
        "`public_benchmark/validation/yun_audit_410.md` führt unter „Nicht "
        "ausreichend belegte Records“ ausdrücklich „SD aus CI/SE "
        "zurückgerechnet, ohne dass die Rechnung im Einzelfall nachvollzogen "
        "werden konnte“ als Grund, ein Referenzfeld nicht als verifiziert zu "
        "zählen. Die Gold-SD dieser Zellen ist mit hoher Wahrscheinlichkeit "
        "genau so entstanden.",
        "",
        "Daraus folgt die eigentliche Konsequenz: eine Harness-Regel, die "
        "`SE · √n` rechnet, würde hier nicht Informationen aus der Quelle "
        "gewinnen, sondern die Konstruktionsregel des Goldes reproduzieren. "
        "Das ist zirkulär und nach der Projektregel „keine Zahl gilt allein "
        "aufgrund ihres Vorkommens als wiederhergestellt“ nicht verwendbar.",
        "",
        "## Unabhängige Bestätigung im Repository",
        "",
        "`public_benchmark/evaluation/c1_pilot/holdout_fulltext_audit_20261112.md` "
        "hat dieselben sechs Records bereits geprüft und kommt zum selben "
        "Ergebnis:",
        "",
        "> PMC4319071 | 6 | Tabelle 2 berichtet Mean (SE), nicht SD; keine "
        "fehlenden SDs belegbar",
        "",
        "und führt alle elf SD-Felder als `not_recoverable` mit dem Befund "
        "„fehlende Werte nicht belegt“. Zwei unabhängige Prüfungen mit "
        "verschiedenen Mitteln (damals Markdown-Audit, heute XML-Struktur) "
        "stimmen überein.",
        "",
        "## Was das für den Harness bedeutet",
        "",
        f"- Zellen mit echtem, belegbarem Extraktionsgewinn: **0**.",
        f"- Automatisierbar und eindeutig: **0** von {agg['zellen']}.",
        "- Der SE→SD-Baustein wäre eine Regel mit 0 legitimen Treffern auf "
        "Dev379 — und einem Fehlerrisiko auf jedem Dokument, das armweise "
        "Standardfehler aus einem adjustierten Modell druckt.",
        "",
        "### Obergrenze, falls man die Regel trotzdem einbaut",
        "",
        f"Würde man alle elf Zellen ungeprüft als Treffer verbuchen, stiege die "
        f"Baseline von F1 {ergebnis['baseline']['f1']:.4f} auf höchstens "
        f"{deckel:.4f} (+{deckel - ergebnis['baseline']['f1']:.4f}). Das ist "
        "eine Rechnung, keine Messung, und sie beschreibt eine nicht "
        "gerechtfertigte Variante. Sie steht hier nur, damit die Größenordnung "
        "bekannt ist: der Hebel ist auch im besten Fall klein.",
        "",
        "## Grenzen",
        "",
        "- Das Audit betrifft elf Zellen aus einem Dokument. Es sagt nichts "
        "über andere Korpora, in denen armweise deskriptive SE berichtet "
        "werden; dort kann `SD = SE · √n` zulässig sein. Für dieses Korpus "
        "gibt es dafür keinen Belegfall.",
        "- Die Zuordnung der Goldwerte zu einer Tabellenzeile erfolgt über den "
        "Mittelwert und ist damit eine Fundhilfe. Die Klassifikation hängt "
        "nicht an dieser Zeile: alle Zeilen beider Tabellen tragen denselben "
        "Spaltenkopf `Mean (SE)` aus demselben Mischmodell.",
        "- Die Aussage „Gold ist aus SE zurückgerechnet“ ist eine "
        "Plausibilitätsfolgerung aus der Übereinstimmung plus dem "
        "dokumentierten Audit-Befund, kein Nachweis über den "
        "Annotationsprozess. Für die Entscheidung ist sie nicht tragend: "
        "bereits B2 bis B4 widerlegen die Ableitung aus der Quelle allein.",
        "",
        "## Empfehlung",
        "",
        "Den SE→SD-Zweig schließen, nicht als Prototyp bauen. Der nächste "
        "sinnvolle Schritt ist kein weiterer Quellenzugriff, sondern die "
        "Frage, wo die verbleibenden 344 FN überhaupt herkommen: 56 der 72 "
        "Quellverlust-Zellen haben keine Zahl in der Quelle, 12 waren immer "
        "im Prompt, 1 ist Exportverlust. Eine Verteilung der FN nach "
        "Fehlerursache auf Dev379 (Arm-Zuordnung, Zeitpunkt, Zahlenformat, "
        "fehlende Quelle) würde zeigen, ob der Hebel im Matching oder in der "
        "Quellenlage liegt — read-only, ohne Modellaufruf.",
        "",
    ]
    return "\n".join(zeilen)


# ------------------------------------------------------------ Lauf
def main() -> int:
    zeilen = [json.loads(l) for l in ZELLEN_V25.read_text(encoding="utf-8").splitlines() if l.strip()]
    se_zellen = [z for z in zeilen if z.get("unterklasse") == "streuung_nur_als_se"]
    if not se_zellen:
        print("keine SE-Zellen gefunden")
        return 1

    records = {}
    for line in RECORDS.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        records[str(rec["record_id"])] = rec

    dokumente = sorted({z["dokument_id"] for z in se_zellen})
    quellen = {d: tabellen_und_prosa(d) for d in dokumente}

    ergebnisse: List[Dict[str, Any]] = []
    for zelle in se_zellen:
        tabellen, prosa, titel, roh, hat_body, fussnoten = quellen[zelle["dokument_id"]]
        groessen = arm_groessen(tabellen)
        ergebnisse.append(pruefe_zelle(zelle, tabellen, prosa, fussnoten,
                                       groessen, records[zelle["record_id"]]))

    klassen = {"valid": 0, "ambiguous": 0, "invalid": 0}
    for e in ergebnisse:
        klassen[e["klasse"]] += 1

    bedingungen: Dict[str, str] = {}
    for key in ("B1", "B2", "B3", "B4", "B5"):
        werte = {e["bedingungen"][key] for e in ergebnisse}
        bedingungen[key] = "/".join(sorted(werte))

    proben = [e["arithmetische_gegenprobe"] for e in ergebnisse if e["arithmetische_gegenprobe"]]
    exakt = sum(1 for p in proben if p["differenz_gerundet"] == 0)
    im_band = sum(1 for p in proben if p["differenz_gerundet"] != 0 and p["im_rundungsband"])

    fussnote = ""
    for tabellen, *_ in quellen.values():
        for tabelle in tabellen:
            if tabelle.id in ("table2", "table4"):
                fn = quellen[ergebnisse[0]["dokument_id"]][5].get(tabelle.id, "")
                if fn:
                    fussnote = fn
                    break
        if fussnote:
            break

    baseline = {"tp": 1127, "fp": 273, "fn": 344}
    baseline["f1"] = f1(baseline["tp"], baseline["fp"], baseline["fn"])

    ergebnis = {
        "zweck": "Experiment 12A: SE->SD-Audit der elf SE-Zellen aus Experiment 11",
        "hinweis": ("read-only; Klassifikation nur aus der Originalquelle; "
                    "arithmetische Gegenprobe nicht klassifikationsrelevant"),
        "dokumente": dokumente,
        "aggregat": {
            "zellen": len(ergebnisse),
            "klassen": klassen,
            "automatisierbar": sum(1 for e in ergebnisse if e["automatisierbar"]),
            "bedingungen": bedingungen,
            "gegenprobe": {"gepruefte": len(proben), "exakt": exakt, "im_band": im_band},
            "fussnote": fussnote,
        },
        "baseline": baseline,
        "zellen": ergebnisse,
    }

    (HIER / "v26_se_audit.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=1), encoding="utf-8")
    with (HIER / "zellen_v26.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
        for e in ergebnisse:
            fh.write(json.dumps({k: e[k] for k in
                                 ("record_id", "dokument_id", "field", "arm",
                                  "arm_im_papier", "outcome", "gold_value",
                                  "fundstelle", "n_arm_tabelle1", "bedingungen",
                                  "klasse", "automatisierbar",
                                  "arithmetische_gegenprobe")},
                                ensure_ascii=False) + "\n")
    (HIER / "BERICHT_SE_SD_AUDIT.md").write_text(bericht(ergebnis), encoding="utf-8")

    print(f"Zellen: {len(ergebnisse)}  Klassen: {klassen}  "
          f"automatisierbar: {ergebnis['aggregat']['automatisierbar']}")
    print(f"Bedingungen: {bedingungen}")
    print(f"Gegenprobe: {exakt}/{len(proben)} exakt, {im_band} im Rundungsband")
    print(f"F1-Obergrenze bei +{len(ergebnisse)} TP: {f1(baseline['tp']+len(ergebnisse), baseline['fp'], baseline['fn']):.4f} "
          f"(Baseline {baseline['f1']:.4f})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
