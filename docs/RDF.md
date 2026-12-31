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

## Test responsibility separately from structure

The European [CPSV-AP 3.2.0 profile](https://semiceu.github.io/CPSV-AP/releases/3.2.0/) links a service to the public organisation responsible for delivering it. A town hall can receive a planning application while another organisation examines it. The power to decide requires its own evidence. Model a narrower service only if the source establishes who is responsible for that step.

1. Give each service a stable identifier and link the organisation and place to independently checked identifiers. A matching name alone can confuse municipalities.
2. Keep the dated source, relevant passage, role, territory, legal basis, exceptions and any expiry or repeal. A delegation to sign a document does not by itself transfer responsibility to another organisation.
3. Validate the entire graph and compare the Turtle and JSON-LD representations. Check each service and each organisation against an independent list of expected links. Swap two municipalities, then two authorities. Both tests should fail even if the entities have the right RDF types.
4. Report unreachable pages and disagreements separately. A repeated rule is evidence of textual consistency. Establish accuracy through independent review, including a sample of the cases the system rejected.

The public CLI handles extraction and RDF export. The municipal cross-checks below were a separate research exercise. Running the CLI does not access municipal registers.

### French pilot, 31 December 2026

This exploratory follow-up is separate from the December working paper. The input contained 5,881 entries across 4,051 URLs. Each entry combines a URL, type and title. Grouping by family and identified municipality yielded 4,281 possible cases to investigate. The evidence filters retained 979 entries covering 825 pairs. Five pairs were withheld because their identifiers were ambiguous.

| Family | Entries | Pairs to review | Simulated services | Named reception points found again | Territorial rule found again in the remaining cases |
|---|---:|---:|---:|---:|---:|
| Civic registration at 16 | 2,764 | 2,026 | 254 | 7/7 | 228/247 |
| Birth registration | 1,102 | 952 | 242 | 1/1 | 199/241 |
| Death registration | 1,177 | 941 | 319 | — | 291/319 |
| Planning applications | 838 | 362 | 5 | 1/1 | 4/4 |
| Total | 5,881 | 4,281 | 820 | 9/9 | 722/811 |

The draft graph covered 698 municipalities and 57,013 triples. It passed SHACL checks as a whole. Separate checks caught 1,640 deliberate link substitutions. The nine named cases were selected for that feature. The other 811 cases came from 743 URLs. We could recheck 722 cases on 663 URLs and found the relevant wording in all 722. Of the 89 unresolved cases, 78 had access or crawler restrictions, ten redirected and one timed out. Multiple procedures can share a page. Neither proportion estimates the accuracy of the ontology. The underlying records and draft graph remain private.

### Research and contributions

Can independent reviewers tell a locally documented responsibility from a national rule repeated on a municipal website? A useful evaluation would sample accepted and rejected cases by service family, ask two reviewers to label reception, examination and decision separately, then report agreement by role. Track unresolved cases and false assignments separately.

[Contribute a fictional regression case](../CONTRIBUTING.md) with two organisations, a territory, a dated rule, expected triples and one link that should fail. Useful edge cases include homonymous places, an expired delegation or a service delivered outside the applicant’s home municipality. Use reserved example domains and omit personal data.
