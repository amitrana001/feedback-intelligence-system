from app.ingestion.pii import redact_pii


def test_redact_pii_email_and_phone():
    text = "Contact me at jane.doe@example.com or 415-555-1234."
    redacted = redact_pii(text)
    assert "jane.doe@example.com" not in redacted
    assert "415-555-1234" not in redacted
    assert "[REDACTED_EMAIL]" in redacted
    assert "[REDACTED_PHONE]" in redacted
