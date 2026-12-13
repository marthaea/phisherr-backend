import pytest

from phisherr.features import FEATURE_NAMES, InvalidURL, extract_features, normalise_url


def test_every_feature_is_returned_in_order():
    features = extract_features("http://example.com/a/b?x=1&y=2")
    assert list(features) == FEATURE_NAMES


def test_counts_for_a_simple_address():
    f = extract_features("http://sub.example.com/path/to/page.html?a=1&b=2#top")
    assert f["SubdomainLevel"] == 1
    assert f["PathLevel"] == 3
    assert f["NumQueryComponents"] == 2
    assert f["NumAmpersand"] == 1
    assert f["NumHash"] == 1
    assert f["HostnameLength"] == len("sub.example.com")
    assert f["QueryLength"] == len("a=1&b=2")


def test_spots_phishing_signs():
    f = extract_features("http://paypal.com.secure-login.example.net/webscr/login//x?cmd=1")
    assert f["DomainInSubdomains"] == 1
    assert f["NumSensitiveWords"] >= 3
    assert f["DoubleSlashInPath"] == 1
    assert f["NumDashInHostname"] == 1


def test_ip_address_host():
    assert extract_features("http://192.168.0.1/login")["IpAddress"] == 1
    assert extract_features("http://example.com/")["IpAddress"] == 0


def test_adds_http_when_scheme_missing():
    assert normalise_url("  example.com/login ") == "http://example.com/login"


@pytest.mark.parametrize("bad", ["", "   ", "ftp://example.com", "http://", "a b.com", 42, "x" * 3000])
def test_rejects_bad_input(bad):
    with pytest.raises(InvalidURL):
        normalise_url(bad)
