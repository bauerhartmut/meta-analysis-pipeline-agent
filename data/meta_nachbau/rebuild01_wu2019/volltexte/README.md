# Primärtexte für META-REBUILD-01

Bitte die zehn Volltexte als PDF, JATS/XML oder UTF-8-Text hier ablegen.
Die Dateien werden nicht committed.

Erwartete Studien: die zehn Kürzel aus der Studienübersicht der
Meta-Analyse, noch nicht aufgelöst:

| Kürzel | Jahr |
|---|---|
| JPW | 2009 |
| JPW | 2014 |
| JR | 2014 |
| JR | 2015 |
| BN | 2015 |
| NI | 2016 |
| HI | 2016 |
| EA | 2016 |
| KS | 2016 |
| YT | 2017 |

Die Auflösung in DOI/PMID/NCT-ID steht in `../study_linkage.csv`. Solange
dort `status = offen` steht, ist unklar, welche Publikation gemeint ist.

Nicht ablegen: die Metaanalyse selbst, ihre Forest Plots, Supplemente oder
der Antwortschlüssel. Diese gehören nach `../quellen/`, damit die
Extraktion sie nicht sieht.

Namensschema: `<study_code>_<jahr>.pdf` bzw. `.xml`, z. B.
`jpw_2009.pdf`. Bei Mehrfachpublikationen derselben Studie zusätzlich
`_p2` anfügen.