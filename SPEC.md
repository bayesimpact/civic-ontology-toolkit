# The Civic Ontology format

Version 1, format of the toolkit 0.4. By Bayes Impact, MIT License.

Everything is a text file in a folder. Any tool can read it, and Git keeps its history.

```
ontology/
  ONTOLOGY.md          what this level is: its types, properties, relations and views
  sources.json         where the information comes from and what may be shown
  captures/*.json      what a page said on a given day
  claims/*.json        what a model proposed, checked against the page
  reviews.jsonl        what people decided
  facts/**/*.md        one entity per file
  pages/**/*.md        pages that cite facts, if they live here
  civic.lock.json      last known values, written by the tool, committed
  questions.tsv        questions with a known answer, to measure progress
  recordings/*.json    answers of the models, to replay a run without a key
  local/               texts that cannot be shared, out of Git
```

Only `ONTOLOGY.md` and `facts/` are required. A town that writes its facts by hand needs nothing else.

## ONTOLOGY.md

The header holds `civic_ontology: 1`, `name`, `scope` (a short unique name), and optionally `url`, `language`, `version` and `every`, the default monitoring frequency in days. `status: draft` says that nobody has approved the vocabulary yet. `civic freeze` replaces it by `reviewed` and `reviewed_by`.

The tables below are optional. When one is present, an unknown name is reported. Headings can be in English or in French.

| Section | Columns |
|---|---|
| `## Types` | Type, Meaning, Every, Holder, Personal, Parent |
| `## Properties` | Property, Label, Meaning, On, Values |
| `## Relations` | Relation, Label, Inverse, Meaning, On, To |
| `## Views` | View, Shows |

`Label` is the wording shown to readers. `On` lists the types a term applies to. `Values` is `one` when a subject can hold a single value under the same condition, else `many`. A view names the properties and relations it shows, and becomes a table at build time. Mark the types that describe people with `Personal: yes`, and they never leave the folder.

## An entity

The header holds `id` (as `type/name`), `type`, `name`, and optionally `source`, `holder`, `every`, `visibility: internal` and `status: draft`. Free text can sit anywhere outside the tables and is kept as is.

| Column of `## Facts` | In French | Meaning |
|---|---|---|
| Fact | Fait | Name of the fact inside the entity. Its full name is `type/name#fact`. A second value is named `fact-2` |
| Value | Valeur | The value, or a text that contains `{{type/name#fact}}` |
| Condition | Condition | When it applies. Empty means that the page gives no condition |
| Applies from | Applicable du | First day of the rule, when the source gives it. Empty means already in force |
| Applies until | Applicable jusqu’au | Last day of the rule, included. Empty means no known end |
| Quote | Extrait | The words of the page that prove it |
| Source | Source | Where it was read. Defaults to the entity's |
| Collected | Collecté le | Last time the tool or a person read it at the source, `YYYY-MM-DD` |
| Checked | Vérifié le | Last time a person confirmed it |
| Every | Tous les | Days between two readings, or `never` for an archive. Defaults to the entity, its type, then the ontology |
| Holder | Tenu par | Who can decide. A role rather than a name |
| Depends on | Dépend de | Facts or whole entities, separated by commas |
| Visibility | Visibilité | `internal` keeps the fact out of what is published |
| Status | Statut | `draft` for a claim nobody has checked. It is never published |

`## Relations` has two columns, Relation and To. A vertical bar inside a cell is written `\|`. A numbered name never changes, so a link to `fee-2` stays valid when `fee` disappears.

## States

The first one that applies wins.

| State | Meaning |
|---|---|
| `missing` | No value |
| `conflict` | Sources disagree |
| `differs` | The source no longer says the same thing |
| `dependency` | A fact it depends on changed since it was last checked |
| `ended` | Its last day has passed. Kept to explain older cases, never given as today's answer |
| `due` | Its next reading is past |
| `undated` | No reading date, or no frequency |
| `coming` | Decided, with a first day that has not come. Read again on the eve, since a rule can be postponed |
| `current` | Up to date |
| `archive` | Not monitored, on purpose |

A fact made only of references takes the worst state of what it cites. Its next reading is the earliest of theirs. A reading date says when we looked. It never proves that the rule is still in force.

Two days answer two questions. The reading date says when we looked. The days in Applies from and Applies until say when the rule holds. A rule that changes is two facts, the old one with its last day and the new one with its first day: that is a succession, and `two_values` stays silent. When an event decides which rule holds, such as the day a request is filed, write it in the condition of both facts and leave Applies until empty on the old one while it still serves earlier cases. A text that is only announced or voted, and not yet published, is not a fact.

## sources.json

```json
{
  "publisher": "Town of Valombre",
  "licence": "Open Licence 2.0",
  "sources": [{ "id": "passport", "url": "https://valombre.example/passport", "reuse": "text" }]
}
```

| `reuse` | What is kept in Git | What is published |
|---|---|---|
| `text` | The text of the page | Facts and quotes |
| `facts` | Facts and their quotes. The text stays in `local/` | Facts, without quotes |
| `none` | Same as `facts` | Nothing |

An absent `reuse` counts as `facts`. A repository that you open to everyone should only hold sources marked `text`. Keep the others in a private repository and publish the build. `reader` names another reader for sources that are not web pages, and `civic collect` leaves them to it.

## A capture

What any crawler can write in `captures/`:

```json
{ "id": "passport", "scope": "valombre", "url": "https://valombre.example/passport", "title": "Passport",
  "captured_at": "2026-12-23T08:00:00+00:00", "sha256": "…", "text": "…" }
```

`sha256` is the fingerprint of the UTF-8 text. `updated_at` can hold the date given by the publisher.

## Observations

What a crawler that already knows the facts hands to `civic observe`:

```json
[{ "fact": "place/town-hall#phone", "value": "01 99 00 12 34", "source": "https://town.example/town-hall", "collected": "2026-12-23" }]
```

## A review

One line of `reviews.jsonl`. `key` names a claim by its page, relation, subject, value and condition, so a decision outlives a new version of the vocabulary. `by` holds a role rather than a name.

```json
{ "key": "9f2c…", "document": "passport", "decision": "correct", "by": "registrar", "day": "2026-12-23", "claim": { "…": "…" }, "reason": "48 hours is for a couple", "conditions": "couple" }
```
