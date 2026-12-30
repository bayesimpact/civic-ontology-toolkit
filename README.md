# Civic Ontology

![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)

**The open-source toolkit for maintaining public information as source code.**

A town hall now closes at 4 pm. The passport page picks up the new hours. Can the registry still issue the last ticket at 4:30 pm? Civic Ontology flags the dependency for a person to review.

## About Bayes Impact

[Bayes Impact](https://www.bayesimpact.org) is a technology nonprofit building AI for people who need help and the people who help them. [Bayes Platform](https://www.bayesimpact.org/platform/) enables public institutions and nonprofits to build AI grounded in their knowledge and services.

## What Civic Ontology does

- Record a rule once in Markdown, with its source, date and conditions.
- Trace which pages quote the rule and which other facts need review when it changes.
- Build pages, tables and JSON, or give an assistant access to publishable facts with `civic serve my-folder --public`.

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

A model can propose a claim. The toolkit checks that the quoted words appear in the source. A person decides whether the claim captures the rule and its conditions. Public builds exclude drafts by default.

| Command | Purpose |
|---|---|
| `civic collect` | Read the declared sources |
| `civic extract` | Propose claims with supporting quotes |
| `civic review` | Review the proposals |
| `civic check` | Flag conflicting values and dates to check |
| `civic build` | Generate the files for publication |

See the [specification](SPEC.md), [recipes](recipes) and [eleven notebooks](notebooks). The [first notebook](notebooks/01_a_fact_is_a_line_of_code.ipynb) walks through Valombre. The [XML reader](packs/demarches-fr) uses twelve official guides from Service-Public.gouv.fr / DILA.

## Published research

The [working paper](https://www.bayesimpact.org/documents/civic-ontology-preprint.en.pdf) and [methods white paper](https://www.bayesimpact.org/documents/civic-ontology-white-paper.en.pdf) describe the December 2026 study. Use the [aggregate data](notebooks/data/README.md) to plot the published figures without rerunning the models. See also [Civic Ontology](https://www.bayesimpact.org/research/civic-ontology/) and [Data Points](https://github.com/bayesimpact/datapoints).

![A birth registration in the ontology. The rule is written once, and each special case keeps its place.](docs/images/birth-graph-en.png)

| | France | Europe |
|---|---|---|
| Public websites | 17,489 with pages collected | 26,159 listed in seven countries |
| Pages searched for old rules | 715,379 | 27,049 first pages collected |
| Pages read in full by a model | 56,048 | Not reported |
| Candidate facts extracted with their source sentence | 548,774 | Not reported |
| Ontology | 42 types, 180 properties, 39 relations | Tested on 200 UK pages |

*As of 28 December 2026. Some websites refuse to be read by a program, and we leave them alone. These are pipeline counts, not independently verified facts. The underlying corpus is not distributed here; the text of the pages belongs to its publishers.*

### 1. Which model for which task?

[Figures 4 and 5](https://www.bayesimpact.org/documents/civic-ontology-preprint.en.pdf) compare costs and scores by task. Scores measure agreement with a model-built reference. Some judges also compete. [Notebook 9](notebooks/09_choose_a_model.ipynb) illustrates the method with fictional numbers.

### 2. Where should the next cent go?

![Eleven exploratory comparisons with 95% intervals. Six exclude zero, five include it.](docs/images/experiments-en.svg)

On the measured tasks, a fresh second reading found more model-reference candidates than asking the model to check its first answer. Providing the ontology during reading also increased coverage. Merging ten drafts reduced the measured coverage. Six of eleven exploratory intervals exclude zero, without adjustment for multiple comparisons. None establishes the accuracy of the extra facts without independent review. [Notebook 10](notebooks/10_where_the_next_cent_goes.ipynb)

### 3. When can we stop reading?

The fourth block of 10,000 pages still brings 62,932 new labels, 14% fewer than the first. The schema experiment compares a draft from 500 pages with one from 4,000; the measured difference was −1.2 coverage points (95% interval −3.7 to +0.9), which does not establish equivalence. [Notebook 11](notebooks/11_when_to_stop_reading.ipynb)

### 4. How do we find a rule that changed, without a list of the rules?

Group the sentences that are the same except for a number, say why the numbers differ, then let the law decide. The majority can be wrong. [Notebook 7](notebooks/07_find_a_rule_that_changed.ipynb) runs it on an invented country where we planted the errors.

### What to keep in mind

- **Models made the reference** used to score other models. Two of the judges, Claude Opus 5.6 and GPT-6.3 Astra, are also candidates.
- **We have no error rate to give for French websites.** People have to read a sample first.
- **It is mostly one country and one language.** The UK trial is small and not reviewed.
- **Some choices were made after seeing the results.** See the methods white paper.
- Google.org funds Bayes Impact, and Google models are among those compared.

## Contributing

When reporting an error, include the source, date and relevant condition. Use fictional examples in tests. See [Contributing](CONTRIBUTING.md) and [Security](SECURITY.md).

## License

The code is [MIT licensed](LICENSE). Each source retains its [own terms](DATA.md). Check reuse rights before sharing quotes or model outputs.

## Citing & credit

Bayes Impact develops and publishes Civic Ontology. Cite [the software](CITATION.cff), the relevant publication and the original sources.

Claude and Codex assisted with development and research. Bayes Impact is responsible for the published work.

*[Lire en français](README.fr.md)*
