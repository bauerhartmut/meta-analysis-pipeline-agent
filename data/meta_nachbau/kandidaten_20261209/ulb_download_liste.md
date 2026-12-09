# Manuelle Download-Liste (ULB TU Darmstadt)

Diese Datei ist zum Abarbeiten gedacht: herunterladen, mit dem
angegebenen Namen in `data/fulltext_inbox/` ablegen. Der Ordner ist
gitignored, die PDFs kommen also nicht ins Repo.

Klasse heisst: `oa` = offene Fassung laut OpenAlex (kein TU-Login
noetig); `ulb-online` = Datensatz mit Online-Merkmal, Zugang ueber
das TU-Netz bzw. Shibboleth; `nur-print` = Datensatz ohne
Online-Merkmal (Fernleihe); `doi-unsicher` = Crossref-Titel passt nicht
zum gesuchten Titel, DOI also nicht verwenden; `unklar`/`kein-treffer`
= TUfind hat nichts Passendes.

ACM blockt automatisierte Abrufe (`dl.acm.org` antwortet mit HTTP 403
und einer Cloudflare-Seite). Ein PDF von dort geht nur von Hand im
TU-Netz.

| Kennung | Klasse | Titel | DOI | Verlag | OA-PDF | TUfind | Zieldatei |
|---|---|---|---|---|---|---|---|
| S006 | oa | Working With AI to Persuade: Examining a Large Language Mode | [10.1145/3579592](https://doi.org/10.1145/3579592) | Association for Computin | [PDF](https://dl.acm.org/doi/pdf/10.1145/3579592) | [TUfind](https://tufind.hds.hebis.de/Search/Results?lookfor=Working+With+AI+to+Persuade%3A+Examining+a+Large+Language+Model%27s+Ability+to+Generate+Pro-Vaccination+Messages&type=AllFields) | `data/fulltext_inbox/S006_10_1145_3579592.pdf` |
| P004 | oa | Significant productivity gains through programming with larg | [10.1145/3661145](https://doi.org/10.1145/3661145) | Association for Computin | [PDF](https://dl.acm.org/doi/pdf/10.1145/3661145) | [TUfind](https://tufind.hds.hebis.de/Search/Results?lookfor=Significant+productivity+gains+through+programming+with+large+language+models&type=AllFields) | `data/fulltext_inbox/P004_10_1145_3661145.pdf` |
| P012 | oa | The effects of GitHub copilot on computing students' program | [10.1145/3702652.3744219](https://doi.org/10.1145/3702652.3744219) | ACM | - | [TUfind](https://tufind.hds.hebis.de/Search/Results?lookfor=The+effects+of+GitHub+copilot+on+computing+students%27+programming+effectiveness%2C+efficiency%2C+and+processes+in+brownfield+coding+tasks&type=AllFields) | `data/fulltext_inbox/P012_10_1145_3702652_3744219.pdf` |
| P014 | oa | Influence of large language models on programming assignment | [10.1145/3702163.3702168](https://doi.org/10.1145/3702163.3702168) | ACM | [PDF](https://dl.acm.org/doi/pdf/10.1145/3702163.3702168?download=true) | [TUfind](https://tufind.hds.hebis.de/Search/Results?lookfor=Influence+of+large+language+models+on+programming+assignments+-+A+user+study&type=AllFields) | `data/fulltext_inbox/P014_10_1145_3702163_3702168.pdf` |
| P?-Cui | oa | The effects of generative AI on high skilled work: Evidence  | [10.2139/ssrn.4945566](https://doi.org/10.2139/ssrn.4945566) | Elsevier BV | - | [TUfind](https://tufind.hds.hebis.de/Search/Results?lookfor=The+effects+of+generative+AI+on+high+skilled+work%3A+Evidence+from+three+field+experiments+with+software+developers&type=AllFields) | `data/fulltext_inbox/PCui_10_2139_ssrn_4945566.pdf` |
| L001 | doi-unsicher | Computer science education in ChatGPT era: an experimental s | [10.1109/cste62025.2024.00036](https://doi.org/10.1109/cste62025.2024.00036) | IEEE | - | [TUfind](https://tufind.hds.hebis.de/Search/Results?lookfor=Computer+science+education+in+ChatGPT+era%3A+an+experimental+study&type=AllFields) | `data/fulltext_inbox/L001_10_1109_cste62025_2024_00036.pdf` |
| L002 | doi-unsicher | The impact of a large language model-based programming learn | [10.1007/s10639-024-13107-x](https://doi.org/10.1007/s10639-024-13107-x) | Springer Science and Bus | - | [TUfind](https://tufind.hds.hebis.de/Search/Results?lookfor=The+impact+of+a+large+language+model-based+programming+learning&type=AllFields) | `data/fulltext_inbox/L002_10_1007_s10639_024_13107_x.pdf` |
| L003 | doi-unsicher | Would ChatGPT-facilitated programming mode improve programmi | [10.1186/s41239-024-00446-5](https://doi.org/10.1186/s41239-024-00446-5) | Springer Science and Bus | [PDF](https://educationaltechnologyjournal.springeropen.com/counter/pdf/10.1186/s41239-024-00446-5) | [TUfind](https://tufind.hds.hebis.de/Search/Results?lookfor=Would+ChatGPT-facilitated+programming+mode+improve+programming+learning&type=AllFields) | `data/fulltext_inbox/L003_10_1186_s41239_024_00446_5.pdf` |
| L004 | doi-unsicher | Using ChatGPT in teaching computer programming | [10.2139/ssrn.5169678](https://doi.org/10.2139/ssrn.5169678) | Elsevier BV | - | [TUfind](https://tufind.hds.hebis.de/Search/Results?lookfor=Using+ChatGPT+in+teaching+computer+programming&type=AllFields) | `data/fulltext_inbox/L004_10_2139_ssrn_5169678.pdf` |

## Was die Pruefung nicht zeigt

TUfind ist eine Discovery-Oberflaeche. Ein Treffer belegt, dass ein
Datensatz existiert; die Merkmale auf der Seite sind ein **Hinweis**
auf Online-Zugriff, kein Lizenznachweis. Der Nachweis entsteht erst
beim Download im TU-Netz.
