# Volltexte für das Demo-Studio

Dateien in diesem Ordner erscheinen im Studio unter „Volltexte im Ordner“.

- Erkannt werden `.xml`, `.md` und `.txt`.
- Heißt die Datei wie eine Studie des Yun-662-Sets (`PMC1216327.xml`,
  `yun2024:3.xml`), wird sie mit den echten Antworten des Laufs gezeigt:
  Prompt, Dauer, Tokens und jede Zelle mit ihrem Zitat.
- Sonst legt man die Studien-Metadaten als gleichnamige `.json` daneben:

  ```json
  {
    "intervention": "White Grape Juice (WGJ)",
    "comparator": "colored and flavored water (WA)",
    "outcome": "mean body weight gain",
    "outcome_type": "continuous"
  }
  ```

  Dann baut das Studio den echten Prompt und zeigt den gerouteten Volltext;
  Zellen erscheinen erst, wenn für diesen Record eine Antwort vorliegt. Es
  wird bewusst **kein** Modell aufgerufen.

`PMC1216327.xml` liegt als Beispiel bei (Studie `yun2024:3`).
