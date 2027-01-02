from open_science_api.routers.investigations import _safe_http_url


def test_source_urls_must_be_http_or_https():
    assert _safe_http_url("https://publisher.example/article") == "https://publisher.example/article"
    assert _safe_http_url("javascript:alert(1)") is None
    assert _safe_http_url("data:text/html,example") is None
    assert _safe_http_url("https://user:pass@publisher.example/article") is None
