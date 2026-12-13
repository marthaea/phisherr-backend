# Phisherr backend

A small Flask API that guesses whether a web address is a phishing link.
Send it an address and it answers `phishing` or `legitimate`, with a
probability. It reads only the address itself and never visits the page.

## Use it

```bash
curl -X POST https://phisherr-backend.vercel.app/api/predict \
  -H "Content-Type: application/json" \
  -d '{"url": "http://paypal.com.secure-login.example.net/webscr?cmd=login"}'
```

Answer:

```json
{
  "url": "http://paypal.com.secure-login.example.net/webscr?cmd=login",
  "prediction": 1,
  "label": "phishing",
  "phishing_probability": 0.86,
  "confidence": 0.86,
  "features": { "NumDots": 4, "SubdomainLevel": 3, "...": "..." },
  "status": "success"
}
```

You can also call `GET /api/predict?url=...`. `GET /` shows whether the
model loaded and how it was trained. Bad input gets a `400` with a short
message. Any website may call the API (CORS is open), and it stores nothing.

## How it works

1. `phisherr/features.py` turns the address into 21 numbers, such as its
   length, how many dots and dashes it has, whether the host is an IP
   address, and whether it holds words like "login" or "confirm".
2. `phisherr/model.joblib` is a gradient-boosting model that reads those
   numbers. `phisherr/model_card.json` records how it was trained and how
   well it scored.
3. `api/index.py` is the Flask app that Vercel serves.

The model is trained on `data/url_features.csv` (10,000 addresses, half
phishing, from the "Phishing Dataset for Machine Learning", Tan 2018). It
scored about 92% accuracy on addresses it had not seen. It is a guess from
the shape of the address, so it will sometimes be wrong. It can't see
behind short links such as bit.ly.

## Run it locally

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
flask --app api/index.py run      # http://127.0.0.1:5000
python -m pytest -q               # run the tests
```

## Retrain the model

```bash
python train.py
```

This rewrites `phisherr/model.joblib` and `phisherr/model_card.json`.
Retrain whenever you change the scikit-learn version in
`requirements.txt`, because a saved model only loads reliably with the
version that saved it. A test checks that the two match.
