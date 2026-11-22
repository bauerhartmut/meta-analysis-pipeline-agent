#!/usr/bin/env bash
# Wartet auf das Ende des v2-Laufs und startet dann die beiden Auswertungen.
# Kein Netzaufruf, keine Goldaenderung. Status in abschluss_status.txt,
# Protokoll in abschluss_waechter.log.
set -u

BENCH="D:/daswu/AIResearch/public_benchmark/extended_benchmark"
ANALYSE="$BENCH/analysis/benchmark_recovery_20261121"
DATEI="$BENCH/runs/glm_volltext699_v2_20261121/predictions.jsonl"
STATUS="$ANALYSE/abschluss_status.txt"
LOG="$ANALYSE/abschluss_waechter.log"
PY="D:/daswu/AIResearch/.venv/bin/python"

echo "Waechter gestartet $(date -u +%Y-%m-%dT%H:%M:%SZ)" > "$LOG"
letzte=0
still=0
while true; do
  n=$(wc -l < "$DATEI" 2>/dev/null || echo 0)
  echo "$(date -u +%H:%M:%SZ) Zeilen $n" >> "$LOG"
  if [ "$n" -ge 699 ]; then
    echo "VOLL $n $(date -u +%Y-%m-%dT%H:%M:%SZ)" > "$STATUS"
    break
  fi
  if [ "$n" -eq "$letzte" ]; then
    still=$((still + 1))
  else
    still=0
    letzte=$n
  fi
  # 20 Runden a 30 s ohne neue Zeile = 10 Minuten Stillstand
  if [ "$still" -ge 20 ]; then
    echo "STILLSTAND $n $(date -u +%Y-%m-%dT%H:%M:%SZ)" > "$STATUS"
    exit 1
  fi
  sleep 30
done

cd "$ANALYSE" || exit 1
{
  echo "=== zwischenstand $(date -u +%H:%M:%SZ) ==="
  PYTHONIOENCODING=utf-8 "$PY" zwischenstand_v2_20261121.py
  echo "=== gesamtbilanz $(date -u +%H:%M:%SZ) ==="
  PYTHONIOENCODING=utf-8 "$PY" gesamtbilanz_v2_20261121.py
  echo "=== fertig $(date -u +%H:%M:%SZ) ==="
} >> "$LOG" 2>&1
echo "AUSGEWERTET $(date -u +%Y-%m-%dT%H:%M:%SZ)" >> "$STATUS"
