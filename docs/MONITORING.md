# Monitoring public service information

Use the latest complete audit for each page. The caller supplies an explicit calendar date and recorded HTTP observations. This module performs no live requests, scheduling, notification or publication.

## Reproduce an example from the repository root

```python
import json
from pathlib import Path
from civic_ontology import audit
from civic_ontology.monitor import monitor

report = audit(**json.loads(Path("examples/captures/1.json").read_text()))
result = monitor(
    pages=[dict(report=report, interval_days=14, links=["/apply"])],
    checks={"https://town.example/apply": dict(status=404, checked_at="2026-01-19")},
    as_of="2026-01-20", single=["opens"], clock=["opens"],
    deadlines=["application_closes"],
)
assert result["counts"] == {"recrawl_due": 1, "link_missing": 1}
assert result["schedule"][0]["next_check"] == "2026-01-15"
```

## Interpretation

- **Freshness.** Use verified_at only for a successful verification of the same content. Otherwise the capture date starts the interval. Use updated_at only for a trusted editorial update. A newer date calls for immediate review. An overdue check says nothing about whether an old statement remains true. Supply interval_days per page based on change history or risk. The fallback is 30 days.
- **Deadlines.** Declare relations that explicitly give a closing date. Supply ISO calendar dates as values, preserving the original quotes. Ambiguous dates require review. Today counts as near, yesterday as passed. The horizon defaults to 14 days and can advance the next check. A passed deadline does not prove that the service is closed. Archive pages skip deadline and conflict checks. Publication years and expected recrawl dates are never interpreted as application deadlines.
- **Conflicts.** Only declare a relation single-valued if two different current values under identical conditions would warrant review. Match exact subject, relation, conditions, schema and authority scope. Use canonical entity identifiers to avoid homonyms. For clock relations, 9h and 09:00 compare equally. Attach optional validity by claim ID with inclusive from and through dates. Unknown validity is treated as potentially active. Do not mix historical captures of one document.
- **References.** Supply links from each page and checks indexed by absolute URL. The monitor resolves relative paths, ignores fragments and follows recorded redirects with a location. It distinguishes missing (404 or 410), restricted, temporary or inconclusive failures, loops, redirects, absent observations and results older than max_age (30 days). It cannot verify fragment anchors, detect soft 404s or infer that a 200 response has the intended content. Confirm missing links before editing.
- **Output.** Use targets to prioritize destinations affecting the most distinct documents within each scope. Use alerts for the specific source, claim or link and schedule for the next check. Preserve the source audit to resolve evidence offsets. Counts represent observations, not confirmed defects.

Dates use the calendar day in the supplied timestamp. Normalize to the authority's time zone before use. Hour-level cutoffs, recurring exceptions and ambiguous locales require separate review. No signal authorizes an automatic edit.
