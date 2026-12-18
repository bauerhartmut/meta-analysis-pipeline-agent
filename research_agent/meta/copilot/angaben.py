"""Die Angaben einer Studie als einheitliche Liste, mit Fundstellen im Volltext.

Die Oberflaeche kennt nur diese Form: eine Angabe hat Titel, Wert und Belege;
ein Beleg hat Zitat und Fundstelle. Eine weitere Angabe ist ein weiterer
Eintrag in `baue`, die Seite bleibt gleich. Aenderbar wird eine Angabe erst
mit eigener Pruefregel in `aktionen`.

`von`/`bis` zaehlen wie im Browser (UTF-16), bezogen auf den ganzen Volltext.
Ohne Fundstelle sind beide `None`: die Seite sagt das dann sichtbar.
Nur lesend.
"""
from __future__ import annotations

from typing import Dict, List

from ...research.fulltext import locate_quote
from .aktionen import steht_als_zahl


def _u16(text: str, pos: int) -> int:
    return len(text[:pos].encode("utf-16-le")) // 2


def stelle(text: str, zitat: str, ab=None) -> dict:
    """{"zitat", "von", "bis", "ungefaehr"}; `ab` ist die gespeicherte Position."""
    zitat = str(zitat or "")
    aus = {"zitat": zitat, "von": None, "bis": None, "ungefaehr": False}
    if not text or not zitat.strip():
        return aus
    if isinstance(ab, int) and ab >= 0 and text[ab:ab + len(zitat)] == zitat:
        start = ab                              # die Stelle der Zeile selbst
    else:
        start = text.find(zitat)                # auch kurze Zitate
    ende = start + len(zitat)
    if start < 0:
        span = locate_quote(text, zitat)        # Umbrueche, Trennungen
        if span is None:
            return aus
        start, ende, aus["ungefaehr"] = span.start, span.end, not span.exact
    aus["von"], aus["bis"] = _u16(text, start), _u16(text, ende)
    return aus


HERKUNFT = {"abstract": "n aus dem Abstract (Gesamtstichprobe): im Text pruefen",
            "hand": "n von Hand korrigiert"}


def fundstelle_n(text: str, n, ab=None) -> dict:
    """Wahrscheinliche Stelle mit n, wie auf der alten Seite. Kein Beleg."""
    from .. import review_ui

    b = review_ui._n_beleg(text, n, ab if isinstance(ab, int) else -1)
    if not b.get("anzahl"):
        return {}
    von, bis = b["span"]
    return {"zitat": b.get("kontext") or str(n), "von": _u16(text, von),
            "bis": _u16(text, bis), "ungefaehr": False,
            "titel": "Vermutete Stelle, nicht als Beleg gespeichert (%d im Text)"
                     % b["anzahl"]}


def volltext(zustand: dict, pmcid: str, db_pfad: str) -> str:
    from . import kontext

    d = kontext.lade_volltext(zustand, pmcid, db_pfad)
    return "" if "fehler" in d else d["vor"] + d["beleg"] + d["nach"]


def baue(daten: dict, text: str) -> dict:
    """{"angaben": [...], "alternativen": [...]} aus den Daten von `lade_kontext`."""
    zeilen = daten.get("zeilen") or []
    eine = len(zeilen) == 1
    angaben: List[dict] = []
    for z in zeilen:
        zusatz = "" if eine else " (Zeile %s)" % z.get("row_id")
        zitat = str(z.get("quote") or "")
        angaben.append({
            "schluessel": "r", "titel": "Korrelation r" + zusatz,
            "wert": z.get("effect"), "aenderbar": eine,
            "belege": [stelle(text, zitat, z.get("quote_start"))] if zitat else []})

        n, n_zitat = z.get("n"), str(z.get("n_zitat") or "")
        if not n_zitat and isinstance(n, int) and steht_als_zahl(n, zitat):
            n_zitat = zitat
        belege = ([stelle(text, n_zitat, z.get("quote_start") if n_zitat == zitat else None)]
                  if n_zitat else [])
        if not belege:
            vermutet = fundstelle_n(text, n, z.get("quote_start"))
            belege = [vermutet] if vermutet else []
        karte_n = {"schluessel": "n", "titel": "Stichprobe n" + zusatz, "wert": n,
                   "aenderbar": eine, "belege": belege}
        herkunft = HERKUNFT.get(str(z.get("n_quelle") or ""))
        if herkunft:
            karte_n["hinweis"] = herkunft
        if not belege:
            karte_n["hinweis"] = "n steht nicht als Zahl im Volltext: Beleg fehlt"
        angaben.append(karte_n)

        notiz = z.get("messung_notiz") or {}
        mass = " | ".join(str(z.get(k)) for k in ("outcome", "comparison") if z.get(k))
        if notiz:
            mass += "  [Notiz: %s x %s]" % (notiz.get("x"), notiz.get("y"))
        angaben.append({
            "schluessel": "messung", "titel": "Gemessen wurde" + zusatz,
            "wert": mass, "aenderbar": False, "belege": [],
            "hinweis": "Variablentext aus der Extraktion"})

    alternativen: List[dict] = []
    for g in (daten.get("regel_v") or {}).get("gleichstand") or []:
        zitat = str(g.get("quote") or "")
        alternativen.append({
            "r": g.get("effect"), "n": g.get("n"),
            "text": str(g.get("variablentext") or ""), "latent": bool(g.get("latent")),
            "waehlbar": eine, "belege": [stelle(text, zitat)] if zitat else []})
    return {"angaben": angaben, "alternativen": alternativen}


def fuer_karten(zustand: dict, karten: List[dict], db_pfad: str) -> List[dict]:
    """Kopien der offenen Karten mit `belege` (Fundstellen)."""
    texte: Dict[str, str] = {}
    aus = []
    for k in karten:
        pmcid = k["pmcid"]
        if pmcid not in texte:
            texte[pmcid] = volltext(zustand, pmcid, db_pfad)
        args = k.get("args") or {}
        zitate = [("Beleg", args.get("source_quote")), ("Beleg für n", args.get("n_quote"))]
        aus.append(dict(k, belege=[dict(stelle(texte[pmcid], z), titel=t)
                                   for t, z in zitate if z]))
    return aus


__all__ = ["stelle", "volltext", "baue", "fuer_karten"]
