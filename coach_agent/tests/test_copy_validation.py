from coach_agent.copy_validation import (
    _capitalize_sentence_starts,
    find_banned_punctuation,
    scrub_banned_punctuation,
    validate_copy,
)
from coach_agent.state import SpecialistReport


def _report(**overrides) -> SpecialistReport:
    defaults = dict(
        specialist="recovery",
        headline="Keep today easy.",
        confidence="medium",
        findings=["Sleep was short last night."],
        action="Run easy today.",
        flags=[],
    )
    defaults.update(overrides)
    return SpecialistReport(**defaults)


def test_find_banned_punctuation_clean_text():
    assert find_banned_punctuation("Keep today easy. Watch tomorrow.") == []


def test_find_banned_punctuation_semicolon():
    assert find_banned_punctuation("Sleep was short; recovery is the limiter.") == ["semicolon"]


def test_find_banned_punctuation_em_dash():
    assert find_banned_punctuation("Keep it easy — recovery is the limiter.") == ["em dash"]


def test_find_banned_punctuation_en_dash():
    assert find_banned_punctuation("Rest 1–2 hours before the session.") == ["en dash"]


def test_find_banned_punctuation_mixed_dedupes_and_preserves_order():
    text = "A; B — C – D; E"
    assert find_banned_punctuation(text) == ["semicolon", "em dash", "en dash"]


def test_validate_copy_clean_report_has_no_violations():
    report = _report()
    assert validate_copy(report) == {}


def test_validate_copy_flags_offending_field_by_name():
    report = _report(headline="Keep today easy; watch tomorrow.")
    violations = validate_copy(report)
    assert violations == {"headline": ["semicolon"]}


def test_validate_copy_checks_list_str_fields():
    report = _report(findings=["Fine.", "Sleep was short — recovery is the limiter."])
    violations = validate_copy(report)
    assert violations == {"findings": ["em dash"]}


def test_validate_copy_ignores_literal_fields():
    # `specialist` and `confidence` are Literal[...] fields -- sanity check that
    # running validate_copy over every field never flags them.
    report = _report()
    violations = validate_copy(report)
    assert "specialist" not in violations
    assert "confidence" not in violations


def test_scrub_banned_punctuation_leaves_clean_report_unchanged():
    report = _report()
    scrubbed = scrub_banned_punctuation(report)
    assert scrubbed == report


def test_scrub_banned_punctuation_fixes_semicolon():
    report = _report(headline="Keep today easy; watch tomorrow.")
    scrubbed = scrub_banned_punctuation(report)
    assert validate_copy(scrubbed) == {}
    assert ";" not in scrubbed.headline


def test_scrub_banned_punctuation_fixes_dashes_in_list_field():
    report = _report(findings=["Sleep was short — recovery is the limiter.", "Rest 1–2 hours."])
    scrubbed = scrub_banned_punctuation(report)
    assert validate_copy(scrubbed) == {}


def test_capitalize_sentence_starts_after_semicolon_substitution():
    # Exact reported case: "...20 minutes. don't chase" -- the word right
    # after a scrubbed semicolon must be capitalized, not left lowercase.
    report = _report(
        action=(
            "cut the session short if the athlete feels sluggish in the first 20 minutes; "
            "don't chase target times on a day with shortened sleep."
        )
    )
    scrubbed = scrub_banned_punctuation(report)
    assert "20 minutes. Don't chase" in scrubbed.action
    assert "20 minutes. don't chase" not in scrubbed.action


def test_capitalize_sentence_starts_second_reported_case():
    # Exact reported case: "...the week. today's Adelaide Carrera"
    report = _report(
        headline="Nominal across the week; today's Adelaide Carrera run shows controlled effort."
    )
    scrubbed = scrub_banned_punctuation(report)
    assert "the week. Today's Adelaide Carrera" in scrubbed.headline


def test_capitalize_sentence_starts_capitalizes_string_start():
    assert _capitalize_sentence_starts("keep today easy.") == "Keep today easy."


def test_capitalize_sentence_starts_is_idempotent_on_correct_text():
    text = "Keep today easy. Watch tomorrow. It's a recovery blip, not overreach."
    assert _capitalize_sentence_starts(text) == text


def test_capitalize_sentence_starts_does_not_capitalize_after_abbreviations():
    # "e.g." (and similar) never ends a sentence -- regression check for the
    # capitalization pass over-firing on abbreviation periods.
    text = "Eat a mixed snack (e.g. fruit + yogurt, or sports drink + crackers)."
    assert _capitalize_sentence_starts(text) == text
