"""Haelt fest bzw. prueft, dass Extraktion, Prompts, Schemas, Scorer, Gold und Laeufe unveraendert sind."""
import hashlib
import json
import sys
from pathlib import Path

ZIEL = Path(__file__).with_name("zustand_vorher.json")
MUSTER = ["research_agent/meta/*.py", "research_agent/llm/*.py", "research_agent/*.py", "research_agent/harness_v3/**/*.py",
          "benchmark_v2/scripts/*.py", "benchmark_v2/schema*/**/*", "benchmark_v2/clean_gold/**/*", "benchmark_v2/challenge_set/**/*", "benchmark_v2/snapshots/**/*", "benchmark_v2/splits/**/*", "benchmark_v2/*.json*",
          "data/projekte/smartphone-sucht-und-schlafqualitaet/laeufe/20261219_231601/**/*",
          "data/projekte/smartphone-sucht-und-schlafqualitaet/audit_kopien/**/*",
          "analysis/smartphone_pruefliste_20261220/*", "analysis/smartphone_pruefung_mensch_20261220/*.*"]
jetzt = {p.as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for m in MUSTER for p in Path(".").glob(m) if p.is_file() and "__pycache__" not in p.parts}
if not ZIEL.exists():
    ZIEL.write_text(json.dumps(jetzt, indent=0, sort_keys=True), encoding="utf-8", newline="\n")
    print("festgehalten:", len(jetzt))
else:
    soll = json.loads(ZIEL.read_text(encoding="utf-8"))
    anders = sorted(k for k in soll.keys() | jetzt.keys() if soll.get(k) != jetzt.get(k))
    print(len(soll), "Dateien, verändert:", anders or "keine")
    sys.exit(bool(anders))
