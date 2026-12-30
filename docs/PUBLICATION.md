# Publication checklist

The public release is a toolkit and research artefact, not a bulk republication of the web.

## What to release

- Source code, specification, ontology schema, synthetic examples and reproducible research code, once their authorship and third-party rights are checked.
- Openly licensed source extracts with the original terms, publisher, source and update date; documented aggregate measurements for which publication rights are clear.
- Clearly labelled draft packs and working-paper results. A matching quotation is evidence of what a page says, not independent validation of a rule.

## What stays private

- Raw captures of sources without clear redistribution rights, non-public data, credentials, operational logs, personal data and sealed evaluation sets.
- Intermediate claims, facts with quotations, model recordings, notebook output and exports from non-redistributable sources. Do not rely on a filtered public build to make these Git-tracked artefacts safe.
- Named third-party errors pending the appropriate review and responsible disclosure.
- Unpublished research agendas, paper ideas and drafts, future experiment designs, planned evaluation protocols and internal research coordination. Publish only completed or explicitly approved research results and the necessary replication material, not prospective work. Review links, notebook markdown, execution output and history for accidental disclosure.

## Collection and processing

Prefer official exports and APIs. Read only permitted sources, respect access controls, refusals, machine-readable reservations and reasonable request rates. Check terms, copyright and database rights separately from permission to access. If pages contain personal data, assess the applicable legal basis, minimisation, retention and any transfer to model providers; remove irrelevant personal data. Indexing public facts is distinct from republishing their source text.

References: [DILA's open dataset](https://www.data.gouv.fr/datasets/fiches-pratiques-et-ressources-de-service-public-gouv-fr-particuliers), [Licence Ouverte 2.0](https://www.data.gouv.fr/pages/legal/licences/etalab-2-0), [EU text and data mining rules](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX%3A32019L0790), [CNIL on web scraping](https://www.cnil.fr/fr/focus-interet-legitime-collecte-par-moissonnage).

## Before switching a private repository to public

1. Inventory all reachable history, branches, tags, pull requests, issues, releases, Actions logs and artefacts; check for secrets, internal identifiers and personal data without disclosing any found values.
2. Review every source manifest against the files actually present, including recordings and notebook output. A `reuse: facts` or `reuse: none` declaration is not evidence that all derived files respect it.
3. Exercise capture, extraction, recording, review and publication using synthetic examples for all reuse modes; confirm no restricted intermediate artefact can enter the public release. Review all collectors, including external ones, independently.
4. Test the public checkout in an isolated environment; verify documentation, source attribution and test results. Check that experimental and model-dependent numbers are clearly labelled, denominators and scope match the published evidence, comparisons do not overstate validation, and no prospective research plan is exposed.
5. Approve an exact release commit and distribution scope. If any private history remains, prefer a clean public export over making the entire existing repository public. Do not delete or rewrite historical work without the maintainer's explicit approval.

A private-to-public visibility change can expose historical material, including GitHub Actions logs. See [GitHub's visibility documentation](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/managing-repository-settings/setting-repository-visibility).
