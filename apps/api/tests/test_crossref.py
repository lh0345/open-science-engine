from open_science_api.crossref import normalize_doi


def test_normalizes_doi_url():
    assert normalize_doi("https://doi.org/10.1038/EXAMPLE.123") == "10.1038/example.123"


def test_normalizes_doi_prefix():
    assert normalize_doi("doi: 10.1038/example.123") == "10.1038/example.123"


def test_rejects_non_doi_url():
    try:
        normalize_doi("https://example.com/paper")
    except ValueError as exc:
        assert "doi.org" in str(exc)
    else:
        raise AssertionError("A non-DOI URL must be rejected.")
