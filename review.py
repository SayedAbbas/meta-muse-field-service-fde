"""Build a source-visible review packet for the synthetic field-service demo."""

from __future__ import annotations

import argparse
import json

from triage import load_fixtures, retrieve, run, scoped_case


def review_packet(data: dict, tenant: str, case_id: str, *, mode: str = "offline", client=None) -> dict:
    """Resolve entitlement before selecting evidence; keep any model draft non-authoritative."""
    case, asset = scoped_case(data, tenant, case_id)
    result = run(data, tenant, case_id, mode=mode, client=client)
    docs = retrieve(data, tenant, asset["model"], case["incident_on"])
    cited = set(result.get("muse_draft", {}).get("citation_ids", []))
    return {
        "tenant_id": tenant,
        "case_id": case_id,
        "decision": result["decision"],
        "draft_status": result["draft_status"],
        "muse_draft": result.get("muse_draft"),
        "evidence_for_reviewer": [
            {"id": d["id"], "kind": d["kind"], "effective_on": d["effective_on"],
             "text": d["text"], "cited_by_model": d["id"] in cited}
            for d in docs
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Synthetic source-visible field-service review packet")
    parser.add_argument("--tenant", required=True)
    parser.add_argument("--case", required=True)
    args = parser.parse_args()
    print(json.dumps(review_packet(load_fixtures(), args.tenant, args.case), indent=2))


if __name__ == "__main__":
    main()
