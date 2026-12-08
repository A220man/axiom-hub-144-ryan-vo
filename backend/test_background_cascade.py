"""Tests for the background cascade fix (issue #964)."""

import pytest
from background_cascade import (
    has_image_or_gradient,
    has_color_component,
    image_only_background,
    compute_static_declaration,
)


class TestHasImageOrGradient:
    """Test detection of image or gradient in background shorthand."""

    def test_url_image(self):
        assert has_image_or_gradient("url(photo.jpg) center / cover") is True

    def test_gradient_no_stops(self):
        assert has_image_or_gradient("linear-gradient(...)") is True

    def test_gradient_with_stops(self):
        assert has_image_or_gradient("linear-gradient(to right, #ff0, #f0f)") is True

    def test_named_color_no_image(self):
        assert has_image_or_gradient("red") is False

    def test_hex_color_no_image(self):
        assert has_image_or_gradient("#111") is False


class TestHasColorComponent:
    """Test detection of color component in background shorthand."""

    def test_hex_color(self):
        assert has_color_component("#111") is True

    def test_rgb_color(self):
        assert has_color_component("rgb(255, 0, 0)") is True

    def test_rgba_color(self):
        assert has_color_component("rgba(255, 0, 0, 0.5)") is True

    def test_named_color(self):
        assert has_color_component("red") is True

    def test_transparent(self):
        assert has_color_component("transparent") is True


class TestImageOnlyBackground:
    """Test the core detection: image/gradient but no color."""

    def test_url_no_color(self):
        assert image_only_background("url(photo.jpg) center / cover") is True

    def test_gradient_no_color(self):
        assert image_only_background("linear-gradient(...)") is True

    def test_hex_color_only(self):
        assert image_only_background("#111") is False

    def test_named_color_only(self):
        assert image_only_background("red") is False

    def test_transparent_only(self):
        assert image_only_background("transparent") is False

    def test_url_with_hex(self):
        assert image_only_background("url(photo.jpg) #111") is False  # has color


class TestComputeStaticDeclaration:
    """Test the static declaration computation."""

    def test_image_only_resets_prior_color(self):
        """Image-only shorthand with prior color should reset to transparent."""
        result = compute_static_declaration("url(photo.jpg) center / cover", "#111")
        assert result["backgroundColor"] == "transparent"
        assert result["resetApplied"] is True

    def test_color_shorthand_keeps_prior(self):
        """Color shorthand with prior color should keep the color."""
        result = compute_static_declaration("#06c", "#06c")
        assert result["backgroundColor"] == "#06c"
        assert result["resetApplied"] is False

    def test_image_only_no_prior(self):
        """Image-only shorthand with no prior color defaults to transparent."""
        result = compute_static_declaration("url(photo.jpg) center / cover", None)
        assert result["backgroundColor"] == "transparent"
        assert result["resetApplied"] is True

    def test_color_shorthand_no_prior(self):
        """Color shorthand with no prior color defaults to transparent."""
        result = compute_static_declaration("#06c", None)
        assert result["backgroundColor"] == "transparent"
        assert result["resetApplied"] is False

    def test_gradient_with_color_stops_keeps_prior(self):
        """Gradient with color stops should NOT reset prior color."""
        result = compute_static_declaration(
            "linear-gradient(to right, #ff0, #f0f)", "#06c"
        )
        assert result["backgroundColor"] == "#06c"
        assert result["resetApplied"] is False

    def test_gradient_no_stops_resets_prior(self):
        """Gradient without color stops should reset prior color."""
        result = compute_static_declaration("linear-gradient(...)", "#06c")
        assert result["backgroundColor"] == "transparent"
        assert result["resetApplied"] is True

    def test_url_no_prior_resets_to_transparent(self):
        """Image-only shorthand with no prior should default to transparent."""
        result = compute_static_declaration("url(img.jpg) no-repeat", None)
        assert result["backgroundColor"] == "transparent"
        assert result["resetApplied"] is True
