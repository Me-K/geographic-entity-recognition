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

Le rapport du TP décrit un modèle fondé sur la casse, la présence de chiffres et l’identité des deux mots de part et d’autre du mot courant. Cette version conserve cette approche et le CRF de référence. Elle lit le mot et son étiquette sur la même ligne, y compris si un même mot joue plusieurs rôles dans le corpus. Le CSV de prédiction conserve les identifiants et l’ordre du fichier d’entrée.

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

Sous Linux et macOS, utiliser `.venv/bin/python`. La démonstration entraîne un petit CRF à partir de phrases fictives et affiche une étiquette par mot. Elle sert à essayer le parcours indépendamment du défi et de ses données.

## Reproduire l’évaluation du TP

Récupérer les fichiers du défi depuis Kaggle et placer `train_2.csv` et `test.csv` dans `data/`. Les extraits du Shom et les sorties locales sont exclus du dépôt. L’énoncé demande de conserver les annotations fournies pour l’évaluation du TP. [Données et guide d’annotation sur Kaggle](https://www.kaggle.com/competitions/defi-textmine-2024)

```powershell
& $py geo_ner.py evaluate --train data/train_2.csv
& $py geo_ner.py predict --train data/train_2.csv --input data/test.csv --output out/predictions.csv
```

Le CSV d’entraînement contient `Id`, `Token` et `Label`. Celui à prédire contient `Id` et `Token`. Les séquences se terminent au jeton `.`. L’évaluation reprend un découpage ordonné de 80 % des séquences pour l’entraînement et de 20 % pour la validation.

## Résultats de la version corrigée

Sur les 8 153 unités de validation, l’exactitude est de **94,52 %** et le **F1 macro hors `aucun` de 83,14 %**.

| Étiquette | F1 | Unités de validation |
|---|---:|---:|
| `aucun` | 97,08 % | 6 581 |
| `geogFeat` | 76,21 % | 606 |
| `geogFeat geogName` | 86,96 % | 298 |
| `geogName` | 80,40 % | 197 |
| `geogName name` | 88,99 % | 471 |

Le découpage ordonné peut placer des séquences issues d’un même ouvrage dans les deux ensembles. Le rapport d’origine mentionne un score Kaggle d’environ 87 % pour la soumission de l’époque. Les chiffres ci-dessus proviennent de la validation locale de la version corrigée.
