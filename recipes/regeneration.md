# Run again without losing the work of reviewers

A new model, a better prompt or a new vocabulary should be compared before it is adopted.

```sh
civic regenerate town --model cmd:"claude -p"                 # another run, nothing is written
civic regenerate town --model … --run 2                       # same questions again, to see how stable the model is
civic regenerate town --model … --schema ONTOLOGY.draft.md    # what a new vocabulary would give
```

The result counts the claims that are the same, reworded, changed, gone, new and rejected. Three lists deserve attention:

- **changed**: same passage, other value. Read the quote.
- **came back after a rejection**: the model repeats a known mistake. The definition is probably unclear.
- **unknown terms**: what the model wanted to say and could not. Three occurrences on different pages are a good reason to propose a term.

## What is never lost

Decisions are attached to what a claim says, not to a run. An accepted claim that comes back identical keeps its decision. A fact keeps its name and every edit made by hand. `civic hold` only adds.

## What "learning" means here

No model is trained. Three things accumulate in files, where anyone can read them:

1. The reasons of past corrections, given as examples to the next extraction.
2. The questions in `questions.tsv`, which become a test.
3. The vocabulary, which moves by small versions that a person approves.

## Changing the vocabulary

`civic induce town` on an existing ontology writes `ONTOLOGY.draft.md` and asks for the smallest useful change. Try it with `--schema`. If the score and the comparison are better, replace `ONTOLOGY.md`, raise `version`, freeze, extract and commit all of it together. Renaming a term breaks the names that others cite, so prefer adding.
