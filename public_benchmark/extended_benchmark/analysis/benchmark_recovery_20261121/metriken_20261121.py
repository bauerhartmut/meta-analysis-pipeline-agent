#!/usr/bin/env python3
"""Einheitliche Zellmetriken fuer den Yun-Benchmark (Stand 21.11.2026).

Warum dieses Modul existiert
----------------------------
Im Projekt liefen zwei Bewertungen nebeneinander, ohne dass die Definitionen
je in einer Datei standen:

* ``yun_full/auswerte_yun699.py`` (alte Logik, ergab 0,8369 auf 20 Records):
  Schluessel ist **nur das Feld**, je Feld gewinnt die erste Zelle, Zellen ohne
  Goldannotation zaehlen nicht als falsch, Precision ist
  ``richtig / (richtig + falsch)``.
* ``yun_full/werte_p5_aus.py`` (P5-Logik): Schluessel ist **Feld und Arm**,
  jede Vorhersagezelle wird hoechstens einmal verbraucht, Dubletten und
  Fremdschluessel sind falsch positiv, Precision ist ``TP / (TP + FP)``.

Beide Logiken werden hier unveraendert nachgebaut, damit die alten Zahlen
exakt reproduzierbar bleiben. Zusaetzlich wird der Bewertungsumfang explizit
gemacht: **End-to-End** (alle Goldzellen zaehlen, fehlende Vorhersagen sind
Recall-Verlust) und **Conditional** (nur Records mit Vorhersagezellen).

Definitionen (verbindlich, nicht still aenderbar)
------------------------------------------------
Eine **Goldzelle** ist ein Eintrag in ``record["gold"]["cells"]`` mit
numerischem ``value``. Goldzellen ohne Zahl sind nicht bewertbar und stehen in
``goldzellen_ohne_wert``.

* **TP**: Goldzelle, fuer die eine noch freie Vorhersagezelle mit gleichem
  Schluessel und ``|ist - soll| <= TOLERANZ`` existiert.
* **FN**: Goldzelle ohne eine solche Vorhersagezelle.
* **FP**: jede Vorhersagezelle mit numerischem Wert, die nicht als TP
  verbraucht wurde. In der P5-Logik sind das Dubletten, falsche Werte und
  Fremdschluessel gemeinsam; in der alten Logik werden Dubletten je Feld
  verworfen und Fremdschluessel getrennt gezaehlt (``ohne_gold``).
* **Records ohne Goldzelle**: Ein Record, dessen Gold keine einzige numerische
  Zelle traegt, ist nicht bewertbar. Seine Vorhersagezellen zaehlen **nicht**
  als FP (das Gold kann unvollstaendig sein), sondern stehen in
  ``zellen_ohne_gold``. Diese Regel folgt ``yun_full/werte_p5_aus.py``; ohne sie
  wuerde eine Antwort auf einen nicht annotierten Record als Fehler erscheinen.
* **End-to-End**: Grundgesamtheit sind alle Records. Ein Record ohne
  Vorhersagezeile traegt seine Goldzellen als FN bei; diese stehen zusaetzlich
  in ``fn_ohne_vorhersage``, damit ein fehlender Lauf von einem falschen Wert
  unterscheidbar bleibt.
* **Conditional**: bewertet werden nur Records mit mindestens einer numerischen
  Vorhersagezelle. Gold und Vorhersage anderer Records gehen in keinen Zaehler
  ein. Der Recall heisst dann ausdruecklich "Recall auf den bearbeiteten
  Records".

Aufruf: nur Import. Die Skripte dieses Ordners rechnen damit; die Tests in
``public_benchmark/tests/test_benchmark_recovery_20261121.py`` pinnen die
Definitionen.
"""

from __future__ import annotations

from typing import Any, Iterable

TOLERANZ = 1e-6

MODI = ("feld_arm", "feld")
UMFAENGE = ("end_to_end", "conditional")


def zahl(wert: Any) -> float | None:
    """Numerischer Wert einer Zelle oder None (leer, Text, unlesbar)."""
    if wert is None:
        return None
    if isinstance(wert, bool):
        return None
    if isinstance(wert, (int, float)):
        return float(wert)
    text = str(wert).strip().replace(",", ".")
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def arm_von(zelle: dict[str, Any]) -> str:
    """Arm aus der Zelle, sonst aus dem Feldpraefix (Gold und Vorhersage tragen beides)."""
    arm = str(zelle.get("arm") or "").strip().lower()
    if arm:
        return arm
    feld = str(zelle.get("field") or "")
    if feld.startswith("intervention"):
        return "intervention"
    if feld.startswith("comparator"):
        return "comparator"
    return ""


def schluessel(zelle: dict[str, Any], modus: str) -> tuple[str, ...]:
    if modus not in MODI:
        raise ValueError(f"unbekannter Modus {modus!r}; erlaubt: {MODI}")
    feld = str(zelle.get("field") or "")
    if modus == "feld":
        return (feld,)
    return (feld, arm_von(zelle))


def gold_zellen(record: dict[str, Any]) -> list[dict[str, Any]]:
    return list(((record.get("gold") or {}).get("cells")) or [])


def vorhersage_zellen(zeile: dict[str, Any] | None) -> list[dict[str, Any]]:
    if not zeile:
        return []
    return list(((zeile.get("predicted") or {}).get("cells")) or [])


def _aufbereiten(
    zeilen: list[dict[str, Any]], modus: str
) -> tuple[list[tuple[tuple[str, ...], float]], int]:
    """Vorhersagezellen als (Schluessel, Wert) plus Anzahl verworfener Dubletten.

    In der Feld-Logik gewinnt die erste Zelle je Feld; weitere Zellen desselben
    Feldes werden verworfen, nicht als FP gezaehlt (so zaehlt das Original).
    """
    aus: list[tuple[tuple[str, ...], float]] = []
    gesehen: set[tuple[str, ...]] = set()
    verworfen = 0
    for zelle in zeilen:
        wert = zahl(zelle.get("value"))
        if wert is None:
            continue
        key = schluessel(zelle, modus)
        if modus == "feld" and key in gesehen:
            verworfen += 1
            continue
        gesehen.add(key)
        aus.append((key, wert))
    return aus, verworfen


def bewerte(
    records: list[dict[str, Any]],
    predictions: dict[str, dict[str, Any]],
    *,
    modus: str = "feld_arm",
    umfang: str = "end_to_end",
    toleranz: float = TOLERANZ,
) -> dict[str, Any]:
    """Zellbilanz und Deckung nach den Definitionen im Modulkopf."""
    if umfang not in UMFAENGE:
        raise ValueError(f"unbekannter Umfang {umfang!r}; erlaubt: {UMFAENGE}")

    tp = fp = fn = 0
    fn_ohne_vorhersage = 0
    goldzellen = goldzellen_bewertbar = goldzellen_ohne_wert = 0
    vorhersagezellen = adressiert = 0
    dubletten_verworfen = 0
    zellen_ohne_gold = 0
    fp_dublette = fp_wert = fp_fremdschluessel = 0

    records_gesamt = len(records)
    records_mit_zeile = records_mit_zellen = records_vollstaendig = 0
    records_ohne_gold = records_ohne_vorhersage = 0
    records_bewertet = 0

    for record in records:
        rid = str(record["record_id"])
        gold = gold_zellen(record)
        zeile = predictions.get(rid)
        goldzellen_gesamt_record = len(gold)
        goldzellen += goldzellen_gesamt_record

        vor, verworfen = _aufbereiten(vorhersage_zellen(zeile), modus)
        dubletten_verworfen += verworfen

        if zeile is not None:
            records_mit_zeile += 1
        if vor:
            records_mit_zellen += 1
        else:
            records_ohne_vorhersage += 1

        gold_bewertbar_record = sum(1 for zelle in gold if zahl(zelle.get("value")) is not None)
        if not gold_bewertbar_record:
            records_ohne_gold += 1
            zellen_ohne_gold += len(vor)
            continue

        bewertet = umfang == "end_to_end" or bool(vor)
        if not bewertet:
            continue
        records_bewertet += 1

        # Vollstaendigkeit: jeder Goldschluessel hat eine Vorhersagezelle.
        vor_schluessel = {key for key, _ in vor}
        gold_schluessel = [schluessel(zelle, modus) for zelle in gold if zahl(zelle.get("value")) is not None]
        if gold_schluessel and vor and all(key in vor_schluessel for key in gold_schluessel):
            records_vollstaendig += 1

        verbraucht = [False] * len(vor)
        record_tp = 0
        for zelle in gold:
            soll = zahl(zelle.get("value"))
            if soll is None:
                goldzellen_ohne_wert += 1
                continue
            goldzellen_bewertbar += 1
            key = schluessel(zelle, modus)
            if key in vor_schluessel:
                adressiert += 1
            treffer = None
            for i, (vor_key, wert) in enumerate(vor):
                if verbraucht[i] or vor_key != key:
                    continue
                if abs(wert - soll) <= toleranz:
                    treffer = i
                    break
            if treffer is None:
                fn += 1
                if not vor:
                    fn_ohne_vorhersage += 1
            else:
                verbraucht[treffer] = True
                tp += 1
                record_tp += 1

        vorhersagezellen += len(vor)
        gold_keys = set(gold_schluessel)
        for i, (vor_key, _wert) in enumerate(vor):
            if verbraucht[i]:
                continue
            fp += 1
            if vor_key not in gold_keys:
                fp_fremdschluessel += 1
            elif any(
                verbraucht[j] and vor[j][0] == vor_key for j in range(len(vor))
            ):
                fp_dublette += 1
            else:
                fp_wert += 1
        _ = record_tp

    precision = tp / (tp + fp) if (tp + fp) else None
    recall = tp / (tp + fn) if (tp + fn) else None
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision is not None and recall is not None and (precision + recall)
        else None
    )
    return {
        "modus": modus,
        "umfang": umfang,
        "toleranz": toleranz,
        "records_gesamt": records_gesamt,
        "records_bewertet": records_bewertet,
        "records_mit_zeile": records_mit_zeile,
        "records_mit_zellen": records_mit_zellen,
        "records_vollstaendig": records_vollstaendig,
        "records_ohne_gold": records_ohne_gold,
        "records_ohne_vorhersage": records_ohne_vorhersage,
        "goldzellen": goldzellen,
        "goldzellen_bewertbar": goldzellen_bewertbar,
        "goldzellen_ohne_wert": goldzellen_ohne_wert,
        "vergleichbare_zellen": adressiert,
        "vorhersagezellen": vorhersagezellen,
        "dubletten_verworfen": dubletten_verworfen,
        "tp": tp,
        "fp": fp,
        "fp_dublette": fp_dublette,
        "fp_wert": fp_wert,
        "fp_fremdschluessel": fp_fremdschluessel,
        "zellen_ohne_gold": zellen_ohne_gold,
        "fn": fn,
        "fn_ohne_vorhersage": fn_ohne_vorhersage,
        "precision": round(precision, 6) if precision is not None else None,
        "recall": round(recall, 6) if recall is not None else None,
        "f1": round(f1, 6) if f1 is not None else None,
    }


def bewerte_yun_alt(
    records: list[dict[str, Any]],
    predictions: dict[str, dict[str, Any]],
    *,
    toleranz: float = 1e-9,
) -> dict[str, Any]:
    """Historische Logik aus ``yun_full/auswerte_yun699.py``, 1:1 nachgebaut.

    Sie ist der Ursprung der Zahlen 0,8324/0,6102/0,7042 (60 Records) und
    0,9365/0,7564/0,8369 (20 Records). Bewusst unveraendert uebernommen:

    * Schluessel ist nur das Feld; je Feld gewinnt die **erste** Zelle.
    * Gold wird als Dict Feld -> Wert gelesen, spaetere Dubletten ueberschreiben.
    * ``falsch`` = Feld vorhanden, Wert abweichend. ``fehlend`` = Feld fehlt.
    * Precision = ``richtig / (richtig + falsch)``; Zellen ohne Goldannotation
      zaehlen **nicht** als falsch, sondern stehen in ``ohne_gold``.
    * Recall = ``richtig / (richtig + falsch + fehlend)``.

    Diese Logik ist nicht die empfohlene (sie verschweigt Dubletten und
    bewertet nur Records, die ueberhaupt eine Zeile haben), sondern die
    Reproduktion des Altwerts.
    """
    richtig = falsch = fehlend = ohne_gold = 0
    summe_abweichung = 0.0
    abweichungen: list[dict[str, Any]] = []
    for record in records:
        rid = str(record["record_id"])
        gold = {str(c.get("field") or ""): zahl(c.get("value")) for c in gold_zellen(record)}
        gesehen: dict[str, float] = {}
        for zelle in vorhersage_zellen(predictions.get(rid)):
            feld = str(zelle.get("field") or "")
            wert = zahl(zelle.get("value"))
            if wert is not None and feld not in gesehen:
                gesehen[feld] = wert
        for feld, soll in gold.items():
            if soll is None:
                continue
            if feld not in gesehen:
                fehlend += 1
                continue
            if abs(gesehen[feld] - soll) <= toleranz:
                richtig += 1
            else:
                falsch += 1
                summe_abweichung += abs(gesehen[feld] - soll)
                abweichungen.append({"record_id": rid, "field": feld, "gold": soll,
                                     "modell": gesehen[feld]})
        for feld in gesehen:
            if feld not in gold:
                ohne_gold += 1
    gemeldet = richtig + falsch
    goldzellen = richtig + falsch + fehlend
    precision = richtig / gemeldet if gemeldet else None
    recall = richtig / goldzellen if goldzellen else None
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision is not None and recall is not None and (precision + recall)
        else None
    )
    return {
        "logik": "yun_alt (auswerte_yun699.py)",
        "records": len(records),
        "goldzellen": goldzellen,
        "richtig": richtig,
        "falsch": falsch,
        "fehlend": fehlend,
        "ohne_gold": ohne_gold,
        "precision": round(precision, 6) if precision is not None else None,
        "recall": round(recall, 6) if recall is not None else None,
        "f1": round(f1, 6) if f1 is not None else None,
        "precision_inkl_zellen_ohne_gold": round(richtig / (gemeldet + ohne_gold), 6)
        if (gemeldet + ohne_gold)
        else None,
        "mae": round(summe_abweichung / gemeldet, 6) if gemeldet else None,
        "abweichungen": abweichungen,
    }


def kennzahlen_text(k: dict[str, Any]) -> str:
    """Kurze Zeile fuer die Konsolenausgabe."""
    def fmt(wert: Any) -> str:
        return "n. d." if wert is None else f"{wert:.4f}"

    return (
        f"{k['modus']:<8} {k['umfang']:<12} Records {k['records_bewertet']:>3}/{k['records_gesamt']:<3} "
        f"TP {k['tp']:>4} FP {k['fp']:>4} FN {k['fn']:>4} "
        f"(davon ohne Vorhersage {k['fn_ohne_vorhersage']:>4}) "
        f"P {fmt(k['precision'])} R {fmt(k['recall'])} F1 {fmt(k['f1'])}"
    )


def indiziere(zeilen: Iterable[dict[str, Any]], modell: str | None = None) -> dict[str, dict[str, Any]]:
    """Predictions nach record_id indizieren; optional nur ein Modell."""
    aus: dict[str, dict[str, Any]] = {}
    for zeile in zeilen:
        if modell is not None and zeile.get("model") != modell:
            continue
        rid = zeile.get("record_id")
        if rid:
            aus[str(rid)] = zeile
    return aus
