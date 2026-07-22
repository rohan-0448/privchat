import spacy

from backend.app.pii_detector import PIIDetector


def detector_with_test_ner() -> PIIDetector:
    nlp = spacy.blank("en")
    ruler = nlp.add_pipe("entity_ruler")
    ruler.add_patterns(
        [
            {"label": "PERSON", "pattern": "Rohan Indora"},
            {"label": "GPE", "pattern": "Delhi"},
            {"label": "ORG", "pattern": "Amazon"},
        ]
    )
    return PIIDetector(nlp=nlp)


def labels_for(text: str) -> set[str]:
    return {entity.label for entity in detector_with_test_ner().detect(text)}


def test_detects_structured_and_contextual_pii() -> None:
    text = (
        "Rohan Indora in Delhi can be reached at rohan@example.com or +91 98765 43210. "
        "PAN is ABCDE1234F."
    )
    labels = labels_for(text)
    assert {"PERSON", "LOCATION", "EMAIL", "PHONE", "PAN"}.issubset(labels)


def test_detects_valid_credit_card_with_luhn_check() -> None:
    labels = labels_for("Use test card 4242 4242 4242 4242 for the sandbox.")
    assert "CREDIT_CARD" in labels


def test_rejects_invalid_credit_card_candidate() -> None:
    labels = labels_for("The tracking number is 4242 4242 4242 4241.")
    assert "CREDIT_CARD" not in labels


def test_reuses_placeholder_for_repeated_entity() -> None:
    detector = detector_with_test_ner()
    entities, sanitized = detector.process("Email a@b.com, then copy a@b.com.")
    email_entities = [entity for entity in entities if entity.label == "EMAIL"]
    assert len(email_entities) == 2
    assert email_entities[0].placeholder == email_entities[1].placeholder
    assert sanitized.count("[EMAIL_1]") == 2


def test_regex_only_mode_still_works() -> None:
    detector = PIIDetector(model_name="model_that_does_not_exist")
    entities, sanitized = detector.process("Contact me at privacy@example.com")
    assert detector.spacy_available is False
    assert entities[0].label == "EMAIL"
    assert sanitized == "Contact me at [EMAIL_1]"
