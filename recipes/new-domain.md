# Start on a new subject

You need a few pages and someone who knows the subject. Count on reading every definition once with that person.

1. **Declare the sources.** Create the folder and its `sources.json`. For each page, say what its publisher allows: `text`, `facts` or `none`. When in doubt, write `facts`.
2. **Collect.** `civic collect town` reads the pages one by one, obeys `robots.txt` and stops when a site refuses. For a PDF, an export or an API, write a short reader that saves captures: [dila.py](../packs/demarches-fr/dila.py) is an example of a hundred lines.
3. **Look at the text.** Open two captures. A lost heading or a table without its columns costs more later than any prompt. The condition of a value is often in a heading.
4. **Induce on a part only.** Choose 5 to 10 varied pages and keep others aside: `civic induce town page-1 page-2 … --name … --scope …`. The pages kept aside will tell you whether the vocabulary holds outside the pages it was made from.
5. **Cut.** Remove what a single page needed. Merge the terms you have to explain to tell apart. Add the `## Views` your readers expect. Then the person who knows the subject runs `civic freeze town --by <role>`.
6. **Extract, hold as drafts, check.** `civic extract`, `civic hold --drafts`, `civic check`.
7. **Review a sample first.** Take the facts flagged by `civic check`, then twenty at random. If the same mistake comes back three times, fix the definition and extract again. It is cheaper than correcting facts one by one.
8. **Write ten questions** with their answer in `questions.tsv`, without looking at the facts. `civic score` will tell you whether a later change helps.

To start from an existing pack, copy its `ONTOLOGY.md` and go to step 6. Rejected claims with the reason `unknown_relation` show what the vocabulary lacks.
