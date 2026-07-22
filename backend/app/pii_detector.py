from __future__ import annotations

import ipaddress
import re
from collections import defaultdict
from dataclasses import dataclass, replace
from typing import Iterable

import spacy
from spacy.language import Language

from .models import DetectedEntity


@dataclass(frozen=True, slots=True)
class EntityCandidate:
    text: str
    label: str
    start: int
    end: int
    source: str
    priority: int
    placeholder: str = ""


class PIIDetector:
    """Hybrid PII detector using deterministic patterns and spaCy NER.

    Regex rules cover structured identifiers. spaCy adds contextual entities such
    as names and locations. The detector intentionally does not invent confidence
    scores because spaCy's default NER pipeline does not expose calibrated entity
    probabilities.
    """

    REGEX_PATTERNS: tuple[tuple[str, re.Pattern[str], int], ...] = (
        (
            "EMAIL",
            re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE),
            100,
        ),
        (
            "PAN",
            re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b", re.IGNORECASE),
            100,
        ),
        (
            "AADHAAR",
            re.compile(r"(?<!\d)(?<!\d[ -])(?:\d{12}|(?:\d{4}[ -]){2}\d{4})(?![ -]?\d)"),
            100,
        ),
        (
            "IP_ADDRESS",
            re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?!\d|\.\d)"),
            95,
        ),
        (
            "CREDIT_CARD",
            re.compile(r"(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)"),
            90,
        ),
        (
            "PHONE",
            re.compile(
                r"(?<!\d)(?:\+91[ .-]?)?[6-9]\d{4}[ .-]?\d{5}(?!\d)"
                r"|(?<!\d)(?:\+?\d{1,3}[ .-]?)?(?:\(\d{2,4}\)[ .-]?)?"
                r"\d{3}[ .-]\d{3}[ .-]\d{4}(?!\d)"
            ),
            70,
        ),
    )

    SPACY_LABELS = {
        "PERSON": "PERSON",
        "GPE": "LOCATION",
        "LOC": "LOCATION",
        "FAC": "LOCATION",
        "ORG": "ORGANIZATION",
    }

    def __init__(self, model_name: str = "en_core_web_sm", nlp: Language | None = None):
        self.model_name = model_name
        self.nlp = nlp
        self.spacy_available = nlp is not None

        if self.nlp is None:
            try:
                self.nlp = spacy.load(model_name)
                self.spacy_available = True
            except OSError:
                # Structured PII detection remains available even when the model
                # has not been downloaded yet.
                self.nlp = None
                self.spacy_available = False

    def detect(self, text: str) -> list[DetectedEntity]:
        candidates = list(self._detect_regex(text))
        candidates.extend(self._detect_spacy(text))
        selected = self._remove_overlaps(candidates)
        numbered = self._assign_placeholders(selected)

        return [
            DetectedEntity(
                text=item.text,
                label=item.label,
                start=item.start,
                end=item.end,
                placeholder=item.placeholder,
                source=item.source,  # type: ignore[arg-type]
            )
            for item in numbered
        ]

    def sanitize(self, text: str, entities: list[DetectedEntity]) -> str:
        sanitized = text
        for entity in sorted(entities, key=lambda item: item.start, reverse=True):
            sanitized = (
                sanitized[: entity.start]
                + entity.placeholder
                + sanitized[entity.end :]
            )
        return sanitized

    def process(self, text: str) -> tuple[list[DetectedEntity], str]:
        entities = self.detect(text)
        return entities, self.sanitize(text, entities)

    def _detect_regex(self, text: str) -> Iterable[EntityCandidate]:
        for label, pattern, priority in self.REGEX_PATTERNS:
            for match in pattern.finditer(text):
                value = match.group(0)

                if label == "IP_ADDRESS" and not self._valid_ip(value):
                    continue
                if label == "CREDIT_CARD" and not self._passes_luhn(value):
                    continue
                if label == "PHONE" and len(re.sub(r"\D", "", value)) < 10:
                    continue

                yield EntityCandidate(
                    text=value,
                    label=label,
                    start=match.start(),
                    end=match.end(),
                    source="regex",
                    priority=priority,
                )

    def _detect_spacy(self, text: str) -> Iterable[EntityCandidate]:
        if self.nlp is None:
            return []

        doc = self.nlp(text)
        return [
            EntityCandidate(
                text=entity.text,
                label=self.SPACY_LABELS[entity.label_],
                start=entity.start_char,
                end=entity.end_char,
                source="spacy",
                priority=50,
            )
            for entity in doc.ents
            if entity.label_ in self.SPACY_LABELS
        ]

    @staticmethod
    def _remove_overlaps(candidates: list[EntityCandidate]) -> list[EntityCandidate]:
        ranked = sorted(
            candidates,
            key=lambda item: (-item.priority, -(item.end - item.start), item.start),
        )
        selected: list[EntityCandidate] = []

        for candidate in ranked:
            overlaps = any(
                candidate.start < current.end and current.start < candidate.end
                for current in selected
            )
            if not overlaps:
                selected.append(candidate)

        return sorted(selected, key=lambda item: item.start)

    @staticmethod
    def _assign_placeholders(
        entities: list[EntityCandidate],
    ) -> list[EntityCandidate]:
        counts: defaultdict[str, int] = defaultdict(int)
        existing: dict[tuple[str, str], str] = {}
        output: list[EntityCandidate] = []

        for entity in entities:
            key = (entity.label, entity.text.casefold())
            placeholder = existing.get(key)
            if placeholder is None:
                counts[entity.label] += 1
                placeholder = f"[{entity.label}_{counts[entity.label]}]"
                existing[key] = placeholder
            output.append(replace(entity, placeholder=placeholder))

        return output

    @staticmethod
    def _valid_ip(value: str) -> bool:
        try:
            ipaddress.ip_address(value)
            return True
        except ValueError:
            return False

    @staticmethod
    def _passes_luhn(value: str) -> bool:
        digits = [int(char) for char in value if char.isdigit()]
        if not 13 <= len(digits) <= 19:
            return False

        checksum = 0
        parity = len(digits) % 2
        for index, digit in enumerate(digits):
            if index % 2 == parity:
                digit *= 2
                if digit > 9:
                    digit -= 9
            checksum += digit
        return checksum % 10 == 0
