"""
Static cascade: reset background-color for image-only shorthands.

Per issue #964: when a background shorthand names an image but no color,
the earlier background-color should be reset (to transparent), because the
browser paints a transparent area under the image, not the earlier color.
"""

import re
from typing import Optional


def has_image_or_gradient(background_str: str) -> bool:
    """Check if background shorthand contains an image or gradient."""
    if not background_str:
        return False
    has_image = bool(re.search(r"url\([^)]+\)", background_str))
    has_gradient = bool(
        re.search(
            r"linear-gradient|radial-gradient|conic-gradient",
            background_str,
            re.I,
        )
    )
    return has_image or has_gradient


def has_color_component(background_str: str) -> bool:
    """Check if background shorthand has a color component (hex, rgb, rgba, named)."""
    if not background_str:
        return False
    # Hex colors: #rgb or #rrggbb
    has_hex = bool(re.search(r"#[0-9a-fA-F]{3}(?:[0-9a-fA-F]{3})?", background_str))
    # RGB/RGBA: rgb(...) or rgba(...)
    has_rgba = bool(re.search(r"rgba?\(\d+", background_str))
    # Named colors (common ones)
    named_colors = (
        "transparent",
        "inherit",
        "initial",
        "red",
        "blue",
        "green",
        "white",
        "black",
    )
    has_named = any(re.search(rf"\b{color}\b", background_str, re.I) for color in named_colors)
    return has_hex or has_rgba or has_named


def image_only_background(background_str: str) -> bool:
    """
    Return True if the background shorthand has an image/gradient but no color.

    This is the condition that triggers the background-color reset in the
    static cascade.
    """
    if not background_str:
        return False
    return has_image_or_gradient(background_str) and not has_color_component(background_str)


def compute_static_declaration(background_shorthand: str, prior_background_color: Optional[str]) -> dict:
    """
    Compute the effective static declaration for background.

    Given a background shorthand and the prior background-color, return
    the effective values after cascade.

    Returns dict with:
    - 'background': the original shorthand
    - 'backgroundColor': the resolved color (reset to transparent if image-only)
    - 'resetApplied': whether the color was reset
    """
    reset_applied = False
    resolved_color = prior_background_color

    if prior_background_color and image_only_background(background_shorthand):
        # Image-only shorthand resets the earlier background-color
        resolved_color = "transparent"
        reset_applied = True
    elif not prior_background_color and image_only_background(background_shorthand):
        # No prior color, but image-only: the resolved color defaults to transparent
        # since there's nothing earlier to preserve. We still mark resetApplied
        # so the UI can indicate the cascade behavior.
        resolved_color = "transparent"
        reset_applied = True

    return {
        "background": background_shorthand,
        "backgroundColor": resolved_color if resolved_color else "transparent",
        "resetApplied": reset_applied,
    }
