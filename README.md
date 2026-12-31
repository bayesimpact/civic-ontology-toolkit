# Civic Ontology

**Bayes Impact** · Working paper v0.4 · December 2026 · [MIT license](LICENSE)

[Français](README.fr.md) · **English**

[Working paper](https://www.bayesimpact.org/documents/civic-ontology-preprint.en.pdf) · [Methods](https://www.bayesimpact.org/documents/civic-ontology-white-paper.en.pdf) · [Pareto frontiers](#pareto-frontiers) · [Quick start](#getting-started)

**The open-source toolkit for maintaining public information as source code.**

A town hall moves closing time to 4 pm. The passport page is up to date, but the registry still advertises a last ticket at 4:30 pm. Civic Ontology links each rule to its source and flags the pages that need review.

**715,379 pages screened in France.** Models read 56,048 pages in full and proposed 548,774 candidate facts, each linked to a source sentence. Their accuracy remains to be verified.

![The fourth block of 10,000 pages still adds 62,932 new labels, down from 73,190 in the first.](docs/images/labels-en.svg)

*One service can go by several names. The fourth block adds 62,932 new labels, some of which differ only in spelling.*

## Inventory on 28 December 2026

The [working paper](https://www.bayesimpact.org/documents/civic-ontology-preprint.en.pdf) and [methods white paper](https://www.bayesimpact.org/documents/civic-ontology-white-paper.en.pdf) describe the December 2026 study. Use the [aggregate data](notebooks/data/README.md) to reproduce figures 3b and 6. Figures 4 and 5 come directly from the PDF. See also [Civic Ontology](https://www.bayesimpact.org/research/civic-ontology/) and [Data Points](https://github.com/bayesimpact/datapoints).

| | France | Europe |
|---|---|---|
| Public websites | 17,489 with pages collected | 26,159 listed in seven countries |
| Pages searched for old rules | 715,379 | 27,049 first pages collected |
| Pages read in full by a model | 56,048 | Not reported |
| Candidate facts extracted with their source sentence | 548,774 | Not reported |
| Ontology | 42 types, 180 properties, 39 relations | Tested on 200 UK pages |

*As of 28 December 2026. Some websites refuse to be read by a program, and we leave them alone. These are pipeline counts, not independently verified facts. The underlying corpus is not distributed here; the text of the pages belongs to its publishers.*

The [29 December European update](https://www.bayesimpact.org/research/civic-ontology/#reach) brings the total to **30,852 first pages collected**. The benchmarks below use the original study samples.

## Pareto frontiers

### Which model for which task?

[Figures 4 and 5](https://www.bayesimpact.org/documents/civic-ontology-preprint.en.pdf#page=3) compare costs and scores by task. Scores measure agreement with a model-built reference. Some judges also compete. [Notebook 9](notebooks/09_choose_a_model.ipynb) illustrates the method with fictional numbers.

The **Pareto frontier** connects the best observed options at each budget. Cost increases to the right on a logarithmic scale. Higher points score better. Vertical axes are truncated.

![Extraction on 830 pages and ten ontologies built per model. The construction score combines coverage and accuracy on 600 pairs using a formula chosen after the first results.](docs/images/pareto-4-en.png)

![Classification of 600 facts and verification of 300 alerts. Cost per operation in US cents at 26 December 2026 list prices.](docs/images/pareto-5-en.png)

## Eleven comparisons

**What does a second read add?** On 500 pages, a second pass by the same model raised recall by **2.8 percentage points** (95% interval +2.2 to +3.5). Models built the reference. People still need to check the facts.

![Eleven exploratory comparisons with 95% intervals. Six exclude zero, five include it.](docs/images/experiments-en.svg)

On the measured tasks, a fresh second reading found more model-reference candidates than asking the model to check its first answer. Providing the ontology during reading also increased coverage. Merging ten drafts reduced the measured coverage. Six of eleven exploratory intervals exclude zero, without adjustment for multiple comparisons. None establishes the accuracy of the extra facts without independent review. [Notebook 10](notebooks/10_where_the_next_cent_goes.ipynb)

### When can we stop reading?

The schema experiment compares a draft from 500 pages with one from 4,000; the measured difference was −1.2 coverage points (95% interval −3.7 to +0.9), which does not establish equivalence. [Notebook 11](notebooks/11_when_to_stop_reading.ipynb)

### How do we find a rule that changed, without a list of the rules?

Group the sentences that are the same except for a number, say why the numbers differ, then let the law decide. The majority can be wrong. [Notebook 7](notebooks/07_find_a_rule_that_changed.ipynb) runs it on an invented country where we planted the errors.

## Study limitations

- **Models made the reference** used to score other models. Two of the judges, Claude Opus 5.6 and GPT-6.3 Astra, are also candidates.
- **We have no error rate to give for French websites.** People have to read a sample first.
- **It is mostly one country and one language.** The UK trial is small and not reviewed.
- **Some choices were made after seeing the results.** See the methods white paper.
- Google.org funds Bayes Impact, and Google models are among those compared.

## What Civic Ontology does

- Record a rule once in Markdown, with its source, date and conditions.
- Trace which pages quote the rule and which other facts need review when it changes.
- Build pages, tables and JSON, or give an assistant access to publishable facts with `civic serve my-folder --public`.

![A birth registration in the ontology. The rule is written once, and each special case keeps its place.](docs/images/birth-graph-en.png)

## Getting started

Use Python 3.11 or later and [uv](https://docs.astral.sh/uv/) to change the opening hours in Valombre, a fictional town. No API key required.

```sh
git clone https://github.com/bayesimpact/civic-ontology-toolkit
cd civic-ontology-toolkit
town=$(mktemp -d)
cp -R examples/valombre/. "$town/"
uv run --locked civic sync "$town"
uv run --locked civic set "$town" 'place/town-hall#hours' '9:00 to 16:00'
```

The command lists the [passport page](examples/valombre/pages/passport.md) for rebuilding and the [last ticket time](examples/valombre/facts/registry.md) for review. Your changes stay in the temporary copy.

## From source to publication

[See the full extraction and human review workflow (figure 2, PDF)](https://www.bayesimpact.org/documents/civic-ontology-preprint.en.pdf#page=2)

A model can propose a claim. The toolkit checks that the quoted words appear in the source. A person decides whether the claim captures the rule and its conditions. Public builds exclude drafts by default.

| Command | Purpose |
|---|---|
| `civic collect` | Read the declared sources |
| `civic extract` | Propose claims with supporting quotes |
| `civic review` | Review the proposals |
| `civic check` | Flag conflicting values and dates to check |
| `civic build` | Generate the files for publication |
| `civic rdf` | Export Turtle and JSON-LD with an optional CPSV-AP mapping |

See the [specification](SPEC.md), [recipes](recipes) and [eleven notebooks](notebooks). The [first notebook](notebooks/01_a_fact_is_a_line_of_code.ipynb) walks through Valombre. The [XML reader](packs/demarches-fr) uses twelve official guides from Service-Public.gouv.fr / DILA.

## RDF and European public services

[Compare three procedures in JSON and RDF/Turtle](https://www.bayesimpact.org/research/civic-ontology/#formats). All three RDF examples passed the published SHACL checks for **CPSV-AP 3.2.0**, the European application profile for public services. PROV records the quoted passages. [Export and validate two fictional services](docs/RDF.md) with the official SHACL shapes.

```sh
uv run civic rdf examples/valombre-services /tmp/valombre-rdf --day 2026-12-30
```

[Extract service evidence](docs/RDF.md#collect-evidence-during-extraction) with `civic extract town --cpsv`. The same request looks for the purpose, responsible public body and territorial scope.

### Who receives the application and who decides?

RDF lets two directories link a procedure to the same organisation and territory. A town hall can receive an application and another public body can examine it. The power to decide requires separate evidence. A file can pass structural checks with the wrong town hall.

**Exploratory follow-up, 31 December 2026**, separate from the working paper. Grouping 5,881 entries gave us an estimated 4,281 service and municipality pairs to review. All 820 simulated services across 698 municipalities passed SHACL checks. Separate checks caught all 1,640 deliberate swaps of a municipality or public body.

We found all nine reception points selected because the passage named them. We recovered the territorial rule for 722 of the remaining 811 cases (89.0%). We could not recheck the other 89. These figures cannot tell us how often the authority was correctly identified.

[Compare the four service families](https://www.bayesimpact.org/research/civic-ontology/#cpsv) · [Methods and detailed results](docs/RDF.md#french-pilot-31-december-2026)

### Research and contributions

How can we distinguish local evidence from a national rule repeated on a municipal website? [Contribute a fictional case](CONTRIBUTING.md) with two organisations, an expired delegation and links that should pass or fail. Specify who receives, examines and decides the application.

## A shared source for agents

Once a reviewer approves a correction to the shared source, every agent that reads it can use the updated rule. Paul Duan describes this principle in his [guide to agentic organization](https://github.com/pyduan/agentic-organization).

## About Bayes Impact

[Bayes Impact](https://www.bayesimpact.org) is a technology nonprofit building AI for people who need help and the people who help them. [Bayes Platform](https://www.bayesimpact.org/platform/) enables public institutions and nonprofits to build AI grounded in their knowledge and services.

## Contributing

When reporting an error, include the source, date and relevant condition. Use fictional examples in tests. See [Contributing](CONTRIBUTING.md) and [Security](SECURITY.md).

## License

The code is [MIT licensed](LICENSE). Each source retains its [own terms](DATA.md). Check reuse rights before sharing quotes or model outputs.

## Citing & credit

Bayes Impact develops and publishes Civic Ontology. Cite [the software](CITATION.cff), the relevant publication and the original sources.

Claude and Codex assisted with development and research. Bayes Impact is responsible for the published work.

*[Lire en français](README.fr.md)*
