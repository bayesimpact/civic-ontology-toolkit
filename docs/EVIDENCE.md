# Evidence: from a captured page to a reviewed claim

Part of [Civic Ontology](../README.md), by Bayes Impact, MIT License. `civic extract` and `civic review` rely on this part. It can also be used alone, on captures and claims from any other tool. It turns extraction results into reviewable observations anchored in a specific capture of a page.

## Start here

1. Read [the first capture](../examples/captures/1.json) and [the next capture](../examples/captures/2.json). Both are fictional. Saturday opening moves from 09:00 to 10:00.
2. Run the offline comparison below with Python 3.11 or later. No API credentials, model or database are needed.
3. See [the review protocol](REVIEW.md) before connecting an extractor. Evidence is necessary for acceptance. Publication requires independent authorization and review.
4. See [contribution guidance](../CONTRIBUTING.md) for tests and release boundaries.

```sh
uv run civic audit examples/captures/2.json --previous examples/captures/1.json --summary
uv run pytest
```

The example returns one new observation and one no longer observed. The reviewer must decide whether the timetable actually changed. Omit the summary flag to inspect offsets and evidence hashes. The CLI exits with 1 for rejected rows and 2 for invalid inputs.

## From a capture to a review queue

An editor or a model can propose a vocabulary from representative pages. A domain reviewer freezes relation names and definitions. The toolkit fingerprints that vocabulary, prepares a request for an extraction agent, verifies the returned evidence and compares captures. The caller supplies the authorized model and retains the original text privately.

```python
from civic_ontology import prepare, audit

def extract(ontology, source, authorized_extractor):
    envelope, request = prepare(ontology, source)
    claims = authorized_extractor(request)
    return audit(ontology, source, dict(envelope, claims=claims))
```

The callback returns a list of dictionaries. In the full chain, `civic_ontology.models` provides it for a command, an address, a coding agent or a recording. Give `types` in the vocabulary to have the type of each subject checked too.

## Monitoring between captures

[Monitoring guide](MONITORING.md) · [Python implementation](../civic_ontology/monitor.py) · [Test cases](../tests/test_monitor.py)

Use the offline monitor to plan recrawls, flag conflicting statements, track deadlines and group broken references by destination. The input is an audit plus trusted crawler metadata. This stage requires no model or network.
