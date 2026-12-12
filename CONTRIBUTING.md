# Contributing

This repository is a synthetic FDE deployment example. Contributions are welcome when they make the customer integration, acceptance gates, or review workflow more concrete without implying a production deployment.

## Start locally

Use Python 3.10+; offline checks require no API key or third-party package.

```bash
python evaluate.py
python -m unittest discover -s tests -v
```

## Good contribution areas

- Add invented cases and focused acceptance tests for missing, stale, conflicting, or revoked evidence.
- Improve tenant-scoped retrieval adapters while keeping tenant identity outside model-controlled input.
- Add a claim-level grounding review surface or evaluation with labeled synthetic examples.
- Improve timeout, observability, and cost-budget behavior in the optional Muse path.

Keep all fixtures fictional. Do not submit customer data, credentials, or unlicensed documents. A model draft must never approve coverage, dispatch, or work-order writes. Include a test that exercises the failure mode your change addresses, and explain any remaining production gap in the PR description. The browser explorer is illustrative; security gates belong in the Python service or a real backend.
