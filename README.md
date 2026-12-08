# Reconnaissance d’entités géographiques dans des instructions nautiques

Projet individuel de NLP réalisé par [Me-K](https://github.com/Me-K). Le TP2 s’appuie sur le Défi TextMine 2024, proposé par l’IGN et le Shom. Le corpus contient des extraits d’*Instructions nautiques*. Le projet entraîne un CRF (champ aléatoire conditionnel) pour attribuer une étiquette à chaque unité de texte, en tenant compte des mots voisins. [Présentation du défi](https://textmine.cnrs.fr/defi-textmine24/)

## Contexte du TP

L’énoncé du TP2 et le rapport de cours *Reconnaissance d’entités géographiques dans un corpus d’instructions nautiques* servent de point de départ. Le TP porte sur les entités nommées et non nommées. Les annotations se chevauchent parfois. Un terme générique peut faire partie d’une désignation géographique et celle-ci peut contenir un nom propre. Le modèle traite chaque combinaison du CSV comme une classe distincte.

| Étiquette du CSV d’entraînement | Interprétation |
|---|---|
| `aucun` | Unité sans étiquette géographique |
| `geogFeat` | Terme commun désignant un type d’objet géographique |
| `geogName` | Élément d’une désignation géographique |
| `geogFeat geogName` | Terme géographique générique inclus dans une désignation |
| `geogName name` | Nom propre inclus dans une désignation géographique |

Le rapport du TP décrit un modèle fondé sur la casse, la présence de chiffres et l’identité des deux mots de part et d’autre du mot courant. Ces caractéristiques, ainsi que les bornes de séquence et la présence d’un trait d’union, alimentent un CRF linéaire. Le CRF apprend quels enchaînements d’étiquettes sont plausibles, par exemple un terme géographique suivi d’un nom propre.

```mermaid
flowchart LR
    CSV["CSV de jetons"] --> Sequence["Séquences délimitées par le point"]
    Sequence --> Contexte["Caractéristiques du jeton et de ses voisins"]
    Contexte --> CRF["Prédiction des étiquettes par le CRF"]
    CRF --> Resultat["CSV Id,Label"]
```

## Lancer la démonstration

Avec Python 3.13, depuis la racine du dépôt. Sous Windows, utiliser PowerShell.

```powershell
git clone https://github.com/Me-K/geographic-entity-recognition.git
cd geographic-entity-recognition
python -m venv .venv
$py = '.venv/Scripts/python.exe'
& $py -m pip install -r requirements.txt
& $py geo_ner.py demo
```

Sous Linux et macOS, utiliser `.venv/bin/python`. La démonstration entraîne un petit CRF à partir de phrases fictives et affiche une étiquette par mot, sans télécharger de corpus. Voici un extrait de sa sortie.

```text
Le           aucun
mont         geogFeat geogName
Orève        geogName name
domine       aucun
```

## Reproduire l’évaluation du TP

Récupérer les fichiers du défi depuis Kaggle et placer `train_2.csv` et `test.csv` dans `data/`. Les extraits du Shom et les sorties locales sont exclus du dépôt. L’énoncé demande de conserver les annotations fournies pour l’évaluation du TP. [Données et guide d’annotation sur Kaggle](https://www.kaggle.com/competitions/defi-textmine-2024)

```powershell
& $py geo_ner.py evaluate --train data/train_2.csv
& $py geo_ner.py predict --train data/train_2.csv --input data/test.csv --output out/predictions.csv
```

### Formats des fichiers

| Fichier | Colonnes | Rôle |
|---|---|---|
| `data/train_2.csv` | `Id,Token,Label` | Une ligne par jeton annoté |
| `data/test.csv` | `Id,Token` | Une ligne par jeton à prédire |
| `out/predictions.csv` | `Id,Label` | Une prédiction par ligne, avec les identifiants d’origine dans l’ordre du fichier de test |

Le lecteur parcourt le CSV dans l’ordre, avec un identifiant unique par ligne. Le jeton `.` ferme la séquence courante. Deux occurrences d’un même mot peuvent avoir des étiquettes différentes. Chaque étiquette est donc lue avec le jeton de sa propre ligne. Les noms composés restent représentés par plusieurs jetons.

### Protocole d’évaluation

La commande `evaluate` entraîne le CRF sur les 80 % premières séquences du CSV annoté et mesure les scores sur les séquences restantes. La commande `predict` réentraîne le CRF sur tout le fichier annoté avant de produire le CSV de prédictions. Le F1 par classe mesure le compromis entre précision et rappel. Le F1 macro hors `aucun` donne le même poids aux classes géographiques, y compris les moins fréquentes.

## Résultats de la version corrigée

Sur les 8 153 unités de validation, l’exactitude est de **94,52 %** et le **F1 macro hors `aucun` de 83,14 %**.

| Étiquette | F1 | Unités de validation |
|---|---:|---:|
| `aucun` | 97,08 % | 6 581 |
| `geogFeat` | 76,21 % | 606 |
| `geogFeat geogName` | 86,96 % | 298 |
| `geogName` | 80,40 % | 197 |
| `geogName name` | 88,99 % | 471 |

L’exactitude inclut la classe majoritaire `aucun`. Ces mesures sont calculées par jeton et ne mesurent pas la détection des entités complètes. Le découpage ordonné peut placer des séquences issues d’un même ouvrage dans les deux ensembles. Le rapport d’origine mentionne un score Kaggle d’environ 87 % pour la soumission de l’époque. Les chiffres ci-dessus proviennent de la validation locale de la version corrigée.
