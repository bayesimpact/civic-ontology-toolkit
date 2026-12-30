---
civic_ontology: 1
name: Services of Valombre
scope: valombre-services
version: 1
language: en
every: 90
---

# Services of Valombre

An invented town that says everything the European vocabulary asks for. It shows that `civic rdf` can produce a graph that passes the official check, and `tools/check_cpsv_ap.py` breaks it on purpose to show that the check sees errors.

## Types

| Type | Meaning |
|---|---|
| procedure | What a resident asks the town for |
| office | An identified public body |
| area | A territory |
| act | A published rule |
| online_service | A website where the request can be made |
| desk | A place that receives the public |

## Properties

| Property | Label | Meaning | On | Values |
|---|---|---|---|---|
| purpose | purpose | What the procedure is for | procedure | one |
| fee | fee | What the person pays | procedure | many |
| deadline | deadline | Time left to the person | procedure | many |
| condition | condition to meet | What the person must fulfil | procedure | many |
| contact | contact | How to ask a question | procedure | many |
| opening | opening hours | When the desk is open | desk | many |
| about | about | What the thing is | office, area, act, online_service | one |
| tip | tip | Advice, never an obligation | procedure | many |

## Relations

| Relation | Label | Inverse | Meaning | On | To |
|---|---|---|---|---|---|
| handled_by | handled by | handles | The body responsible for the procedure | procedure | office |
| covers | covers | covered_by | The territory of a body or a procedure | office, procedure | area |
| needs | needs | needed_for | A paper to bring | procedure | |
| gives | gives | given_by | What the person gets | procedure | |
| based_on | based on | founds | The rule behind the procedure | procedure | act |
| made_with | made with | serves | Where the request is made | procedure | online_service, desk |
| before | comes before | after | A procedure to finish first | procedure | procedure |
