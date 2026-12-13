#!/usr/bin/env python3
"""build_homepage_claim_audit.py — sentence-group claim audit of the EN/DE homepage specs (Release-01).

Classifies every lead/paragraph of INST-HOME-EN and INST-HOME-DE and records how it is verified.
Unclassified text fails the audit. Writes main/data/release/HOMEPAGE_CLAIM_AUDIT.json; --check exits 1 if stale.
"""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts", "reference_production"))
import render_institutional_preview as ri  # noqa: E402

OUT = os.path.join(ROOT, "main", "data", "release", "HOMEPAGE_CLAIM_AUDIT.json")
# Explicit editorial classification by institutional function and section, not a
# keyword-only PASS. This audit is not a scientific peer review or Gate 12-I.
SECTION_AUDIT = {
    "INST-HOME-EN": {
        "A name with a scientific past": [
            "documentary_lexical",
            "Directly verified on 2026-12-13: Langenscheidt chemistry entry, Unseld printed page 45, and Ramsay printed page 186. Source attribution only; no chemical equivalence or normative status inferred."
        ],
        "Concepts the name could support": [
            "conceptual_use",
            "Illustrative future application areas; not operating services or performance claims."
        ],
        "An existing digital asset, not just a name": [
            "asset_scope",
            "Existing public EN/DE pages and repository terminology/design/source framework confirmed; no claims of complete peer review."
        ],
        "Available for acquisition": [
            "publisher_scope",
            "Owner direction on 2026-12-13 authorizes commercial acquisition positioning, no advertised price; official Escrow.com process consulted. No transaction initiated. Publisher is Sohadot (sohadot.com)."
        ]
    },
    "INST-HOME-DE": {
        "Ein Name mit wissenschaftlicher Geschichte": [
            "documentary_lexical",
            "Directly verified on 2026-12-13: Langenscheidt chemistry entry, Unseld printed page 45, and Ramsay printed page 186. Source attribution only; no chemical equivalence or normative status inferred."
        ],
        "Mögliche Anwendungsfelder": [
            "conceptual_use",
            "Illustrative future application areas; not operating services or performance claims."
        ],
        "Mehr als eine Webadresse": [
            "asset_scope",
            "Existing public EN/DE pages and repository terminology/design/source framework confirmed; no claims of complete peer review."
        ],
        "Zum Erwerb verfügbar": [
            "publisher_scope",
            "Owner direction on 2026-12-13 authorizes commercial acquisition positioning, no advertised price; official Escrow.com process consulted. No transaction initiated. Publisher is Sohadot (sohadot.com)."
        ]
    }
}


def build():
    gov = ri.gov_values()
    items = []
    for name in ("INST-HOME-EN.json", "INST-HOME-DE.json"):
        spec = json.load(open(os.path.join(ri.SPEC_DIR, name), encoding="utf-8"))
        sid = spec["spec_id"]
        sections = SECTION_AUDIT.get(sid, {})
        sources = [*spec.get("nav", []), *(l for section in spec["sections"] for l in section["links"])]
        if any(link["path"] in ("/molybdenum-disulfide/", "/bisulfid-vs-bisulfide/") for link in sources):
            raise ValueError(f"{sid}: unreleased scientific reference must not be advertised as live")
        inputs = [("lead", spec["lead"])] + [(section["heading"], paragraph)
                 for section in spec["sections"] for paragraph in section["paragraphs"]]
        for where, source_text in inputs:
            rendered = ri.resolve(source_text, gov)
            entry = {"spec": sid, "version": spec["version"], "section": where,
                     "text": rendered, "has_governed_value": "{{GOV:" in source_text,
                     "claim_class": "unclassified", "status": "REVIEW"}
            if where == "lead":
                entry.update(claim_class="intro", status="not_a_factual_claim",
                             basis="Institutional mission statement, not a chemical or scientific claim.")
            elif where in sections:
                category, basis = sections[where]
                if category == "publisher_scope" and "sohadot.com" in rendered.lower():
                    status = "owner_confirmed"
                elif category == "publisher_scope":
                    category, status = "escrow_process", "verified"
                    basis = "Escrow.com official domain process, checked 2026-12-13; no transaction, fee payment, or guarantee asserted."
                elif category == "conceptual_use":
                    status = "not_a_factual_claim"
                else:
                    status = "verified"
                entry.update(claim_class=category, status=status, basis=basis)
            items.append(entry)
    result = {"audit_id": "HOMEPAGE-CLAIM-AUDIT-R01",
              "generated_by": "scripts/release/build_homepage_claim_audit.py",
              "method": "Explicit section-level editorial classification with complete paragraph listing, live-link restrictions and owner-identity confirmation. This is not an external peer review and does not certify Google rankings or replace Gate 12-I.",
              "governed_values": gov, "items": items,
              "summary": {"items": len(items),
                          "verified": sum(i["status"] == "verified" for i in items),
                          "owner_confirmation_required": sum(i["status"].startswith("OWNER") for i in items),
                          "owner_confirmed": sum(i["status"] == "owner_confirmed" for i in items),
                          "not_a_factual_claim": sum(i["status"] == "not_a_factual_claim" for i in items),
                          "unclassified": sum(i["status"] == "REVIEW" for i in items)}}
    return result


def main(argv=None):
    mode = (argv or sys.argv[1:] or ["--check"])[0]
    text = json.dumps(build(), indent=1, ensure_ascii=False) + "\n"
    cur = open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else None
    if mode == "--write" and cur != text:
        open(OUT, "w", encoding="utf-8").write(text)
    print(json.loads(text)["summary"])
    return 1 if (mode == "--check" and cur != text) or json.loads(text)["summary"]["unclassified"] else 0


if __name__ == "__main__":
    sys.exit(main())
