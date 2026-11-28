"""Liest JATS-Tabellen als Matrix, mit rowspan/colspan-Unterstuetzung.

Hintergrund: In den Europe-PMC-XMLs der acht Studien stehen die Wirksamkeits-
werte in Tabellen, deren Parameterzeilen rowspan/colspan nutzen. Ein flaches
Einsammeln aller <td> verschiebt dann die Spalten und ordnet Zahlen dem
falschen Dosisarm zu. Diese Datei baut deshalb die Tabelle so auf, wie sie im
PDF aussieht, und gibt je Zelle die Zeilen-/Spaltenindizes zurueck, damit
jeder extrahierte Wert mit Tabellenzeile belegbar ist.

Nur Lesen, keine Interpretation: welche Spalte welcher Arm ist, entscheidet
der Aufrufer (und im Bericht steht die Zuordnung als Zitat).
"""

import re

from xml.etree import ElementTree as ET

XSI = "{http://www.w3.org/1999/xlink}"


def _txt(element):
    return re.sub(r"\s+", " ", "".join(element.itertext())).strip()


def _span(cell, name):
    try:
        return max(1, int(cell.get(name) or 1))
    except (TypeError, ValueError):
        return 1


def tabelle_als_matrix(tabelle):
    """Gibt (zeilen, spalten, zellen) zurueck.

    ``zellen`` ist eine Liste von Dicts mit ``text``, ``zeile``, ``spalte``,
    ``zeilenspanne``, ``spaltenspanne`` und ``kopf`` (True fuer <th>).
    """
    grid = {}
    zeile = 0
    for tr in tabelle.iter("tr"):
        spalte = 0
        for zelle in list(tr.findall("th")) + list(tr.findall("td")):
            while (zeile, spalte) in grid:
                spalte += 1
            rs = _span(zelle, "rowspan")
            cs = _span(zelle, "colspan")
            for dz in range(rs):
                for ds in range(cs):
                    grid[(zeile + dz, spalte + ds)] = (
                        _txt(zelle) if dz == 0 and ds == 0 else ""
                    )
            spalte += cs
        zeile += 1
    if not grid:
        return [], 0, []
    zeilen = max(z for z, _ in grid) + 1
    spalten = max(s for _, s in grid) + 1
    return (
        [[grid.get((z, s), "") for s in range(spalten)] for z in range(zeilen)],
        spalten,
        [],
    )


def tabellen_einer_datei(pfad):
    """Liefert [(label, caption, matrix, anzahl_spalten), ...] je Tabelle."""
    wurzel = ET.parse(pfad).getroot()
    ergebnis = []
    for tw in wurzel.iter("table-wrap"):
        label = tw.find("label")
        caption = tw.find("caption")
        tabelle = tw.find(".//table")
        if tabelle is None:
            continue
        matrix, spalten, _ = tabelle_als_matrix(tabelle)
        ergebnis.append(
            (
                _txt(label) if label is not None else "(ohne Label)",
                _txt(caption) if caption is not None else "",
                matrix,
                spalten,
            )
        )
    return ergebnis


def formatiere(matrix, mit_index=True):
    zeilen = []
    for index, zeile in enumerate(matrix):
        marke = f"r{index:02d} " if mit_index else ""
        zeilen.append(marke + " | ".join(z for z in zeile))
    return "\n".join(zeilen)
