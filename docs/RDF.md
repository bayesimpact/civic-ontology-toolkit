# Export an ontology as RDF

From the repository root, try the [fictional public services of Valombre](../examples/valombre-services).

```sh
uv run civic rdf examples/valombre-services /tmp/valombre-rdf --day 2026-12-30
uv run --no-project --with pyshacl==0.40.2 python tools/check_cpsv_ap.py /tmp/valombre-rdf --json /tmp/valombre-check.json
```

The first command works offline with the Python standard library. It writes **civic.ttl** (Turtle) and **civic.jsonld** (JSON-LD) to a separate directory. Both describe the same graph. A fixed date makes the result reproducible. Choose a stable public namespace with `--base https://town.example/id/` or keep the default `urn:civic:<scope>:`. Use a different namespace for each ontology.

## What leaves the folder

The export shares the publication filter of `civic build`. It omits drafts, internal facts and personal entities. Quotes require explicit permission to reproduce text. `--drafts` is for private previews only. It marks unchecked facts and adds a warning to the dataset. Always use separate destinations for private and public exports.

Each `civic:Fact` keeps the value, condition, source, applicable dates, reading date and review state when available. `civic:subject` identifies the entity and `civic:term` the local property or relation. The exporter keeps the local vocabulary even without a European mapping. Facts shared by a parent belong to that parent's export.

## Map public services to CPSV-AP 3.2.0

Start from [the example mapping](../examples/valombre-services/cpsv-ap.json). A folder without `cpsv-ap.json` produces generic RDF only.

1. Give the catalogue a description and an identified publisher. In `types`, map each local type to a class and the predicate for its name.
2. In `terms`, choose the local subject types (`on`) and a predicate (`property`). For a linked resource give its `class`. Use `value` to create a node from a fact and `label` for an additional label. Use `inverse` to reverse an explicit relation.
3. Put unmapped types and terms under `none` with reasons. The exporter checks vocabulary coverage. Review the meaning of each mapping separately.
4. Give each service a stable identifier, title, sourced description and at least one competent public organisation. Identify the organisation by its preferred name and territorial scope. A contact point alone does not establish responsibility.

Dates and conditions travel with the original fact. The European view repeats qualifications in text and omits expired or future values. A direct, unqualified link needs an unconditional relationship. Values without a suitable equivalent remain in Civic terms. A consumer that reads only CPSV-AP may miss information.

## Validate separately

The second command compares the graphs and applies the [official SHACL shapes](https://semiceu.github.io/CPSV-AP/releases/3.2.0/shacl/cpsv-ap-SHACL.ttl) for the [European profile](https://semiceu.github.io/CPSV-AP/releases/3.2.0/). It downloads the shapes once and checks their SHA-256 digest. For offline use, install the validator dependencies first and pass `--shapes /path/to/cpsv-ap-SHACL.ttl`. Use the checker only on trusted local exports.

Valombre has two services. Both pass, and the checker catches 60 deliberate mutations. Use `--no-breaks` to skip mutations. Exit status 1 reports a mismatch, a failed constraint, a missed mutation or an export with no services. An empty check is inconclusive.

The JSON report lists direct violations by service in `service_issues`, all violations in `nodes` and uncovered classes in `never_tested`. Check linked resources and the entire graph even when a service has no direct violations. SHACL cannot establish that the facts are true or that the catalogue is exhaustive.

## Collect evidence during extraction

For an existing folder with captures and a mapping, try the extraction in a private working copy. A new prompt requires new recordings. A live provider may charge for them. The commands below use the local agent workflow.

```sh
civic regenerate town --cpsv --model agent:editor
civic extract town --cpsv --model agent:editor --json
civic review town
civic hold town --drafts
civic rdf town private-preview --drafts
```

With `--cpsv`, the same request asks for the purpose, responsible public body and jurisdiction. The mapping must declare a literal description, a direct public service to public organisation relation and a direct public organisation to location relation. Use [the sample](../examples/valombre-services/cpsv-ap.json) as a template. A schema that maps a contact or a generic organisation to legal responsibility needs correction first. No additional model pass runs. The ordinary extraction prompt remains unchanged without this flag.

The full claim file records which local claims support each service, unresolved fields, conditional links and the mapping fingerprint. Search for `cpsv.services` in `claims/*.json`. A missing field here means missing on that capture. The folder may contain other evidence. Unsupported objects and conditions are excluded from these mapped claims. A conservative English and French wording check can miss paraphrases or negations. All candidates still require a human decision. Verify the legal role, organisation identity, exceptions, and the geographical scope against the source.

For large runs, split by jurisdiction and stable source identifiers. The CLI reads one capture at a time and stores per-document summaries in memory. An extraction replaces the selected claim files. Review changes with `regenerate` first. Compare the inventory with the original input, including documents with zero service claims, to detect omissions. Use the validator above on the entire reviewed output without `--drafts` before making any conformance statement.
