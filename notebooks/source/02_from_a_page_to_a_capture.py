%% text
# 2. From a page to a capture

A capture is what a page said on a given day, with its address and its fingerprint. It is the raw material. If it is wrong, nothing after it can be right.

This notebook uses the official French guides published by Service Public (DILA, Open Licence 2.0), in [packs/demarches-fr](../packs/demarches-fr).
%%
from civic_ontology.folder import Folder

pack = Folder("../packs/demarches-fr")
register = pack.read("sources.json")
register["publisher"], register["licence"], len(register["sources"]), register["sources"][0]
%% text
`sources.json` says who publishes each source and what we may show. The tool applies it: a text we cannot share stays out of Git, and its quotes are never published.
%%
capture = pack.captures["F245"]
{k: v for k, v in capture.items() if k != "text"}
%% text
## The structure carries the meaning

Home help for older people. Read the two amounts below: each one is right for one household and wrong for the other. A reader that drops the lines in brackets makes both facts false.
%%
text = capture["text"]
start = text.index("### Condition de ressources")
print(text[start:start + 1450])
%% text
Two readers are included. [dila.py](../packs/demarches-fr/dila.py) reads the official export of the French state. The other one reads ordinary web pages, and `civic collect` uses it.
%%
from civic_ontology.collect import page

title, body = page("""<html><head><title>Town hall</title></head><body><nav>Menu</nav>
<main><h1>Opening hours</h1><h2>Summer</h2><p>From <b>8:30</b> to 17:00</p><h2>Winter</h2><p>From 9:00 to 16:00</p></main>
<footer>Legal notice</footer></body></html>""")
print(title, "\n---\n", body, sep="")
%% text
`civic collect` obeys `robots.txt`, waits at least five seconds between two pages of a site, and stops asking when a site refuses. A failed reading never replaces an earlier capture.

You already have a crawler? Let it write the same small JSON file. [SPEC.md](../SPEC.md#a-capture) gives the fields.
