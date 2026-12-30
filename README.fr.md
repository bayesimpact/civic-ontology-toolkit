# Civic Ontology

![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)

[English version](README.md)

[Bayes Impact](https://www.bayesimpact.org) est une ONG de la tech. Nous créons des services numériques d'intérêt général, comme [ServicePublic.ai](https://servicepublic.ai), qui aide à faire ses démarches. Pour répondre juste, ces services ont besoin d'une information publique à jour. **Civic Ontology est notre façon d'y travailler :** chaque règle s'écrit une fois, avec sa source et sa date, et tout ce qui la cite suit quand elle change.

**L'information publique mérite le même soin que le code source.** Un horaire, un délai ou une liste de pièces s'écrit une seule fois, avec sa source et sa date. Son historique se lit. Un test échoue quand elle vieillit. Chacun peut voir d'où elle vient et proposer une correction.

## À propos de Bayes Impact

Civic Ontology fait partie de la [recherche de Bayes Impact](https://www.bayesimpact.org/fr/research/#civic-ontology), aux côtés de la [Bayes Platform open source](https://github.com/bayesimpact/bayes-platform).

## La recherche en bref

*Document de travail, décembre 2026. Personne n'a encore relu les faits à grande échelle et les résultats ci-dessous évolueront.*

Depuis novembre 2016, le délai général de déclaration d’une naissance en France est passé de trois à cinq jours ([fiche officielle et exceptions](https://www.service-public.gouv.fr/particuliers/vosdroits/F961)). La loi a changé une fois, mais il a fallu corriger une par une toutes les pages qui l'avaient recopiée. Une page oubliée trompe un parent, et un assistant IA qui la lit répète l'erreur.

Les logiciels ont réglé ce problème depuis longtemps : une valeur s'écrit une fois et tout ce qui l'utilise y renvoie. Nous cherchons comment faire de même pour l'information publique d'un pays entier.

![Une déclaration de naissance dans l'ontologie. La règle est écrite une fois et chaque cas particulier garde sa place.](docs/images/birth-graph-fr.png)


| | France | Europe |
|---|---|---|
| Sites publics | 17 489 avec des pages collectées | 26 159 recensés dans sept pays |
| Pages où l'on cherche d'anciennes règles | 715 379 | 27 049 premières pages collectées |
| Pages lues en entier par un modèle | 56 048 | Non renseigné |
| Faits candidats relevés avec leur phrase source | 548 774 | Non renseigné |
| Ontologie | 42 types, 180 propriétés, 39 relations | Essayée sur 200 pages britanniques |

*Au 28 décembre 2026. Certains sites refusent d'être lus par un programme et nous les laissons de côté. Il s’agit de volumes de la chaîne de traitement, pas de faits validés indépendamment. Le corpus sous-jacent n’est pas diffusé ici : le texte des pages appartient à ses éditeurs.*

### 1. Quel modèle pour quelle tâche ?

Les [figures 4 et 5](https://www.bayesimpact.org/documents/civic-ontology-preprint.en.pdf) comparent les coûts et les scores par tâche. Les scores mesurent un accord avec une référence construite par des modèles. Certains juges participent aussi au classement. Le [notebook 9](notebooks/09_choose_a_model.ipynb) illustre la méthode avec des valeurs fictives.

### 2. Où mettre le centime suivant ?

![Onze comparaisons exploratoires avec intervalles à 95 %. Six excluent zéro, cinq l’incluent.](docs/images/experiments-fr.svg)

Sur les tâches mesurées, une deuxième lecture trouve davantage de faits candidats par rapport à la référence construite par les modèles que l’auto-vérification. Donner l’ontologie pendant la lecture augmente aussi la couverture mesurée ; fusionner dix brouillons la réduit. Six intervalles sur onze excluent zéro, sans correction pour comparaisons multiples. Cela ne démontre pas l’exactitude des faits supplémentaires sans validation indépendante. [Notebook 10](notebooks/10_where_the_next_cent_goes.ipynb)

### 3. Quand s'arrêter de lire ?


La quatrième tranche de 10 000 pages apporte encore 62 932 nouveaux intitulés, 14 % de moins que la première. L’expérience sur le schéma compare un brouillon tiré de 500 pages à un autre tiré de 4 000 : écart mesuré de −1,2 point de couverture (intervalle à 95 % : −3,7 à +0,9), sans démonstration d’équivalence. [Notebook 11](notebooks/11_when_to_stop_reading.ipynb)

### 4. Comment trouver une règle qui a changé, sans liste des règles ?

On groupe les phrases identiques à un nombre près, on cherche pourquoi les nombres diffèrent, puis la loi tranche. La majorité peut se tromper. Le [notebook 7](notebooks/07_find_a_rule_that_changed.ipynb) le montre sur un pays inventé où nous avons placé les erreurs.

### À garder en tête

- **Des modèles ont écrit la référence** qui sert à noter les autres. Deux des juges, Claude Opus 5.6 et GPT-6.3 Astra, sont aussi candidats.
- **Nous ne donnons aucun taux d'erreur pour les sites français.** Des personnes doivent d'abord lire un échantillon.
- **C'est surtout un pays et une langue.** L'essai britannique est petit et n'a pas été relu.
- **Certains choix ont été faits après avoir vu les résultats.** Voir le livre blanc méthodologique.
- Google.org finance Bayes Impact, et des modèles de Google font partie de la comparaison.

Travaux proches : [CPSV-AP](https://github.com/SEMICeu/CPSV-AP), le vocabulaire européen des services publics, [Catala](https://arxiv.org/abs/2103.03198), un langage pour écrire la loi en code, et [ArCo](https://arxiv.org/abs/1905.02840), un graphe ouvert du patrimoine italien.

Pour citer ce travail : Bayes Impact (2026). *Civic Ontology : l'information publique traitée comme du code source.* Document de travail.

## L'outil

Civic Ontology est une méthode, un petit outil et des ontologies prêtes à l'emploi. Il transforme des pages web en faits qui gardent leur preuve et leurs conditions, puis il les maintient en vie.

| Dans un logiciel | Dans l'information publique | Ici |
|---|---|---|
| Une constante, déclarée une fois | Un fait, tenu une fois | Une ligne d'un fichier Markdown |
| Un import | Une page qui affiche le fait | `{{lieu/mairie#horaires}}` |
| Un type | Le vocabulaire commun | `ONTOLOGY.md` |
| Un test | Le fait est-il fidèle à sa source ? En contredit-il un autre ? | `civic check` |
| Un commit | Qui a changé la règle, quand et pourquoi | `civic history` |
| Une pull request | Une correction, proposée par n'importe qui | Une pull request |
| Une compilation | Des pages, des tableaux, des données, des réponses pour les assistants | `civic build`, `civic serve` |

## Léger par choix

**Git est la base de données.** Tout est en Markdown ou en JSON, lisible et modifiable sans l'outil. Il n'y a ni serveur, ni compte, ni dépendance : Python 3.11 suffit.

**Il s'adapte à votre stack.** N'importe quel robot de collecte peut écrire les captures. N'importe quel modèle peut répondre : une commande, une adresse, l'agent de code que vous utilisez déjà, ou aucun si vous écrivez les faits à la main. N'importe quel site ou assistant peut lire le résultat, en Markdown, en JSON, dans un composant web ou par MCP.

**Vous pouvez partir.** Sans l'outil, vos faits restent là, lisibles, avec leurs sources.

## Essayer

```sh
git clone https://github.com/bayesimpact/civic-ontology-toolkit && cd civic-ontology-toolkit
cp -r examples/valombre /tmp/town && uv run civic sync /tmp/town
uv run civic set /tmp/town 'place/town-hall#hours' '9:00 to 16:00'
```

La page suit toute seule. L'heure du dernier ticket attend une personne, car aucun outil ne peut savoir si elle tient encore.

## Les pièces mouvantes

| Étape | Commande | Résultat | Qui décide |
|---|---|---|---|
| Collecter les pages | `civic collect` | `captures/` | Les règles de l'éditeur |
| Induire un vocabulaire | `civic induce` | un brouillon d'`ONTOLOGY.md` | Une personne valide avec `civic freeze` |
| Extraire des affirmations | `civic extract` | `claims/`, chacune avec son extrait | Le code rejette ce que la page ne dit pas |
| Relire | `civic review` | `reviews.jsonl` | Une personne |
| Tenir | `civic hold` | `facts/` | |
| Vérifier | `civic check` | des états et des doutes | Une personne tranche chaque doute |
| Rafraîchir | `civic refresh` | de nouvelles dates, des faits à comparer | Une personne, seulement si l'extrait a disparu |
| Relancer | `civic regenerate` | une comparaison, rien n'est écrit | Une personne |
| Publier | `civic build`, `civic serve` | pages, tableaux, `civic.json`, MCP | Les brouillons sont retenus |

Chaque étape lit et écrit des fichiers. On peut donc entrer par n'importe laquelle. Une mairie qui connaît ses horaires commence à `facts/`. Une équipe qui a déjà son robot commence à `captures/`. [SPEC.md](SPEC.md) décrit chaque fichier (en anglais).

## Apprendre pas à pas

Les graphiques utilisent les [mesures agrégées](notebooks/data/README.md) des [publications](https://www.bayesimpact.org/research/#publications). Les scores mesurent un accord avec une référence construite par des modèles, dont certains participent au classement. Les exemples 4 et 8 sont fictifs. Onze notebooks tournent sans clé ni accès privé. Ils sont en anglais.

| | Notebook | Données |
|---|---|---|
| **La méthode** | 1. [Un fait est une ligne de code](notebooks/01_a_fact_is_a_line_of_code.ipynb) | Ville inventée |
|  | 2. [D'une page à une capture](notebooks/02_from_a_page_to_a_capture.ipynb) | Fiches officielles |
|  | 3. [Induire un vocabulaire](notebooks/03_induce_a_vocabulary.ipynb) | Fiches officielles |
|  | 4. [Extraire, contrôler, relire](notebooks/04_extract_check_review.ipynb) | Ville inventée |
|  | 5. [Garder les faits en vie](notebooks/05_keep_it_alive.ipynb) | Ville inventée |
|  | 6. [Construire une vue publique](notebooks/06_use_it_and_measure.ipynb) | Ville inventée |
|  | 7. [Trouver une règle qui a changé](notebooks/07_find_a_rule_that_changed.ipynb) | Pays inventé |
| **La recherche** | 8. [Lire deux fois](notebooks/08_read_twice.ipynb) | Ville inventée |
|  | 9. [Choisir un modèle par tâche](notebooks/09_choose_a_model.ipynb) | Données fictives |
|  | 10. [Où va le centime suivant](notebooks/10_where_the_next_cent_goes.ipynb) | Nos mesures |
|  | 11. [Quand s'arrêter de lire](notebooks/11_when_to_stop_reading.ipynb) | Nos mesures |

[DATA.md](DATA.md) dit d'où vient chaque jeu de données et ce qu'on peut en faire. [docs/PIPELINE.md](docs/PIPELINE.md) explique comment lancer la chaîne sur beaucoup de pages. Quatre [recettes](recipes) prennent le relais : nouveau sujet, fraîcheur, cohérence, régénération.

**Votre agent peut le faire.** Ouvrez ce dépôt avec un agent de code et demandez-lui une ontologie sur votre sujet. [AGENTS.md](AGENTS.md) lui donne la méthode, ses limites et les décisions qu'il doit vous laisser.

## Sources

[Douze fiches de la DILA](packs/demarches-fr) illustrent la lecture XML. [Les mesures publiées](notebooks/data/README.md) sont documentées séparément.

## Limites

- L'outil dit d'où vient un fait et depuis quand. Il ne dit jamais qu'il est vrai.
- Un extrait prouve que les mots sont dans la page. Une personne doit dire s'ils ont été bien compris.
- Il décrit des services, des lieux, des documents et des règles. Il ne doit jamais servir à classer des personnes ou leur situation.
- La licence MIT couvre l'outil. L'information garde les droits de son éditeur, et `sources.json` note ce que chacun autorise.

## Citation et crédits

Civic Ontology est développé par Bayes Impact. Claude et Codex assistent les travaux de développement et de recherche ; Bayes Impact assume la responsabilité des travaux publiés. Voir [CITATION.cff](CITATION.cff).

## Licence et droits des données

Le code est sous [licence MIT](LICENSE). [DATA.md](DATA.md) distingue les exemples réutilisables, les résultats agrégés et les droits des sources. Ouvrir le code ne donne pas le droit de redistribuer toutes les pages lues, ni les sorties intermédiaires des modèles. Voir la [liste de vérification avant publication](docs/PUBLICATION.md).
