# Herkunft der Referenzabbildung (Abb. 3, HbA1c-Forest-Plot)

Wu et al. 2019, J Diabetes Investig 10:446-455, DOI 10.1111/jdi.12876,
PMC6400156. Die Abbildung steht unter CC BY-NC 4.0.

- Datei (lokal, gitignoriert): `quellen/wu2019_abb3_hba1c.jpg`
- Größe: 64792 Bytes, 709 x 307 Pixel
- SHA-256: `47c3f1defbebc97cd597013ddb37b5c3c6feec3e7244b751ac7aa7734ca0f08c`
- Bezug: `https://cdn.ncbi.nlm.nih.gov/pmc/blobs/ade9/6400156/a993b99153df/JDI-10-446-g003.jpg`
- Abruf am 2026-11-28, ein HTTP-GET, kein Skript, keine Anmeldung.

Wiederherstellung:

```bash
curl -fsSL -o quellen/wu2019_abb3_hba1c.jpg \
  "https://cdn.ncbi.nlm.nih.gov/pmc/blobs/ade9/6400156/a993b99153df/JDI-10-446-g003.jpg"
sha256sum quellen/wu2019_abb3_hba1c.jpg
```

Die Vergrößerungen in `abb3_zoom/` sind Ausschnitte dieser Datei (4-fach,
PowerShell/System.Drawing) und dienen als Beleg der Ablesung.
Die Abbildungen 1, 2 und 4-8 liegen unter denselben Blob-Pfaden bereit
(g001, g002, g004 bis g008) und sind noch nicht abgerufen.
