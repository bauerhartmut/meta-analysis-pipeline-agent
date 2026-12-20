"""Skill-Benchmark: 22 Studien x 3 Anweisungen, je ein Aufruf. `python lauf.py trocken|lauf|auswerten`"""
import asyncio
import hashlib
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
HIER = Path(__file__).resolve().parent
sys.path[:0] = [str(HIER.parents[1]), str(HIER)]
from gold import GOLD
from research_agent.meta.extraktion_skills import dokument, lader, pruefung

VOLL = HIER.parents[1] / "data/projekte/smartphone-sucht-und-schlafqualitaet/audit_kopien/20261219_231601_v2/fulltext"
ROH = HIER / "roh"
ARME = ("heute", "neutral", "skill")
MODELL, TEMPERATUR, MAX_TOKENS = "gwdg/qwen3.5-397b-a17b", 0.0, 8192
TELEFON = r"(?i)phone|SAS|\bPSU\b|\bSA\b|\bSO\b|\bSUA\b|nomophob|NMPQ|MREQ|addict|depend"
SCHLAF = r"(?i)sleep|PSQI|\bSQ\b|\bISI\b|insomn|ASWS"


def doku(p):
    return dokument.lade((VOLL / f"{p}.xml").read_text(encoding="utf-8"))


def prompt(p, arm):
    d, g = doku(p), GOLD[p]
    if arm == "heute":          # der unveraenderte Prompt des Programms, mit seiner Grenze von 24000 Zeichen
        from research_agent.meta.orchestrator import _extractor_klasse
        return _extractor_klasse()(None, None)._messages(d.ansicht(), f"{g['a']} and {g['b']}", None)
    an = lader.Einstellung(aktiv=True)
    mit = lader.nachrichten([], "correlation", d, g["a"], g["b"], an)
    if arm == "skill":
        return mit
    skills = lader.waehle("correlation", d, an)       # gleiche Eingabe, gleiches Ausgabeformat, keine Regeln
    formate = "\n\n".join(s.text.split("## Output\n", 1)[1] for s in skills)
    return [{"role": "system", "content": "You extract one result from one research paper. Answer with ONE JSON object that has exactly these keys: "
             + ", ".join(f'"{s.schluessel}"' for s in skills) + ".\n\n" + formate}, mit[1]]


def lies_json(text):
    try:
        x = json.loads(text[text.index("{"):text.rindex("}") + 1])
        return x if isinstance(x, dict) else None
    except ValueError:
        return None


def werte_aus(p, arm, text):
    """Ergebnis richtig / falsch / offen / technisch. Ein falscher Wert wiegt schwerer als ein offener."""
    g, x = GOLD[p], lies_json(text)
    soll = pruefung.koeffizient(g["r"]) if g["r"] else None
    if x is None:
        return {"r": "technisch"}
    aus = {}
    if arm == "heute":
        zeilen = [z for z in x.get("effects") or [] if isinstance(z, dict) and re.search(r"(?i)corr|^r$|pearson|spearman", str(z.get("effect_type") or ""))]
        zeilen = [z for z in zeilen if re.search(TELEFON, t := " ".join(str(z.get(k) or "") for k in ("outcome", "comparison", "quote"))) and re.search(SCHLAF, t)]
        paare = [(w, z) for z in zeilen if (w := pruefung.koeffizient(z.get("effect") if z.get("effect") not in (None, "") else z.get("raw_value"))) is not None]
        treffer = [z for w, z in paare if w == soll]
        aus["genannt"] = sorted({str(w) for w, _ in paare})
        ist = soll if treffer else paare[0][0] if paare else None      # wohlwollend: ein Treffer unter mehreren Zeilen genuegt
        n = (treffer or [None])[0]
        n = pruefung.koeffizient(n.get("n")) if n else None
    else:
        k = x.get("correlation") if isinstance(x.get("correlation"), dict) else {}
        ist = pruefung.koeffizient(k.get("coefficient")) if k.get("status") == "found" else None
        aus["genannt"] = [str(ist)] if ist is not None else []
        aus["status"] = k.get("status")
        sg = x.get("sample_size") if isinstance(x.get("sample_size"), dict) else {}
        n = next((v for f in ("for_result", "analysed") if (v := (sg.get(f) or {}).get("value") if isinstance(sg.get(f), dict) else None)), None)
        if soll is not None:
            if g["art"]:
                a = k.get("type")
                aus["art"] = "richtig" if a == g["art"] else "offen" if a in (None, "not_reported") else "falsch"
            r = next((z.get("printed_direction") for z in x.get("scales") or [] if isinstance(z, dict) and z.get("variable") == "variable_b"), None)
            aus["schlafrichtung"] = "richtig" if r == g["schlaf"] else "falsch" if r == pruefung.UMKEHR[g["schlaf"]] else "offen"
        e = pruefung.pruefe(doku(p), text, g["a"], g["b"])
        aus["codepruefung"] = {"gesamt": e["ergebnis"], **e["teile"]}
    if soll is None:
        aus["r"] = "richtig" if ist is None else "falsch"
    else:
        aus["r"] = "richtig" if ist == soll or ist is None and g["offen_ok"] and aus.get("status") == "unclear" else "offen" if ist is None else "falsch"
        aus["n"] = "offen" if n in (None, "") else "richtig" if any(str(n).split(".")[0] == str(s) for s in g["n"]) else "falsch"
    return aus


def mcnemar(a, b):
    """Exakter zweiseitiger Test auf die Paare, in denen sich zwei Anweisungen unterscheiden."""
    n, k = a + b, min(a, b)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1.0


async def laufen():
    from research_agent.llm.engine import LLMEngine
    from research_agent.meta import projects
    projects.wende_provider_an(projects.aktiver_provider(), modell=MODELL)
    llm, ROH_ = LLMEngine(), ROH
    ROH_.mkdir(exist_ok=True)
    for p in GOLD:
        for arm in ARME:
            ziel = ROH_ / f"{p}_{arm}.txt"
            if ziel.exists():
                continue
            antwort = await llm.chat(prompt(p, arm), model=MODELL, temperature=TEMPERATUR, max_tokens=MAX_TOKENS, format_json=True)
            if antwort.startswith("[ERROR") or not antwort.strip():
                print(p, arm, "FEHLER", antwort[:80], flush=True)      # wird bei erneutem Start einmal nachgeholt
                continue
            ziel.write_bytes(antwort.encode("utf-8"))
            print(p, arm, len(antwort), "Zeichen", flush=True)
    st = LLMEngine.get_stats()
    print({k: st.get(k) for k in ("total_calls", "total_prompt_tokens", "total_completion_tokens", "errors")})
    await llm.close()


def auswerten():
    e = {p: {arm: werte_aus(p, arm, f.read_bytes().decode("utf-8")) if (f := ROH / f"{p}_{arm}.txt").exists() else {"r": "technisch"} for arm in ARME} for p in GOLD}
    z = {arm: {feld: dict(Counter(x[feld] for p in GOLD if feld in (x := e[p][arm]))) for feld in ("r", "n", "art", "schlafrichtung")} for arm in ARME}
    paare = {}
    for alt in ("heute", "neutral"):
        besser = sum(e[p]["skill"]["r"] == "richtig" != e[p][alt]["r"] for p in GOLD)
        schlechter = sum(e[p][alt]["r"] == "richtig" != e[p]["skill"]["r"] for p in GOLD)
        paare[f"skill gegen {alt}"] = {"besser": besser, "schlechter": schlechter, "p": round(mcnemar(besser, schlechter), 3)}
    pruefer = {arm: {f"r {u} / Korrelationsteil {k}": sum(1 for p in GOLD if e[p][arm]["r"] == u and e[p][arm].get("codepruefung", {}).get("correlation") == k)
                     for u in ("richtig", "falsch") for k in (pruefung.JA, pruefung.NEIN, pruefung.OFFEN)} for arm in ("neutral", "skill")}
    aus = {"zaehlung": z, "paare": paare, "codepruefung": pruefer, "faelle": e}
    (HIER / "ergebnis.json").write_text(json.dumps(aus, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(json.dumps({k: aus[k] for k in ("zaehlung", "paare", "codepruefung")}, ensure_ascii=False, indent=1))
    for p in GOLD:
        print(p, GOLD[p]["r"], *(f"{arm}: {e[p][arm]['r']} {e[p][arm].get('genannt')} n={e[p][arm].get('n')}" for arm in ARME), sep=" | ")


if __name__ == "__main__":
    if sys.argv[1] == "lauf":
        asyncio.run(laufen())
    elif sys.argv[1] == "auswerten":
        auswerten()
    else:
        h = {f"{p}/{arm}": (sum(len(x["content"]) for x in prompt(p, arm)), hashlib.sha256(json.dumps(list(prompt(p, arm)), ensure_ascii=False).encode()).hexdigest()) for p in GOLD for arm in ARME}
        (HIER / "prompts.json").write_text(json.dumps(h, indent=0), encoding="utf-8", newline="\n")
        print(len(h), "Prompts;", {arm: round(sum(v[0] for k, v in h.items() if k.endswith(arm)) / len(GOLD)) for arm in ARME}, "Zeichen im Mittel")
        for p, g in GOLD.items():                                       # steht jeder Vergleichswert wirklich im Dokument?
            t = re.sub("[−–]", "-", doku(p).ansicht()).replace("- 0", "-0")
            assert g["r"] is None or pruefung.koeffizient(g["r"]) in {pruefung.koeffizient(x) for x in re.findall(r"-? ?\d*\.\d+", t)}, p
            assert all(str(n) in t.replace(",", "") for n in g["n"]), p
            assert not g["art"] or (re.search(g["art"], t) if g["art"] != "not_reported" else not re.search("(?i)pearson|spearman|kendall", t)), p
        print("Vergleichswerte im Dokument gefunden")
