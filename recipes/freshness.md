# Keep facts up to date

Five questions, five commands. None needs a model until a page has really changed.

| Question | Command |
|---|---|
| What should be read again today? | `civic plan town` |
| What do the pages say now? | `civic collect town` |
| Which facts still stand? | `civic refresh town` |
| What does a change reach? | `civic sync town` |
| What starts or ends soon? | `civic turns town --within 30` |

`refresh` looks for the quote of each fact in the new text. When it is still there, the reading date moves. When it is gone, the fact becomes `differs` and someone compares. The page is listed for extraction only then.

A person closes the question in one of three ways:

- The rule changed: `civic set town '<fact>' '<new value>' --source <page>`. Facts made from it and pages that show it follow. Facts that depend on it are marked for review.
- Only the wording changed: `civic confirm town '<fact>'`.
- The rule is gone: delete the row. The history keeps it.

A rule can be decided weeks before it applies. Keep both values. The one of today gets its last day in Applies until, the next one its first day in Applies from. On that day the first becomes `ended` by itself, and the second becomes `due` unless someone read its source on the eve. `civic check` lists the pages that still show a value that has ended. When older cases keep the old rule, such as a request filed before the change, say so in the condition and leave Applies until empty.

A public database of law may call a text in force before its rule applies. Read the sentence first: "applies from", "requests filed from". The date in the database comes last.

Give each type its own rhythm in `ONTOLOGY.md`. Opening hours change more often than a legal age. `never` is for archives.

**In a scheduled job.** Run `collect`, `refresh`, `check`, then open a pull request with the difference. The reviewer reads values and quotes side by side. `check` exits with 1 when files are broken. Do not let the job merge by itself.

**Limits.** An unchanged quote does not prove that the rule is still in force, only that the page still says it. A change elsewhere on the page can alter the meaning of a sentence that did not move.
