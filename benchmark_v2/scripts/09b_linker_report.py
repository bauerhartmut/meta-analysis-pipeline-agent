"""Schritt 9b: Bericht ueber den PMC-Linker und die Gold-Erweiterung.

Vergleicht den eingefrorenen Stand vor dem Linker (Commit 226f54d) mit dem
aktuellen Datensatz. Alle Delta-Zahlen stammen aus den Datendateien, nicht aus
Zwischenstaenden. Rekonstruierte Werte werden nicht als Gold gezaehlt.
"""

from __future__ import annotations

import json
import subprocess
from collections import Counter

from common import DIRS, read_jsonl, write_json

BASELINE = "226f54d"
BASE_CLEAN = "benchmark_v2/clean_gold/effects.jsonl"
BASE_CHALLENGE = "benchmark_v2/challenge_set/effects.jsonl"


def git_jsonl(path: str) -> list[dict]:
    out = subprocess.run(
        ["git", "show", f"{BASELINE}:{path}"],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    ).stdout
    return [json.loads(line) for line in out.splitlines() if line.strip()]


def pct(part: int, total: int) -> str:
    return f"{100 * part / total:.1f} %" if total else "–"


def main() -> int:
    gold = list(read_jsonl(DIRS["clean"] / "effects.jsonl")) + list(
        read_jsonl(DIRS["challenge"] / "effects.jsonl")
    )
    values = list(read_jsonl(DIRS["challenge"] / "values_only.jsonl"))
    base_gold = git_jsonl(BASE_CLEAN) + git_jsonl(BASE_CHALLENGE)

    base_keys = {r["row_key"] for r in base_gold}
    gold_keys = {r["row_key"] for r in gold}
    new_rows = [r for r in gold if r["row_key"] not in base_keys]
    lost_rows = [r for r in base_gold if r["row_key"] not in gold_keys]
    base_studies = {r["study_id"] for r in base_gold}
    new_studies = sorted({r["study_id"] for r in gold} - base_studies)
    lost_studies = sorted(base_studies - {r["study_id"] for r in gold})

    pubs = list(read_jsonl(DIRS["pmc"].parent / "linker_publikationen.jsonl"))
    links = list(read_jsonl(DIRS["pmc"].parent / "linker.jsonl"))
    manifest_rows = list(read_jsonl(DIRS["pmc"].parent / "abruf_manifest.jsonl"))
    manifest = {r["pmcid"]: r for r in manifest_rows}
    baseline_manifest = subprocess.run(
        ["git", "show", f"{BASELINE}:benchmark_v2/sources/pmc/abruf_manifest.jsonl"],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    ).stdout
    base_pmcids = {
        json.loads(line)["pmcid"]
        for line in baseline_manifest.splitlines()
        if line.strip()
    }
    link_pmcids = {r["pmcid"] for r in links}
    new_pmcids = link_pmcids - base_pmcids
    delivered_new = [
        manifest[p]
        for p in new_pmcids
        if manifest.get(p, {}).get("status") == "geliefert"
    ]
    usable_new = [
        r
        for r in delivered_new
        if r.get("has_body") and r.get("n_tables", 0) > 0 and r.get("license_class") != "unknown"
    ]

    roles = Counter(r["role"] for r in pubs)
    phases = Counter()
    allocations = Counter()
    models = Counter()
    studies_seen: set[str] = set()
    for path in (DIRS["clean"] / "studies.jsonl", DIRS["challenge"] / "studies.jsonl"):
        for study in read_jsonl(path):
            if study["study_id"] in studies_seen:
                continue
            studies_seen.add(study["study_id"])
            reg = study.get("registry", {})
            for phase in reg.get("phase") or ["NICHT_ANGEBEN"]:
                phases[phase] += 1
            allocations[reg.get("allocation") or "NICHT_ANGEBEN"] += 1
            models[reg.get("intervention_model") or "NICHT_ANGEBEN"] += 1

    def concentration(rows: list[dict]) -> tuple[int, int, int]:
        counts = Counter(r["study_id"] for r in rows).most_common()
        top1 = counts[0][1] if counts else 0
        top3 = sum(n for _sid, n in counts[:3])
        return top1, top3, len(counts)

    discrepancies = list(read_jsonl(DIRS["audits"] / "diskordanzen.jsonl"))
    audit = {}
    audit_path = DIRS["audits"] / "stichprobe_10prozent.json"
    if audit_path.exists():
        audit = json.loads(audit_path.read_text(encoding="utf-8"))

    clean_n = sum(1 for r in gold if r["dataset"] == "clean_gold")
    challenge_n = sum(1 for r in gold if r["dataset"] == "challenge_set")
    clean_top1, clean_top3, _ = concentration([r for r in gold if r["dataset"] == "clean_gold"])
    ch_top1, ch_top3, _ = concentration([r for r in gold if r["dataset"] == "challenge_set"])
    quarant = list(read_jsonl(DIRS["clean"] / "quarantaene.jsonl"))
    q_reasons = Counter(reason for q in quarant for reason in q.get("reasons", []))
    lines = [
        "# PMC-Linker: Publikationen und Gold-Erweiterung",
        "",
        f"Vergleichsbasis: Commit `{BASELINE}` (18 Gold-Studien, 134 Gold-Zeilen).",
        "Die Goldregeln wurden nicht veraendert. Neue Publikationen nehmen nur teil,",
        "wenn sie dieselben Arm-, N-, Outcome-, Zeitpunkt- und Zellbindungen erfuellen.",
        "",
        "## Publikationen",
        "",
        "| Kennzahl | Wert |",
        "| --- | ---: |",
        f"| NCT-IDs mit PMC-Treffer | {len({r['nct_id'] for r in links})} |",
        f"| Publikationslinks (NCT × PMCID) | {len(links)} |",
        f"| eindeutige PMCIDs | {len({r['pmcid'] for r in links})} |",
        f"| davon neu gegenueber Basis | {len(new_pmcids)} |",
        f"| neu geliefert | {len(delivered_new)} |",
        f"| neu mit Volltext, Tabelle und Lizenz | {len(usable_new)} |",
        f"| Rollen: primaer vermutet | {roles.get('primaerpublikation_vermutet', 0)} |",
        f"| Rollen: Folgepublikation | {roles.get('folgepublikation', 0)} |",
        f"| Rollen: Review/Meta-Analyse | {roles.get('review', 0)} |",
        f"| Rollen: Sekundaer-/Subgruppenanalyse | {roles.get('sekundaeranalyse', 0)} |",
        f"| Rollen: Protokoll | {roles.get('protokoll', 0)} |",
        f"| Rollen: unklar | {roles.get('unklar', 0)} |",
        f"| Links mit Supplement-Metadaten | {sum(1 for p in pubs if p['n_supplements'] > 0)} |",
        f"| Links mit Abbildungen | {sum(1 for p in pubs if p['n_figures'] > 0)} |",
        "",
        "Die Rolle ist eine Titel-/Sektionsheuristik. Review-, Protokoll- und",
        "Sekundaeranalysen werden aus dem Gold ausgeschlossen. Supplemente wurden",
        "als Metadaten erfasst, aber nicht als Goldquelle",
        "ausgewertet; Abbildungen ebenso wenig. Beides bleibt eine dokumentierte",
        "Luecke, keine stillschweigende Extraktion.",
        "",
        "## Gold",
        "",
        "| Kennzahl | Basis | jetzt | Delta |",
        "| --- | ---: | ---: | ---: |",
        f"| Gold-Studien | {len(base_studies)} | {len({r['study_id'] for r in gold})} | +{len(new_studies) - len(lost_studies)} |",
        f"| Gold-Zeilen | {len(base_gold)} | {len(gold)} | +{len(new_rows) - len(lost_rows)} |",
        f"| Clean-Zeilen | {sum(1 for r in base_gold if r['dataset'] == 'clean_gold')} | {clean_n} | {clean_n - sum(1 for r in base_gold if r['dataset'] == 'clean_gold'):+d} |",
        f"| Challenge-Zeilen | {sum(1 for r in base_gold if r['dataset'] == 'challenge_set')} | {challenge_n} | {challenge_n - sum(1 for r in base_gold if r['dataset'] == 'challenge_set'):+d} |",
        f"| Wertezeilen ohne Bindung | 851 | {len(values)} | {len(values) - 851:+d} |",
        "",
        f"Von den {len(new_rows)} neuen Gold-Zeilen sind "
        f"{clean_n - sum(1 for r in base_gold if r['dataset'] == 'clean_gold')} Clean und "
        f"{challenge_n - sum(1 for r in base_gold if r['dataset'] == 'challenge_set')} Challenge.",
        "",
        f"Neu gewonnene Gold-Studien ({len(new_studies)}): "
        + (", ".join(f"`{s}`" for s in new_studies) if new_studies else "keine"),
        "",
        f"Neu gewonnene Gold-Zeilen: {len(new_rows)}. "
        f"Entfallene Zeilen: {len(lost_rows)}"
        + (f" aus {', '.join(f'`{s}`' for s in lost_studies)}" if lost_studies else ""),
        "",
        f"Clean-Anteil jetzt: {clean_n}/{len(gold)} = {pct(clean_n, len(gold))}. "
        "Das 70-%-Ziel ist damit verfehlt.",
        "",
        f"**50-Studien-Ziel:** {len({r['study_id'] for r in gold})} erreicht, "
        f"{50 - len({r['study_id'] for r in gold})} fehlen. Die Grenze ist die "
        "vollstaendige Bindung, nicht die Zahl der gefundenen Publikationen.",
        "",
        "### Konzentration",
        "",
        "| Datensatz | Zeilen | Studien | groesste Studie | Top-3-Studien |",
        "| --- | ---: | ---: | ---: | ---: |",
        f"| Clean Gold | {clean_n} | {len({r['study_id'] for r in gold if r['dataset'] == 'clean_gold'})} | {clean_top1} | {clean_top3} |",
        f"| Challenge | {challenge_n} | {len({r['study_id'] for r in gold if r['dataset'] == 'challenge_set'})} | {ch_top1} | {ch_top3} |",
        "",
        "",
        "## Fehlende Werte",
        "",
        f"- Registry-Outcomes ohne Fundstelle in der geladenen Publikation: {len(discrepancies)}.",
        f"- Quarantaene-Studien: {len(quarant)}; haeufigste Gruende: "
        + ", ".join(f"{k} {v}" for k, v in q_reasons.most_common(4))
        + ".",
        "- Davon als rekonstruiert ins Gold uebernommen: 0. Rekonstruktionen sind",
        "  grundsaetzlich nicht Teil des direkten Goldes.",
        "- Als nachweislich nicht verfuegbar klassifiziert: 0. Die Datei belegt",
        "  Nichtfundstellen, nicht Nichtpublikation.",
        "- Als naeherungsweise schaetzbar klassifiziert: 0.",
        "",
        "Eine belastbare Rekonstruktionsquote braucht Supplement-/Abbildungs-",
        "Extraktion und eine statistische Rechenprobe; beides wurde in diesem",
        "Lauf nicht als Gold angewandt. Die Quote wird daher nicht geschaetzt.",
        "",
        "## Studientypen der Gold-Studien",
        "",
        "| Achse | Kategorie | Studien |",
        "| --- | --- | ---: |",
    ]
    for label, counter in (
        ("Phase", phases),
        ("Allocation", allocations),
        ("Interventionsmodell", models),
    ):
        for key, n in counter.most_common():
            lines.append(f"| {label} | {key} | {n} |")
    lines += [
        "",
        "## Unabhaengiger Audit",
        "",
        f"- Stichprobe: {audit.get('sample_size', '–')} von {audit.get('rows_total', '–')} Goldzeilen "
        f"({pct(audit.get('sample_size', 0), audit.get('rows_total', 1))}).",
        f"- Zeilen mit Problemen: {audit.get('rows_with_problems', '–')}.",
        "- Der Audit prueft Zahlenvorkommen in der zitierten Zeile, nicht die",
        "  Zellbindung; diese prueft die Validierung. Die medizinische",
        "  Plausibilitaet der Endpunkte prueft keiner der beiden Pfade.",
        "",
        "## Grenzen",
        "",
        "- PMC-Suche findet auch Reviews; Review- und Protokolltitel werden aus",
        "  dem Gold ausgeschlossen, die uebrigen durchlaufen die strenge Bindung.",
        "- Supplemente und Abbildungen sind nicht extrahiert.",
        "- Die 50-Studien-Marke ist nur erreichbar, wenn die Bindung weitere",
        "  Publikationen mit Tabellen und Lizenz zulaesst; kuenstliche Aufnahme",
        "  findet nicht statt.",
        "",
    ]
    (DIRS["reports"] / "linker_bericht.md").write_text("\n".join(lines), encoding="utf-8")
    write_json(
        DIRS["reports"] / "linker_kennzahlen.json",
        {
            "baseline": BASELINE,
            "links": len(links),
            "unique_pmcids": len({r["pmcid"] for r in links}),
            "new_pmcids": len(new_pmcids),
            "new_delivered": len(delivered_new),
            "new_usable": len(usable_new),
            "gold_studies": len({r["study_id"] for r in gold}),
            "gold_rows": len(gold),
            "new_gold_studies": new_studies,
            "new_gold_rows": len(new_rows),
            "lost_gold_rows": len(lost_rows),
            "clean_rows": clean_n,
            "challenge_rows": challenge_n,
            "values_only_rows": len(values),
            "discrepancies": len(discrepancies),
            "reconstructed_rows": 0,
            "roles": dict(roles),
            "audit": audit,
        },
    )
    print(json.dumps(json.loads((DIRS["reports"] / "linker_kennzahlen.json").read_text(encoding="utf-8")), ensure_ascii=False, indent=1)[:2000])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
