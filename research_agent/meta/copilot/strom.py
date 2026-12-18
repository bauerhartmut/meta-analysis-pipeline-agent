"""Gestreamter Modellaufruf des Copilot-Chats.

`llm/engine.py` kann nicht streamen und ist geschuetzt; darum baut der Chat
seinen eigenen OpenAI-kompatiblen Aufruf. Adresse und Schluessel kommen aus der
schon konfigurierten Engine und werden nie ausgegeben. Kein Wiederholen: ein
Fehler wird angezeigt.
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from typing import Dict, Iterable, Iterator, List

ZEITGRENZE = 180


def teile(zeilen: Iterable[bytes], nutzung: dict) -> Iterator[str]:
    """Textstuecke aus den `data:`-Zeilen; der Tokenverbrauch landet in `nutzung`."""
    for roh in zeilen:
        zeile = roh.decode("utf-8", "replace").strip()
        if not zeile.startswith("data:"):
            continue
        daten = zeile[5:].strip()
        if daten == "[DONE]":
            return
        try:
            d = json.loads(daten)
        except ValueError:
            continue
        if d.get("usage"):
            nutzung.update(d["usage"])
        for wahl in d.get("choices") or []:
            stueck = (wahl.get("delta") or {}).get("content")
            if stueck:
                yield stueck


def stroeme(llm, msgs: List[Dict], modell: str, max_tokens: int = 4000) -> Iterator[str]:
    """Textstuecke der Antwort; wirft bei HTTP- oder Netzfehlern."""
    url, schluessel = llm._tudagpt_url, llm._tudagpt_key
    if not url or not schluessel:
        raise RuntimeError("Modellzugang ist nicht konfiguriert")
    rumpf = {"model": modell, "messages": msgs, "temperature": 0.2,
             "max_tokens": max_tokens, "stream": True,
             "stream_options": {"include_usage": True}, "reasoning_effort": "none"}
    if "mistral-large" in modell:          # erlaubt nur low/medium/high, nicht "none"
        del rumpf["reasoning_effort"]
    if "glm" in modell.lower():
        # GLM denkt im Textmodus trotz reasoning_effort lange auf Englisch nach (Probe
        # am 18.12.: ueber 60 s). Ein leerer, schon geschlossener Denkblock beendet das.
        rumpf.update(messages=msgs + [{"role": "assistant", "content": "<think></think>\n"}],
                     continue_final_message=True, add_generation_prompt=False)
    anfrage = urllib.request.Request(
        url + "/chat/completions", data=json.dumps(rumpf).encode("utf-8"),
        headers={"Content-Type": "application/json",
                 "Authorization": "Bearer " + schluessel})
    start, nutzung, ok = time.monotonic(), {}, False
    try:
        with urllib.request.urlopen(anfrage, timeout=ZEITGRENZE) as antwort:
            yield from teile(antwort, nutzung)
        ok = True
    except urllib.error.HTTPError as exc:
        raise RuntimeError("der Modellserver antwortet mit Status %s" % exc.code) from None
    finally:
        llm._record_call(int(nutzung.get("prompt_tokens") or 0),
                         int(nutzung.get("completion_tokens") or 0),
                         (time.monotonic() - start) * 1000, "copilot",
                         success=ok, model=modell)


__all__ = ["stroeme", "teile"]
