# Civic Ontology

**Bayes Impact** · Document de travail v0.4 · Décembre 2026 · [Code MIT](LICENSE)

**Français** · [English](README.md)

[Document de travail](https://www.bayesimpact.org/documents/civic-ontology-preprint.fr.pdf) · [Méthode](https://www.bayesimpact.org/documents/civic-ontology-white-paper.fr.pdf) · [Fronts de Pareto](#fronts-de-pareto) · [Prise en main](#prise-en-main)

**Une boîte à outils open source pour tenir l’information publique à jour comme du code source.**

Une mairie avance sa fermeture à 16 h. La page des passeports est à jour, mais le dernier ticket est toujours annoncé à 16 h 30. Civic Ontology relie chaque règle à sa source et signale les pages à revoir.

**715 379 pages examinées en France.** Les modèles ont lu 56 048 pages en entier et proposé 548 774 faits candidats, chacun rattaché à une phrase source. Leur exactitude reste à vérifier.

![La quatrième tranche de 10 000 pages apporte encore 62 932 nouveaux intitulés, contre 73 190 dans la première.](docs/images/labels-fr.svg)

*Un même service peut avoir plusieurs noms. La quatrième tranche apporte encore 62 932 intitulés nouveaux, dont certains ne diffèrent que par l’orthographe.*

## Inventaire du 28 décembre 2026

Le [document de travail](https://www.bayesimpact.org/documents/civic-ontology-preprint.fr.pdf) et le [livre blanc méthodologique](https://www.bayesimpact.org/documents/civic-ontology-white-paper.fr.pdf) présentent les travaux de décembre 2026. Les [données agrégées](notebooks/data/README.md) permettent de retracer les figures 3b et 6. Les figures 4 et 5 sont reproduites directement depuis le PDF. Voir aussi [Civic Ontology](https://www.bayesimpact.org/fr/research/civic-ontology/) et [Data Points](https://github.com/bayesimpact/datapoints).

| | France | Europe |
|---|---|---|
| Sites publics | 17 489 avec des pages collectées | 26 159 recensés dans sept pays |
| Pages où l'on cherche d'anciennes règles | 715 379 | 27 049 premières pages collectées |
| Pages lues en entier par un modèle | 56 048 | Non renseigné |
| Faits candidats relevés avec leur phrase source | 548 774 | Non renseigné |
| Ontologie | 42 types, 180 propriétés, 39 relations | Essayée sur 200 pages britanniques |

*Au 28 décembre 2026. Certains sites refusent d'être lus par un programme et nous les laissons de côté. Il s’agit de volumes de la chaîne de traitement, pas de faits validés indépendamment. Le corpus sous-jacent n’est pas diffusé ici : le texte des pages appartient à ses éditeurs.*

Le [relevé européen du 29 décembre](https://www.bayesimpact.org/fr/research/civic-ontology/#reach) porte le total à **30 852 premières pages collectées**. Les benchmarks ci-dessous conservent les échantillons du document de travail.

## Fronts de Pareto

### Quel modèle pour quelle tâche ?

Les [figures 4 et 5](https://www.bayesimpact.org/documents/civic-ontology-preprint.fr.pdf#page=3) comparent les coûts et les scores par tâche. Les scores mesurent un accord avec une référence construite par des modèles. Certains juges participent aussi au classement. Le [notebook 9](notebooks/09_choose_a_model.ipynb) illustre la méthode avec des valeurs fictives.

Le **front de Pareto** relie les meilleures options observées pour chaque budget. En allant vers la droite, le coût augmente sur une échelle logarithmique. Plus le point est haut, meilleur est le score. Les axes verticaux sont tronqués.

![Extraction sur 830 pages et construction de dix ontologies par modèle. Le score de construction combine couverture et exactitude sur 600 paires, selon une formule définie après les premiers résultats.](docs/images/pareto-4-fr.png)

![Classement de 600 faits et vérification de 300 alertes. Coût par opération en centimes de dollar au 26 décembre 2026.](docs/images/pareto-5-fr.png)

## Onze comparaisons

**Que rapporte une deuxième lecture ?** Sur 500 pages, une deuxième lecture par le même modèle augmente de **2,8 points** la part des faits candidats retrouvés dans la référence (intervalle à 95 % de +2,2 à +3,5). Cette référence a été construite par des modèles. L’exactitude des faits reste à vérifier par des personnes.

![Onze comparaisons exploratoires avec intervalles à 95 %. Six excluent zéro, cinq l’incluent.](docs/images/experiments-fr.svg)

Sur les tâches mesurées, une deuxième lecture trouve davantage de faits candidats par rapport à la référence construite par les modèles que l’auto-vérification. Donner l’ontologie pendant la lecture augmente aussi la couverture mesurée. Fusionner dix brouillons la réduit. Six intervalles sur onze excluent zéro, sans correction pour comparaisons multiples. Cela ne démontre pas l’exactitude des faits supplémentaires sans validation indépendante. [Notebook 10](notebooks/10_where_the_next_cent_goes.ipynb)

### Quand s'arrêter de lire ?

L’expérience sur le schéma compare un brouillon tiré de 500 pages à un autre tiré de 4 000 : écart mesuré de −1,2 point de couverture (intervalle à 95 % : −3,7 à +0,9), sans démonstration d’équivalence. [Notebook 11](notebooks/11_when_to_stop_reading.ipynb)

### Comment trouver une règle qui a changé, sans liste des règles ?

On groupe les phrases identiques à un nombre près, on cherche pourquoi les nombres diffèrent, puis la loi tranche. La majorité peut se tromper. Le [notebook 7](notebooks/07_find_a_rule_that_changed.ipynb) le montre sur un pays inventé où nous avons placé les erreurs.

## Limites de l’étude

- **Des modèles ont écrit la référence** qui sert à noter les autres. Deux des juges, Claude Opus 5.6 et GPT-6.3 Astra, sont aussi candidats.
- **Nous ne donnons aucun taux d'erreur pour les sites français.** Des personnes doivent d'abord lire un échantillon.
- **C'est surtout un pays et une langue.** L'essai britannique est petit et n'a pas été relu.
- **Certains choix ont été faits après avoir vu les résultats.** Voir le livre blanc méthodologique.
- Google.org finance Bayes Impact, et des modèles de Google font partie de la comparaison.

## Ce que fait Civic Ontology

- Écrire une règle une seule fois dans un fichier Markdown, avec sa source, sa date et ses conditions.
- Repérer les pages qui la citent et les informations à revoir quand elle change.
- Publier des pages, des tableaux et du JSON ou donner à un assistant accès aux faits publiables avec `civic serve mon-dossier --public`.

![Une déclaration de naissance dans l'ontologie. La règle est écrite une fois et chaque cas particulier garde sa place.](docs/images/birth-graph-fr.png)

## Prise en main

Avec Python 3.11 ou plus récent et [uv](https://docs.astral.sh/uv/), essayez de modifier les horaires de Valombre, une ville fictive. Aucune clé d’API nécessaire.

```sh
git clone https://github.com/bayesimpact/civic-ontology-toolkit
cd civic-ontology-toolkit
town=$(mktemp -d)
cp -R examples/valombre/. "$town/"
uv run --locked civic sync "$town"
uv run --locked civic set "$town" 'place/town-hall#hours' '9:00 to 16:00'
```

La commande signale la [page des passeports](examples/valombre/pages/passport.md) à reconstruire et [l’heure du dernier ticket](examples/valombre/facts/registry.md) à vérifier. Le fichier d’origine reste intact.

## De la source à la publication

[Voir le schéma complet de l’extraction et de la revue humaine (figure 2, PDF)](https://www.bayesimpact.org/documents/civic-ontology-preprint.fr.pdf#page=2)

Un modèle peut proposer une information. Le logiciel vérifie que l’extrait cité existe. Une personne décide si la règle et ses conditions ont été bien comprises. La publication exclut les brouillons par défaut.

| Commande | Rôle |
|---|---|
| `civic collect` | Lire les sources déclarées |
| `civic extract` | Proposer des faits à partir des extraits |
| `civic review` | Examiner les propositions |
| `civic check` | Repérer les contradictions et les dates à vérifier |
| `civic build` | Générer les fichiers à publier |
| `civic rdf` | Exporter en Turtle et JSON-LD avec une correspondance CPSV-AP facultative |

Consultez la [spécification](SPEC.md), les [recettes](recipes) et les [onze notebooks](notebooks). Le [premier exemple](notebooks/01_a_fact_is_a_line_of_code.ipynb) reprend Valombre. Le [lecteur XML](packs/demarches-fr) utilise douze fiches de Service-Public.gouv.fr / DILA.

## RDF et services publics européens

[Comparer trois démarches en JSON et en RDF/Turtle](https://www.bayesimpact.org/fr/research/civic-ontology/#formats). Les trois exemples RDF ont passé les contrôles SHACL publiés pour **CPSV-AP 3.2.0**, le profil d’application européen des services publics. PROV conserve les passages cités. [Exporter et valider deux services fictifs](docs/RDF.md) avec les règles SHACL officielles.

```sh
uv run civic rdf examples/valombre-services /tmp/valombre-rdf --day 2026-12-30
```

[Extraire les éléments du service](docs/RDF.md#collect-evidence-during-extraction) avec `civic extract town --cpsv`. Le même appel recherche la finalité, l’autorité publique responsable et son ressort territorial.

### Qui reçoit et qui décide ?

Le RDF permet à deux annuaires de relier une démarche au même organisme et au même territoire. Un dossier peut être déposé en mairie et instruit par une intercommunalité. La décision demande une preuve distincte. Un fichier peut passer les contrôles de structure avec la mauvaise mairie.

**Essai exploratoire du 31 décembre 2026**, distinct du document de travail. Sur 5 881 entrées, nous estimons à 4 281 le nombre de couples démarche-commune à examiner. Les 820 simulations exportées dans 698 communes passent les contrôles SHACL. Un contrôle séparé a détecté les 1 640 permutations volontaires de commune ou d’autorité.

Nous avons retrouvé les neuf guichets choisis parce que leur nom figurait dans le passage. Sur les 811 autres dossiers, nous avons retrouvé la règle territoriale dans 722 cas (89,0 %). Les 89 restants n’ont pas pu être relus. Cette mesure ne permet pas d’estimer la proportion d’autorités correctement identifiées.

[Comparer les quatre familles de démarches](https://www.bayesimpact.org/fr/research/civic-ontology/#cpsv) · [Méthode et résultats détaillés](docs/RDF.md#french-pilot-31-december-2026)

### Recherche et contributions

Comment distinguer une preuve locale d’une règle nationale reprise sur un site communal ? [Proposez un cas fictif](CONTRIBUTING.md) avec deux organismes, une délégation expirée et les liens attendus ou à rejeter. Précisez qui reçoit, qui instruit et qui décide.

## Une source commune pour les agents

Une fois la correction validée dans la source commune, chaque agent qui la consulte peut appliquer la règle à jour. Paul Duan décrit ce principe dans son [guide de l’organisation agentique](https://github.com/pyduan/agentic-organization).

## À propos de Bayes Impact

[Bayes Impact](https://www.bayesimpact.org/fr/) est une association technologique qui construit de l’IA pour les personnes qui ont besoin d’aide et celles qui les accompagnent. [Bayes Platform](https://www.bayesimpact.org/fr/platform/) aide les institutions publiques et les associations à construire leurs propres assistants.

## Contribuer

Pour signaler une erreur, indiquez la source, la date et la condition concernée. Utilisez des exemples fictifs dans les tests. Consultez le [guide de contribution](CONTRIBUTING.md) et les [consignes de sécurité](SECURITY.md).

## Licence

Le code est sous [licence MIT](LICENSE). Chaque source conserve ses [conditions de réutilisation](DATA.md). Vérifiez les droits avant de diffuser des extraits ou des réponses de modèles.

## Citation et crédits

Bayes Impact développe et publie Civic Ontology. Citez [le logiciel](CITATION.cff), la publication utilisée et les sources d’origine.

Claude et Codex ont contribué au développement et à la recherche. Bayes Impact assume la responsabilité des travaux publiés.

*[Read in English](README.md)*
