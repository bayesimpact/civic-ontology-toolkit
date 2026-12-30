%% text
# 3. Induce a vocabulary

Inspect a prompt for the official guides. This exercise runs offline and stops before calling a model. Review any proposed terms before adopting them.
%%
from civic_ontology import induce
from civic_ontology.folder import Folder
pack = Folder("../packs/demarches-fr")
prompt = induce.request(list(pack.captures.values())[:3])
print(prompt["instructions"])
