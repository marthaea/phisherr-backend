"""Load the trained model and score one address."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np

from .features import FEATURE_NAMES, extract_features

PACKAGE_DIR = Path(__file__).resolve().parent
MODEL_PATH = PACKAGE_DIR / "model.joblib"
MODEL_CARD_PATH = PACKAGE_DIR / "model_card.json"

# Above this phishing probability the address is reported as phishing.
PHISHING_THRESHOLD = 0.5


@lru_cache(maxsize=1)
def load_model():
    """Load the model once and check it matches the feature list."""
    bundle = joblib.load(MODEL_PATH)
    if bundle.get("feature_names") != FEATURE_NAMES:
        raise RuntimeError(
            "The saved model was trained on different features. Run train.py again."
        )
    return bundle["model"]


@lru_cache(maxsize=1)
def model_card() -> dict:
    """Return the facts about the model that train.py saved."""
    try:
        return json.loads(MODEL_CARD_PATH.read_text())
    except (OSError, ValueError):
        return {}


def predict_url(url: str) -> dict:
    """Score one address and return a JSON-ready result."""
    features = extract_features(url)
    model = load_model()
    row = np.array([[features[name] for name in FEATURE_NAMES]], dtype=float)
    probabilities = model.predict_proba(row)[0]
    classes = [int(c) for c in model.classes_]
    phishing_probability = float(probabilities[classes.index(1)])
    is_phishing = phishing_probability >= PHISHING_THRESHOLD
    return {
        "prediction": int(is_phishing),
        "label": "phishing" if is_phishing else "legitimate",
        "phishing_probability": round(phishing_probability, 4),
        "confidence": round(
            phishing_probability if is_phishing else 1 - phishing_probability, 4
        ),
        "features": features,
    }
