"""Turn a web address into the numbers the Phisherr model reads.

Every feature here is worked out from the address alone, so the API never
has to visit the page. The names and meanings follow the columns of
data/url_features.csv (the "Phishing Dataset for Machine Learning" by
Choon Lin Tan, 2018), so the model can be trained on that file.
"""

from __future__ import annotations

import ipaddress
import re
from urllib.parse import urlsplit

# Order matters: the model is trained on the columns in exactly this order.
FEATURE_NAMES: list[str] = [
    "NumDots",
    "SubdomainLevel",
    "PathLevel",
    "UrlLength",
    "NumDash",
    "NumDashInHostname",
    "AtSymbol",
    "TildeSymbol",
    "NumUnderscore",
    "NumPercent",
    "NumQueryComponents",
    "NumAmpersand",
    "NumHash",
    "NumNumericChars",
    "IpAddress",
    "DomainInSubdomains",
    "HostnameLength",
    "PathLength",
    "QueryLength",
    "DoubleSlashInPath",
    "NumSensitiveWords",
]

# Words the dataset counts as "sensitive" in a phishing address.
SENSITIVE_WORDS = (
    "secure",
    "account",
    "webscr",
    "login",
    "ebayisapi",
    "signin",
    "banking",
    "confirm",
)

# Top-level domains that give a phishing address away when they show up
# inside the subdomain, as in "paypal.com.example-login.net".
COMMON_TLDS = frozenset(
    {"com", "net", "org", "edu", "gov", "info", "biz", "co", "io", "uk", "us", "ug"}
)

MAX_URL_LENGTH = 2048


class InvalidURL(ValueError):
    """Raised when the text can't be read as a web address."""


def normalise_url(raw: str) -> str:
    """Trim the address and add http:// when no scheme was given."""
    if not isinstance(raw, str):
        raise InvalidURL("The url must be text.")
    url = raw.strip()
    if not url:
        raise InvalidURL("The url is empty.")
    if len(url) > MAX_URL_LENGTH:
        raise InvalidURL(f"The url is longer than {MAX_URL_LENGTH} characters.")
    if any(ch.isspace() for ch in url):
        raise InvalidURL("The url can't contain spaces.")
    if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", url):
        url = "http://" + url
    parts = urlsplit(url)
    if parts.scheme.lower() not in ("http", "https"):
        raise InvalidURL("Only http and https addresses can be checked.")
    if not parts.hostname:
        raise InvalidURL("The url has no host name.")
    return url


def _is_ip(host: str) -> bool:
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        pass
    # Hex or plain-number hosts such as 0x7f000001 or 3232235777.
    return bool(re.fullmatch(r"(0x[0-9a-f]+|\d+)", host))


def extract_features(raw_url: str) -> dict[str, int]:
    """Return the feature values for one address, keyed by FEATURE_NAMES."""
    url = normalise_url(raw_url)
    parts = urlsplit(url)
    host = (parts.hostname or "").lower()
    path = parts.path or ""
    query = parts.query or ""
    lower_url = url.lower()

    labels = [label for label in host.split(".") if label]
    subdomain_labels = labels[:-2] if len(labels) > 2 else []

    features = {
        "NumDots": url.count("."),
        "SubdomainLevel": max(host.count(".") - 1, 0),
        "PathLevel": len([segment for segment in path.split("/") if segment]),
        "UrlLength": len(url),
        "NumDash": url.count("-"),
        "NumDashInHostname": host.count("-"),
        "AtSymbol": int("@" in url),
        "TildeSymbol": int("~" in url),
        "NumUnderscore": url.count("_"),
        "NumPercent": url.count("%"),
        "NumQueryComponents": len([p for p in query.split("&") if p]) if query else 0,
        "NumAmpersand": url.count("&"),
        "NumHash": url.count("#"),
        "NumNumericChars": sum(ch.isdigit() for ch in url),
        "IpAddress": int(_is_ip(host)),
        "DomainInSubdomains": int(any(label in COMMON_TLDS for label in subdomain_labels)),
        "HostnameLength": len(host),
        "PathLength": len(path),
        "QueryLength": len(query),
        "DoubleSlashInPath": int("//" in path),
        "NumSensitiveWords": sum(word in lower_url for word in SENSITIVE_WORDS),
    }
    return {name: features[name] for name in FEATURE_NAMES}


def feature_vector(raw_url: str) -> list[int]:
    """Return the feature values in model order."""
    values = extract_features(raw_url)
    return [values[name] for name in FEATURE_NAMES]
