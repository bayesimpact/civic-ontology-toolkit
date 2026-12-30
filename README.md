# Civic Ontology

![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)

[Version française](README.fr.md)

[Bayes Impact](https://www.bayesimpact.org) is a tech nonprofit. We build digital services in the public interest, such as [ServicePublic.ai](https://servicepublic.ai), which helps people in France with their administrative procedures. To give the right answer, these services need public information that is up to date. **Civic Ontology is how we work on it:** each rule is written once, with its source and its date, and everything that quotes it follows when it changes.

**Public information deserves the same care as source code.** An opening time, a deadline or a list of documents is written once, with its source and its date. Its history can be read. A test fails when it gets old. Whoever uses it can see where it comes from and propose a correction.

## About Bayes Impact

Civic Ontology is part of [Bayes Impact's research](https://www.bayesimpact.org/research/#civic-ontology), alongside the open-source [Bayes Platform](https://github.com/bayesimpact/bayes-platform).

## The research in brief

*Working paper, December 2026. Nobody has reviewed the facts at scale yet, and the results below will change.*

Since November 2016, the general deadline to register a birth in France has been five days, instead of three ([official guide and exceptions](https://www.service-public.gouv.fr/particuliers/vosdroits/F961)). The law changed once, but every page that had copied it had to be corrected separately. A page left behind misleads a parent, and an AI assistant that reads it repeats the mistake.

Software solved this problem long ago: a value is written once, and everything that uses it refers to it. We are working out how to do the same for the public information of a whole country.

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

On the measured tasks, a fresh second reading found more model-reference candidates than asking the model to check its first answer. Providing the ontology during reading also increased coverage; merging ten drafts reduced the measured coverage. Six of eleven exploratory intervals exclude zero, without adjustment for multiple comparisons. None establishes the accuracy of the extra facts without independent review. [Notebook 10](notebooks/10_where_the_next_cent_goes.ipynb)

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

Related work: [CPSV-AP](https://github.com/SEMICeu/CPSV-AP), the European vocabulary for public services, [Catala](https://arxiv.org/abs/2103.03198), a language to write the law as code, and [ArCo](https://arxiv.org/abs/1905.02840), an open knowledge graph of Italian heritage.

To cite the working paper: Bayes Impact (2026). *Civic Ontology: public information handled like source code.* See also [CITATION.cff](CITATION.cff).

## The toolkit

Civic Ontology is a method, a small tool and ready-made ontologies to do this. It turns web pages into facts that keep their proof and their conditions, then keeps those facts alive.

| In software | In public information | Here |
|---|---|---|
| A constant, declared once | A fact, held once | A row in a Markdown file |
| An import | A page that shows the fact | `{{place/town-hall#hours}}` |
| A type | The shared vocabulary | `ONTOLOGY.md` |
| A test | Is it still true to its source? Does it contradict another? | `civic check` |
| A commit | Who changed the rule, when and why | `civic history` |
| A pull request | A correction, proposed by anyone | A pull request |
| A build | Pages, tables, data, answers for assistants | `civic build`, `civic serve` |

## Light on purpose

**Git is the database.** Everything is a Markdown or JSON file that a person can read and edit without the tool. There is no server, no account and no dependency: Python 3.11 is enough.

**It fits your stack.** Any crawler can write the captures. Any model can answer: a command, an address, the coding agent you already use, or none if you write the facts by hand. Any site or assistant can read the result, as Markdown, JSON, a web component or MCP.

**You can leave.** Stop using the tool and your facts remain, readable, with their sources.

## Try it

```sh
git clone https://github.com/bayesimpact/civic-ontology-toolkit && cd civic-ontology-toolkit
cp -r examples/valombre /tmp/town && uv run civic sync /tmp/town
uv run civic set /tmp/town 'place/town-hall#hours' '9:00 to 16:00'
```

```
1 fact changed, 0 added, 0 removed
  changed     place/town-hall#hours
  to review   service/registry#last-ticket
  to rebuild  pages/passport.md
```

The page follows by itself. The time of the last ticket waits for a person, because no tool can know whether it still holds.

## The moving parts

| Step | Command | Result | Who decides |
|---|---|---|---|
| Collect the pages | `civic collect` | `captures/` | The publisher's rules |
| Induce a vocabulary | `civic induce` | a draft `ONTOLOGY.md` | A person approves with `civic freeze` |
| Extract claims | `civic extract` | `claims/`, each with its quote | Code rejects what the page does not say |
| Review | `civic review` | `reviews.jsonl` | A person |
| Hold | `civic hold` | `facts/` | |
| Check | `civic check` | states and doubts | A person settles each doubt |
| Refresh | `civic refresh` | new dates, facts to compare | A person, only when a quote is gone |
| Run again | `civic regenerate` | a comparison, nothing is written | A person |
| Publish | `civic build`, `civic serve` | pages, tables, `civic.json`, MCP | Drafts are held back |

Each step reads and writes files, so you can enter anywhere. A town that knows its opening hours starts at `facts/`. A team with its own crawler starts at `captures/`. [SPEC.md](SPEC.md) describes every file.

## Learn it step by step

Examples 4 and 8 use fictional readings. Eleven notebooks run without a key or private access. Start with the part you need.

| | Notebook | Data |
|---|---|---|
| **The method** | 1. [A fact is a line of code](notebooks/01_a_fact_is_a_line_of_code.ipynb) | Invented town |
| | 2. [From a page to a capture](notebooks/02_from_a_page_to_a_capture.ipynb) | Official guides |
| | 3. [Induce a vocabulary](notebooks/03_induce_a_vocabulary.ipynb) | Official guides |
| | 4. [Extract, check, review](notebooks/04_extract_check_review.ipynb) | Invented town |
| | 5. [Keep it alive](notebooks/05_keep_it_alive.ipynb) | Invented town |
| | 6. [Build a public view](notebooks/06_use_it_and_measure.ipynb) | Invented town |
| | 7. [Find a rule that changed](notebooks/07_find_a_rule_that_changed.ipynb) | Invented country |
| **The research** | 8. [Read twice](notebooks/08_read_twice.ipynb) | Invented town |
| | 9. [Choose a model for each task](notebooks/09_choose_a_model.ipynb) | Fictional data |
| | 10. [Where the next cent goes](notebooks/10_where_the_next_cent_goes.ipynb) | Our measures |
| | 11. [When to stop reading](notebooks/11_when_to_stop_reading.ipynb) | Our measures |

[DATA.md](DATA.md) says where each dataset comes from and what you may do with it. [docs/PIPELINE.md](docs/PIPELINE.md) explains how to run the chain on many pages.

Then pick a recipe: [start on a new subject](recipes/new-domain.md), [freshness](recipes/freshness.md), [coherence](recipes/coherence.md), [regeneration](recipes/regeneration.md).

**Your agent can do it.** Open this repository with a coding agent and ask it to build an ontology on your subject. [AGENTS.md](AGENTS.md) gives it the method, its limits and the decisions it must leave to you.

## Sources

[Twelve DILA guides](packs/demarches-fr) illustrate XML ingestion.

## Use it

**On a site.** The web component shows each fact with its source, its condition, its proof and its dates. It works without a third party, and no text from a report is parsed as HTML.

```html
<link rel="stylesheet" href="/civic/view.css">
<script type="module" src="/civic/view.mjs"></script>
<civic-ontology src="/civic.json"></civic-ontology>
```

**With an assistant.** `civic serve <folder>` is a local, read-only [MCP](https://modelcontextprotocol.io) server. It returns the condition, the source and the date with each value.

```json
{ "mcpServers": { "civic": { "command": "uv", "args": ["run", "--project", "/path/to/civic-ontology", "civic", "serve", "/path/to/pack"] } } }
```

**Across levels.** A national number lives in the national ontology. A town cites it: `civic check town --parent nation/civic.json`. `civic gather` shows what several levels hold separately.

**Who calls whom.** This repository depends on nothing else. A crawler or an extraction service can feed it. A portal, an assistant or a dataset can read what it publishes.

```mermaid
flowchart LR
  A[Your crawler, or civic collect] --> C[captures]
  M[Any model or agent] --> X[claims]
  C --> X --> R{A person} --> F[facts in Git]
  F --> S[Your site]
  F --> J[civic.json, tables]
  F --> P[MCP, assistants]
  F -. quote gone, date passed .-> A
```

## Research and replication

The notebooks above explain the method and plot [aggregate data](notebooks/data/README.md) from the [working paper and methods white paper](https://www.bayesimpact.org/research/#publications). They do not repeat inference. For the research overview, see [Civic Ontology at Bayes Impact](https://www.bayesimpact.org/research/#civic-ontology).

## When to choose something else

- Your information lives in databases: a tool that reads their schema will serve you better, such as [NVIDIA auto-ontology](https://github.com/NVIDIA/auto-ontology).
- You need formal reasoning or an exchange with the semantic web: use OWL or SKOS with a dedicated editor.
- You have ten pages that rarely change: a good page and a calendar reminder are enough.

## Limits

- It says where a fact comes from and since when. It never says that a fact is true.
- A quote proves that the words are on the page. Whether they were understood is for a person to say.
- It describes services, places, documents and rules. It must never be used to classify people or their situations.
- The MIT License covers the tool. The information keeps the rights of its publisher, and `sources.json` records what each one allows.

[Contributing](CONTRIBUTING.md) · [Evidence](docs/EVIDENCE.md) · [Review](docs/REVIEW.md) · [Monitoring](docs/MONITORING.md)

## Citing & credit

Civic Ontology is developed by Bayes Impact. Claude and Codex have assisted development and research workflows; Bayes Impact is responsible for the published work.

## License and data rights

The toolkit is [MIT licensed](LICENSE). [DATA.md](DATA.md) distinguishes reusable examples, aggregate research results and source-specific rights. Opening the toolkit does not grant permission to redistribute every page it reads or every intermediate model output. See [the publication checklist](docs/PUBLICATION.md).
