"""CRF sequence tagging for the TextMine geographic entity task."""

import argparse
import csv
from itertools import chain
from pathlib import Path
from typing import NamedTuple

from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn_crfsuite import CRF


OUTSIDE = "aucun"


class Token(NamedTuple):
    row_id: str
    text: str
    label: str | None = None


def read_sequences(path: Path, *, labeled: bool) -> list[list[Token]]:
    sequences = []
    current = []
    ids = set()
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream)
        required = {"Id", "Token", "Label"} if labeled else {"Id", "Token"}
        if not required.issubset(rows.fieldnames or ()):
            raise ValueError(f"{path}: expected columns {', '.join(sorted(required))}")

        for row in rows:
            row_id, text = row["Id"], row["Token"]
            label = row["Label"] if labeled else None
            if not row_id or row_id in ids or text is None or (labeled and not label):
                raise ValueError(f"{path}:{rows.line_num}: invalid or duplicate token row")
            ids.add(row_id)
            # Keep metadata from the same row, including when a word occurs repeatedly.
            current.append(Token(row_id, text.replace('"', "") or text, label))
            if current[-1].text == ".":
                sequences.append(current)
                current = []

    if current:
        sequences.append(current)
    if not sequences:
        raise ValueError(f"{path}: no token rows")
    return sequences


def features(sequence: list[Token]) -> list[dict[str, str | bool]]:
    words = [token.text for token in sequence]
    return [
        {
            "word": word,
            "first": i == 0,
            "last": i == len(words) - 1,
            "initial_capital": word[:1].isupper(),
            "uppercase": word.isupper(),
            "lowercase": word.islower(),
            "word-1": words[i - 1] if i > 0 else "",
            "word-2": words[i - 2] if i > 1 else "",
            "word+1": words[i + 1] if i + 1 < len(words) else "",
            "word+2": words[i + 2] if i + 2 < len(words) else "",
            "hyphen": "-" in word,
            "digits": word.isdigit(),
            "internal_capital": word[1:] != word[1:].lower(),
        }
        for i, word in enumerate(words)
    ]


def fit(sequences: list[list[Token]]) -> CRF:
    model = CRF(algorithm="lbfgs", c1=0.1, c2=0.1, max_iterations=100, all_possible_transitions=True)
    model.fit([features(sequence) for sequence in sequences],
              [[token.label for token in sequence] for sequence in sequences])
    return model


def evaluate(path: Path) -> None:
    sequences = read_sequences(path, labeled=True)
    split = int(len(sequences) * 0.8)
    if not 0 < split < len(sequences):
        raise ValueError("Evaluation requires at least two sequences")
    train, validation = sequences[:split], sequences[split:]
    model = fit(train)
    expected = [token.label for token in chain.from_iterable(validation)]
    predicted = list(chain.from_iterable(model.predict([features(sequence) for sequence in validation])))
    classes = sorted(set(expected) | set(predicted))
    entity_classes = [label for label in classes if label != OUTSIDE]
    if not entity_classes:
        raise ValueError("Validation contains no geographic entity classes")

    print(f"Sequences: {len(train)} train / {len(validation)} validation")
    print(f"Tokens: {sum(map(len, train))} train / {len(expected)} validation")
    print(classification_report(expected, predicted, labels=classes, digits=4, zero_division=0))
    print(f"Token accuracy: {accuracy_score(expected, predicted):.4f}")
    print(f"Entity macro F1 (excluding {OUTSIDE}): "
          f"{f1_score(expected, predicted, labels=entity_classes, average='macro', zero_division=0):.4f}")


def predict(train_path: Path, input_path: Path, output_path: Path) -> None:
    model = fit(read_sequences(train_path, labeled=True))
    sequences = read_sequences(input_path, labeled=False)
    labels = model.predict([features(sequence) for sequence in sequences])
    if output_path.resolve() in (train_path.resolve(), input_path.resolve()):
        raise ValueError("Prediction output must differ from the input files")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("Id", "Label"))
        for sequence, predicted in zip(sequences, labels, strict=True):
            writer.writerows((token.row_id, label) for token, label in zip(sequence, predicted, strict=True))
    print(f"Predictions written to {output_path}")


def demo() -> None:
    training = [
        [("Le", OUTSIDE), ("mont", "geogFeat geogName"), ("Orève", "geogName name"), ("domine", OUTSIDE), (".", OUTSIDE)],
        [("La", OUTSIDE), ("forêt", "geogFeat geogName"), ("de", "geogName"), ("Selmie", "geogName name"), ("s'étend", OUTSIDE), (".", OUTSIDE)],
        [("Le", OUTSIDE), ("mont", "geogFeat"), ("apparaît", OUTSIDE), (".", OUTSIDE)],
        [("Une", OUTSIDE), ("forêt", "geogFeat"), ("jouxte", OUTSIDE), ("le", OUTSIDE), ("mont", "geogFeat"), (".", OUTSIDE)],
        [("Le", OUTSIDE), ("mont", "geogFeat geogName"), ("Lunor", "geogName name"), ("apparaît", OUTSIDE), (".", OUTSIDE)],
        [("La", OUTSIDE), ("forêt", "geogFeat geogName"), ("de", "geogName"), ("Lunor", "geogName name"), ("reste", OUTSIDE), ("visible", OUTSIDE), (".", OUTSIDE)],
        [("Le", OUTSIDE), ("mont", "geogFeat geogName"), ("Orève", "geogName name"), ("reste", OUTSIDE), ("visible", OUTSIDE), (".", OUTSIDE)],
        [("La", OUTSIDE), ("forêt", "geogFeat"), ("apparaît", OUTSIDE), (".", OUTSIDE)],
    ]
    model = fit([[Token(str(i), word, label) for i, (word, label) in enumerate(sentence)]
                 for sentence in training])
    words = "Le mont Orève domine la forêt de Lunor .".split()
    sequence = [Token(str(i), word) for i, word in enumerate(words)]
    for token, label in zip(sequence, model.predict([features(sequence)])[0], strict=True):
        print(f"{token.text:<12} {label}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("demo", help="Run the independent synthetic demo")
    evaluation = commands.add_parser("evaluate", help="Train and score an ordered 80/20 split")
    evaluation.add_argument("--train", required=True, type=Path)
    prediction = commands.add_parser("predict", help="Train on all labeled rows and predict input rows")
    prediction.add_argument("--train", required=True, type=Path)
    prediction.add_argument("--input", required=True, type=Path)
    prediction.add_argument("--output", required=True, type=Path)

    args = parser.parse_args()
    try:
        if args.command == "demo":
            demo()
        elif args.command == "evaluate":
            evaluate(args.train)
        else:
            predict(args.train, args.input, args.output)
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
