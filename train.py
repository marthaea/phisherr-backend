"""Train the Phisherr model from data/url_features.csv.

Run it from the repository root:

    pip install -r requirements.txt
    python train.py

It saves phisherr/model.joblib and phisherr/model_card.json. Commit both so
the API can load the model. Retrain whenever scikit-learn is upgraded,
because a saved model only loads reliably with the version that saved it.
"""

from __future__ import annotations

import csv
import json
from datetime import date
from pathlib import Path

import joblib
import numpy as np
import sklearn
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split

from phisherr.features import FEATURE_NAMES
from phisherr.model import MODEL_CARD_PATH, MODEL_PATH

ROOT = Path(__file__).resolve().parent
DATA_PATH = ROOT / "data" / "url_features.csv"
LABEL = "CLASS_LABEL"  # 1 = phishing, 0 = legitimate
SEED = 42


def load_data() -> tuple[np.ndarray, np.ndarray]:
    with DATA_PATH.open(newline="") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)
    missing = [name for name in FEATURE_NAMES + [LABEL] if name not in rows[0]]
    if missing:
        raise SystemExit(f"Columns missing from {DATA_PATH.name}: {missing}")
    X = np.array([[float(row[name]) for name in FEATURE_NAMES] for row in rows])
    y = np.array([int(float(row[LABEL])) for row in rows])
    return X, y


def new_model() -> HistGradientBoostingClassifier:
    return HistGradientBoostingClassifier(
        max_iter=300,
        learning_rate=0.08,
        max_leaf_nodes=31,
        l2_regularization=1.0,
        random_state=SEED,
    )


def main() -> None:
    X, y = load_data()
    print(f"Loaded {len(y)} rows: {int(y.sum())} phishing, {int(len(y) - y.sum())} legitimate")

    # 1. Five-fold cross-validation on the whole file.
    folds = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    cv_scores = cross_val_score(new_model(), X, y, cv=folds, scoring="accuracy")

    # 2. A held-back test set the model never sees while training.
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=SEED
    )
    model = new_model().fit(X_train, y_train)
    predicted = model.predict(X_test)
    probability = model.predict_proba(X_test)[:, list(model.classes_).index(1)]
    test_metrics = {
        "accuracy": round(accuracy_score(y_test, predicted), 4),
        "precision": round(precision_score(y_test, predicted), 4),
        "recall": round(recall_score(y_test, predicted), 4),
        "f1": round(f1_score(y_test, predicted), 4),
        "roc_auc": round(roc_auc_score(y_test, probability), 4),
    }

    # 3. Final model trained on every row.
    final_model = new_model().fit(X, y)
    joblib.dump(
        {
            "model": final_model,
            "feature_names": FEATURE_NAMES,
            "sklearn_version": sklearn.__version__,
        },
        MODEL_PATH,
        compress=3,
    )

    card = {
        "trained_on": str(date.today()),
        "dataset": "data/url_features.csv (Phishing Dataset for Machine Learning, Tan 2018)",
        "rows": int(len(y)),
        "algorithm": "HistGradientBoostingClassifier",
        "scikit_learn": sklearn.__version__,
        "features": FEATURE_NAMES,
        "cross_validation_accuracy": round(float(cv_scores.mean()), 4),
        "held_out_test": test_metrics,
    }
    MODEL_CARD_PATH.write_text(json.dumps(card, indent=2) + "\n")

    print(f"Cross-validation accuracy: {card['cross_validation_accuracy']}")
    print(f"Held-out test: {test_metrics}")
    print(f"Saved {MODEL_PATH.relative_to(ROOT)} and {MODEL_CARD_PATH.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
