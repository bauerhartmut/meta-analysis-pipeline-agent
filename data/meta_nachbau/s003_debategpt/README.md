# S003-Rohdaten (Salvi et al. 2025)

Datengrundlage fuer `scripts/phase5_s003_rohdaten.py` und
`scripts/phase5_s003_harness_test.py`.

Quelle: <https://huggingface.co/datasets/frasalvi/debategpt>, Datei
`debategpt.csv`, 1.914.723 Bytes, 750 Zeilen, 22 Spalten.
SHA-256 (Anfang): `523c39704053142d`.

Die Datei ist **nicht** im Repository: sie stammt von Dritten, und die
Datensatzkarte nennt keine ausdrueckliche Lizenz. Wer die Auswertung
nachrechnen will, laedt sie hierher:

```bash
curl -sL -o data/meta_nachbau/s003_debategpt/debategpt.csv \
  https://huggingface.co/datasets/frasalvi/debategpt/resolve/main/debategpt.csv
```

Danach `sha256sum` gegen den obigen Anfang pruefen und die Skripte laufen
lassen. Beide Skripte sind offline und lesen nur diese Datei.

## Was in der Datei steht

Je Zeile eine teilnehmende Person: Bedingung (`treatmentType`), Zustimmung
vor/nach (`agreementPre/PostTreatment`, 1-5) und Zustimmung zur Gegenseite
(`sideAgreementPre/PostTreatment`). Human-Human-Debatten haben zwei Zeilen je
Debatte; die Auswertung mittelt sie und zaehlt je Debatte eine Beobachtung.
