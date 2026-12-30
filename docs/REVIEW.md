# Review protocol

## Input contract

Supply a version and a dictionary mapping each relation name to its definition. A change to either invalidates the batch. Keep the envelope returned by prepare on the trusted side. It pins the vocabulary, source ID, authority scope and SHA-256 of the UTF-8 input text. The caller is responsible for binding that ID to the official URL, recording capture time, extraction model and revision, checking collection and processing rights and keeping the capture immutable. A hash cannot authenticate a publisher.

Provide one authority scope per batch. Do not mix jurisdictions or audiences. Use a stable document ID within a scope. Capture time records observation. It cannot establish when a decision took effect.

## Extraction and evidence

Provide a relation and a verbatim quote. An optional start position uses zero-based Unicode code points in the original text. End positions are exclusive. Preserve whitespace and line endings. Repeated quotes require a position. An optional quote_sha256 must match the exact quote. Unknown relations, mismatches and partial claims are rejected with input indexes. Never silently update a stale fingerprint.

A mention only records evidence for a relation on that page. A claim additionally provides subject and object as strings and optional conditions. Preserve alternative rules, exceptions and periods separately. Identical claims on one page share evidence. Matching terms on different pages do not establish that they refer to the same entity.

Warnings are hints for the reviewer: a clock value or a number of the object missing from the passage, or a passage that appears several times in the page. The time_not_in_quote warning flags explicit clock values in the object missing from the quoted passage. It handles common 24-hour forms such as 9h and 09:00. It cannot evaluate negation, time zones, holiday schedules or attachment to the right counter. A reviewer must check meaning even when every anchor matches.

## Change and publication

Compare complete captures under one schema. A change in the text of a claim can create a removal and an addition. A missing observation can reflect a model omission. Record extraction failures separately, and never interpret empty or partial output as revocation. A diff marked incomplete includes rejected rows. The caller must also check completeness of upstream extraction.

All outputs stay in review. Before downstream use, verify authority, scope, validity dates, contradictions, exact meaning, personal data and permitted uses. Store approvals separately, bound to capture and schema fingerprints. A new capture requires review. This tool cannot update a site or submit a public service request.

## Evaluation

Measure mention coverage and claim accuracy separately. Sample unseen pages, including pages with no detected relation. Have reviewers label the correct subject, value, conditions, validity and evidence. Compare manual review time, precision, recall and critical errors against a rules-only baseline on the same pages. Report extraction latency separately from replay latency. An exact quotation rate alone cannot measure truth.
