from __future__ import annotations

import json
from pathlib import Path

from backend.app.pii_detector import PIIDetector


def main() -> None:
    cases_path = Path(__file__).with_name("sample_cases.json")
    cases = json.loads(cases_path.read_text(encoding="utf-8"))
    detector = PIIDetector()

    true_positive = 0
    false_positive = 0
    false_negative = 0

    for case in cases:
        predicted = {(item.text, item.label) for item in detector.detect(case["text"])}
        expected = {(item["text"], item["label"]) for item in case["expected"]}
        true_positive += len(predicted & expected)
        false_positive += len(predicted - expected)
        false_negative += len(expected - predicted)

    precision = true_positive / (true_positive + false_positive) if true_positive + false_positive else 0.0
    recall = true_positive / (true_positive + false_negative) if true_positive + false_negative else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0

    print(f"Cases: {len(cases)}")
    print(f"Precision: {precision:.3f}")
    print(f"Recall:    {recall:.3f}")
    print(f"F1:        {f1:.3f}")
    print("Note: this is a small synthetic smoke test, not a production benchmark.")


if __name__ == "__main__":
    main()
