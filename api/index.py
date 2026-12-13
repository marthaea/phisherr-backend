"""Phisherr HTTP API (Flask). Vercel serves this file; it also runs locally.

Local run:   flask --app api/index.py run
Check a link: curl -X POST localhost:5000/api/predict \
                -H "Content-Type: application/json" \
                -d '{"url": "http://example.com/login"}'
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

from flask import Flask, jsonify, request

# Vercel runs this file from the api/ folder, so make the project root importable.
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from phisherr import FEATURE_NAMES, InvalidURL, load_model, predict_url  # noqa: E402
from phisherr.model import model_card  # noqa: E402

logger = logging.getLogger("phisherr")

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024  # requests carry one short address


def _model_ready() -> bool:
    try:
        load_model()
        return True
    except Exception:  # the reason is logged, never sent to the caller
        logger.exception("Model failed to load")
        return False


@app.after_request
def add_cors_headers(response):
    # The API is public and keeps no data, so any site may call it.
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    return response


@app.get("/")
@app.get("/api")
@app.get("/api/health")
def home():
    card = model_card()
    return jsonify(
        {
            "status": "ok",
            "service": "Phisherr phishing link checker",
            "model_loaded": _model_ready(),
            "model": {
                "algorithm": card.get("algorithm"),
                "trained_on": card.get("trained_on"),
                "held_out_accuracy": card.get("held_out_test", {}).get("accuracy"),
            },
            "usage": {
                "POST /api/predict": {"body": {"url": "http://example.com/login"}},
                "GET /api/predict": "?url=http://example.com/login",
            },
            "features": FEATURE_NAMES,
        }
    )


@app.route("/api/predict", methods=["GET", "POST", "OPTIONS"])
def predict():
    if request.method == "OPTIONS":
        return ("", 204)

    if request.method == "POST":
        body = request.get_json(silent=True)
        url = body.get("url") if isinstance(body, dict) else None
    else:
        url = request.args.get("url")

    if url is None:
        return jsonify({"error": 'Send the address to check as {"url": "..."}.'}), 400

    try:
        result = predict_url(url)
    except InvalidURL as error:
        return jsonify({"error": str(error)}), 400
    except Exception:
        logger.exception("Prediction failed")
        return jsonify({"error": "The model could not score this address."}), 500

    return jsonify({"url": url.strip(), **result, "status": "success"})


@app.errorhandler(404)
def not_found(_error):
    return jsonify({"error": "Not found. Use POST /api/predict."}), 404


@app.errorhandler(405)
def wrong_method(_error):
    return jsonify({"error": "Use GET or POST on /api/predict."}), 405


@app.errorhandler(413)
def too_large(_error):
    return jsonify({"error": "The request is too large."}), 413
