from open_science_api.schemas import InvestigationCreate


def test_claim_text_is_trimmed_before_validation():
    claim = InvestigationCreate(
        claim_statement="  A sufficiently detailed claim statement.  ",
        claim_type="descriptive",
        scope={},
    )

    assert claim.claim_statement == "A sufficiently detailed claim statement."


def test_whitespace_only_claim_is_rejected():
    try:
        InvestigationCreate(claim_statement="             ", scope={})
    except ValueError:
        pass
    else:
        raise AssertionError("Whitespace-only claims must be rejected.")
