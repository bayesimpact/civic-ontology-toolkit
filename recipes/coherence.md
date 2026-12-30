# Find contradictions and doubtful facts

`civic check town` first reports broken files, then the state of each fact, then seven kinds of doubt. A doubt is a question. The tool never settles it.

| Doubt | What to do |
|---|---|
| Several numbers in the proof | The most useful one. Check that the condition says which number applies. Often a condition is missing |
| Two values under the same condition | Read both pages. Either a condition is missing or one page is out of date |
| A number missing from its proof | The model rounded, added up or invented. Correct or reject |
| The same thing under two names | Keep one entity, move the rows, and add the relation |
| A property on an unexpected type | Fix the type of the entity or widen the definition |
| A name the vocabulary does not declare | Rename it, or propose the term |
| No source | Find the page or remove the fact |

Between levels, `civic check town --parent nation/civic.json` refuses a fact held twice, and `civic gather` lists the values that several levels hold separately. In pages, `civic copies town` finds the values typed by hand instead of cited.

Every correction goes through `civic review` with a reason. The reason is reused in the next extraction, so write the rule and not only the right value: "48 hours is for a couple" teaches more than "wrong".

To check dates, closing deadlines and broken links across many captures, see [monitoring](../docs/MONITORING.md).
