# Data and rights

The MIT License covers the code. Each dataset keeps its own terms. A publisher permitting automated reading is not necessarily granting permission to redistribute the source or a derived database. Verify the licence, source, applicable terms and date; record what can be reproduced and what must remain private. See [the publication checklist](docs/PUBLICATION.md).

| Data | Where | Made by | Terms |
|---|---|---|---|
| Invented country: 198 pages with planted errors | [examples/invented-country](examples/invented-country) | Bayes Impact, by a script | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). Reuse it without asking |
| Invented town and synthetic captures | [examples/valombre](examples/valombre), [examples/captures](examples/captures) | Bayes Impact | MIT, like the code |
| Fictional public services for RDF | [Valombre services](examples/valombre-services) | Bayes Impact | MIT, like the code. Source declarations are fictional. |
| 12 official French guides | [packs/demarches-fr/captures](packs/demarches-fr/captures) | Service-Public.gouv.fr / DILA, export of 30 December 2026 | [Licence Ouverte 2.0](https://www.etalab.gouv.fr/licence-ouverte-open-licence/). See [file, URL, date and update instructions](packs/demarches-fr/README.md) |
| Measures: comparisons and label counts | [notebooks/data](notebooks/data) | Bayes Impact | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |

## Start with more open pages

- [Service-Public.gouv.fr guides](https://www.data.gouv.fr/datasets/fiches-pratiques-et-ressources-de-service-public-gouv-fr-particuliers), every guide for individuals, under the Licence Ouverte 2.0. [dila.py](packs/demarches-fr/dila.py) reads this export.
- [GOV.UK content API](https://content-api.publishing.service.gov.uk/), under the Open Government Licence v3.0 except where stated otherwise.

## What we leave out

- **The text of other public websites.** Being able to read a page gives no right to publish a copy. We share counts, and the code to collect the pages yourself.
- **Names of websites with an error.** Their teams should hear it from us first.
- **Personal data.** The purpose is to describe public services and rules, not people. Public pages may nonetheless contain personal data. Minimise collection, exclude irrelevant personal and sensitive data, and check any artefact before publication.
- **Test sets kept sealed** for a final exam. They would measure nothing once published.

If you hold rights on something here and disagree with its use, open an issue or [write to us](https://www.bayesimpact.org/contact/).

## Intermediate artefacts

The collector stores non-text-licensed captures under `local/`, and public builds filter quotes by source rights. These safeguards do not alone clear Git-tracked claims, facts, model recordings, notebook outputs, historical commits, or other branches. Until those boundaries are verified, keep such artefacts private; publish only authorised examples and reviewed aggregate measurements.
