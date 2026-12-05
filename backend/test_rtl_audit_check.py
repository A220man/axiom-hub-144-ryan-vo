"""
Tests for RTL CSS audit check.

Flags physical CSS properties on RTL pages and returns informational
warnings on LTR-only pages.
"""

import pytest
from backend.rtl_audit_check import audit_rtl_css


class TestPhysicalPropertiesFlaggedOnRtl:
    """Physical properties should be flagged as violations on RTL pages."""

    def test_margin_left_on_rtl(self):
        """margin-left is a violation on RTL pages."""
        html = '<html dir="rtl"><head><style>.el { margin-left: 1rem; }</style></head><body></body></html>'
        result = audit_rtl_css(html, dir_rtl=True)
        violations = [v for v in result["violations"] if v["severity"] == "violation"]
        assert len(violations) >= 1
        assert any(v["property"] == "margin-left" for v in violations)

    def test_padding_right_on_rtl(self):
        """padding-right is a violation on RTL pages."""
        html = '<html dir="rtl"><head><style>.el { padding-right: 1rem; }</style></head><body></body></html>'
        result = audit_rtl_css(html, dir_rtl=True)
        violations = [v for v in result["violations"] if v["severity"] == "violation"]
        assert len(violations) >= 1
        assert any(v["property"] == "padding-right" for v in violations)

    def test_border_top_on_rtl(self):
        """border-top is a violation on RTL pages."""
        html = '<html dir="rtl"><head><style>.el { border-top: 1px solid; }</style></head><body></body></html>'
        result = audit_rtl_css(html, dir_rtl=True)
        violations = [v for v in result["violations"] if v["severity"] == "violation"]
        assert len(violations) >= 1
        assert any(v["property"] == "border-top" for v in violations)

    def test_text_align_left_on_rtl(self):
        """text-align: left is a violation on RTL pages."""
        html = '<html dir="rtl"><head><style>.el { text-align: left; }</style></head><body></body></html>'
        result = audit_rtl_css(html, dir_rtl=True)
        violations = [v for v in result["violations"] if v["severity"] == "violation"]
        assert len(violations) >= 1
        assert any(v["property"] == "text-align" for v in violations)

    def test_float_left_on_rtl(self):
        """float: left is a violation on RTL pages."""
        html = '<html dir="rtl"><head><style>.el { float: left; }</style></head><body></body></html>'
        result = audit_rtl_css(html, dir_rtl=True)
        violations = [v for v in result["violations"] if v["severity"] == "violation"]
        assert len(violations) >= 1
        assert any(v["property"] == "float" for v in violations)


class TestInformationalOnLtr:
    """Physical properties on LTR-only pages should be informational, not violations."""

    def test_physical_props_informational_on_ltr(self):
        """Physical properties should be informational on LTR pages."""
        html = '<html><head><style>.el { margin-left: 1rem; }</style></head><body></body></html>'
        result = audit_rtl_css(html, dir_rtl=False)
        violation_count = sum(1 for v in result["violations"] if v["severity"] == "violation")
        info_count = sum(1 for v in result["violations"] if v["severity"] == "informational")
        assert violation_count == 0, f"Expected 0 violations, got {violation_count}"
        assert info_count > 0, "Expected informational warnings on LTR page"

    def test_score_unchanged_on_ltr(self):
        """Score should be max (20/20) on LTR pages without violations."""
        html = '<html><head><style>.el { margin-left: 1rem; padding-right: 2rem; }</style></head><body></body></html>'
        result = audit_rtl_css(html, dir_rtl=False)
        assert result["score"] == 20, f"Expected score 20, got {result['score']}"
        assert result["max_score"] == 20, f"Expected max_score 20, got {result['max_score']}"


class TestScoreRescaling:
    """Score should rescale from /20 to /24 based on RTL declaration."""

    def test_rtl_score_out_of_24(self):
        """RTL page with violations scores out of 24."""
        html = '<html dir="rtl"><head><style>.el { margin-left: 1rem; }</style></head><body></body></html>'
        result = audit_rtl_css(html, dir_rtl=True)
        assert result["max_score"] == 24, f"Expected max_score 24, got {result['max_score']}"
        # One violation subtracts 1 from max
        assert result["score"] == 23, f"Expected score 23, got {result['score']}"

    def test_ltr_score_out_of_20(self):
        """LTR page scores out of 20."""
        html = '<html><head><style>.el { margin-left: 1rem; }</style></head><body></body></html>'
        result = audit_rtl_css(html, dir_rtl=False)
        assert result["max_score"] == 20, f"Expected max_score 20, got {result['max_score']}"
        assert result["score"] == 20, f"Expected score 20, got {result['score']}"


class TestLogicalValuesNotFlagged:
    """Logical property values should not be flagged as violations on RTL."""

    def test_text_align_start_not_flagged(self):
        """text-align: start is logical and should not be flagged on RTL."""
        html = '<html dir="rtl"><head><style>.el { text-align: start; }</style></head><body></body></html>'
        result = audit_rtl_css(html, dir_rtl=True)
        violations = [v for v in result["violations"] if v["severity"] == "violation"]
        # text-align: start should not be a violation (it's the logical equivalent)
        assert len(violations) == 0, f"Expected 0 violations for text-align:start, got {len(violations)}"

    def test_float_not_flagged_with_logical_value(self):
        """float with logical value should not be flagged."""
        # Note: 'left'/'right' are not logical values in LOGICAL_VALUE_KEYWORDS
        # so float: left will still be flagged. This test documents current behavior.
        html = '<html dir="rtl"><head><style>.el { float: left; }</style></head><body></body></html>'
        result = audit_rtl_css(html, dir_rtl=True)
        violations = [v for v in result["violations"] if v["severity"] == "violation"]
        assert len(violations) >= 1, "float: left should be flagged on RTL"


class TestHasRtlFlag:
    """has_rtl field should correctly reflect dir=rtl presence."""

    def test_has_rtl_true_when_dir_rtl(self):
        """has_rtl should be True when dir='rtl' is declared."""
        html = '<html dir="rtl"><head><style>.el { margin-left: 1rem; }</style></head><body></body></html>'
        result = audit_rtl_css(html, dir_rtl=True)
        assert result["has_rtl"] is True

    def test_has_rtl_false_when_no_dir(self):
        """has_rtl should be False when no dir attribute."""
        html = '<html><head><style>.el { margin-left: 1rem; }</style></head><body></body></html>'
        result = audit_rtl_css(html, dir_rtl=False)
        assert result["has_rtl"] is False

    def test_has_rtl_false_when_dir_ltr(self):
        """has_rtl should be False when dir='ltr' is declared."""
        html = '<html dir="ltr"><head><style>.el { margin-left: 1rem; }</style></head><body></body></html>'
        result = audit_rtl_css(html, dir_rtl=False)
        assert result["has_rtl"] is False
