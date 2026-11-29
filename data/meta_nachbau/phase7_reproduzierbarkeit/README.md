# Phase 7: Reproduzierbarkeit S003 (R + Cluster-SE) und S001-Goldkorrektur

Alles in diesem Ordner entsteht aus den Skripten im Repo. Ein Befehl:

```bash
python scripts/phase7_reproduzieren.py
```

## Dateien

| Datei | Inhalt |
|---|---|
| `abschlussbericht.md` | Ergebnis, Entscheidungen, Grenzen |
| `vergleich_r_python.json` | R gegen Python gegen Paper, je Kontrast |
| `gold_patch_s001.json` | Korrekturvorschlag S001, ausdrücklich nicht angewendet |
| `paperstellen.json` | Seiten und Zeilen der Cluster-Aussage im Preprint |
| `quellen/arxiv_2403.14380.pdf` | Preprint (SHA-256 `fe0df35b…24c45d`) |
| `quellen/autoren_analysis.py` | Autorenskript (SHA-256 `aa1c5f5c…12d3ad`) |
| `r_cran_install.log`, `r_env_install.log`, `r_env_sandwich.log` | Installationsprotokolle |

Ergebnisdateien der Modelle: `../s003_debategpt/s003_clm_r.json` (R) und
`../s003_debategpt/s003_clm.json` (Python).

## R einrichten

Auf diesem Rechner war R nicht installiert. Das offizielle CRAN-R läuft lokal
ohne Administratorrechte:

```bash
# 1. Installer holen (Version aus dem Verzeichnis ablesen)
curl -sL -o R-win.exe https://cran.r-project.org/bin/windows/base/R-4.6.2-win.exe

# 2. still installieren, Zielordner im Projekt (gitignored)
MSYS2_ARG_CONV_EXCL='*' ./R-win.exe /VERYSILENT /SUPPRESSMSGBOXES /NORESTART \
  /CURRENTUSER '/DIR=D:\daswu\AIResearch\.R-cran'

# 3. Pakete als CRAN-Binaries
./.R-cran/bin/Rscript.exe -e \
  'install.packages(c("ordinal","sandwich","jsonlite"), type="binary", repos="https://cloud.r-project.org")'
```

Getestet mit R 4.6.2, `ordinal` 2026.7.26, `sandwich` 3.1.3.

### Warum kein conda-forge

`micromamba create -c conda-forge r-base r-ordinal` installiert sauber, aber
`library(ordinal)` bricht ab:

```
Mingw-w64 runtime failure:
32 bit pseudo relocation at ... out of range
```

Ursache ist `ucminf.dll` (gfortran-Build): die Relokationsziele liegen weiter
als 2 GiB entfernt. `scripts/phase7_r_dll_patch.py` kann `DYNAMIC_BASE`
abschalten, das hilft hier aber nicht (die Distanz bleibt zu groß). Die DLL
wurde danach aus dem Backup zurückgespielt. Das conda-Environment
(`.r-env/`) ist deshalb nur noch als Fehlversuch dokumentiert.

## Einzelne Schritte

```bash
./.R-cran/bin/Rscript.exe analysis/s003_clm.R \
  data/meta_nachbau/s003_debategpt \
  data/meta_nachbau/s003_debategpt/s003_clm_r.json

python scripts/s003_clm.py            # Nachbau + Cluster-Sandwich
python scripts/phase7_vergleich.py    # R / Python / Paper
python scripts/phase7_gold_patch_s001.py
python scripts/phase7_paper_zitate.py
```

Ohne R: `python scripts/phase7_reproduzieren.py --ohne-r`.

## Daten

`debategpt.csv` (Hugging Face `frasalvi/debategpt`) liegt nicht im Repo;
Abruf und SHA-256 stehen in `../s003_debategpt/README.md`. Ohne die Datei
brechen die Modellskripte mit einer Pfadangabe ab.
