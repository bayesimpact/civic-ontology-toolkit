# Run the chain on many pages

The commands work the same way on ten pages or ten thousand. What changes is the order of the work, the cost and the failures. This page describes the chain we use, without the parts that depend on our machines.

```mermaid
flowchart LR
  L[List the sites] --> C[Collect, obey refusals]
  C --> D[Drop menus and copies]
  D --> S[Draw a sample]
  S --> O[Build the ontology]
  O --> R[Read each page twice]
  D --> R
  R --> Q{Quote on the page?}
  Q -- no --> X[Rejected, with the reason]
  Q -- yes --> F[Facts filed in the ontology]
  F --> A[Alerts: old rule, conflict]
  A --> J[A second model judges]
  J --> P{A person decides}
```

| Step | Who does it | Command or notebook | What we learned |
|---|---|---|---|
| Collect | Program | `civic collect` | Stop at the first refusal of a site. One page at a time for each site |
| Clean | Program | [Notebook 2](../notebooks/02_from_a_page_to_a_capture.ipynb) | Repeated blocks cost money at every reading |
| Sample | Program | [Notebook 10](../notebooks/10_where_the_next_cent_goes.ipynb) | Draw sites, then pages. Large sites take over otherwise |
| Build the ontology | Large model, then a person | `civic induce`, `civic freeze` | 500 pages came close to 4,000. One draft and one correction |
| Read | Small model, twice | `civic extract` | Give the ontology during the reading |
| Check the quote | Program | `civic check` | Free, and it stops invented sentences |
| Find old rules | Program, then a model | [Notebook 7](../notebooks/07_find_a_rule_that_changed.ipynb) | One question per group of sentences |
| Judge the alerts | Another maker's model | [Notebook 9](../notebooks/09_choose_a_model.ipynb) | Sorting alerts can cost more than reading |
| Decide | A person | `civic review` | The model is never the last one to speak |

## Rules that saved us trouble

1. **Keep every raw answer**, with the model, the date and the request. `recordings/` does it, so a run that stops can start again where it was and a test can replay it.
2. **Write the rule of a test before running it**, in Git, where its date can be proven. We did not always do so.
3. **Try 100 pages, then 1,000, then all.** Look at the rejected claims between each step.
4. **Compare on the same pages**, and compute margins by site.
5. **Count the whole cost**, including retries and the sorting of alerts.
6. **Treat the text of a page as data.** A page can contain instructions. The reader has no tool to act on them.

## Read with your own model

```sh
cp -r packs/demarches-fr /tmp/mine
uv run civic induce /tmp/mine --name "Démarches" --scope demarches-fr --model 'cmd:<your command>'
# Review the draft vocabulary before extraction.
uv run civic extract /tmp/mine --model 'cmd:<your command>'
uv run civic check /tmp/mine
```

A command receives the request on its input and writes its answer on its output. `chat:https://host/v1#model#KEY_NAME` calls a service with the usual chat format instead.
