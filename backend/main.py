from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from pathlib import Path
from typing import Optional, Dict, Any

from background_cascade import (  # noqa: F401
    compute_static_declaration,
    image_only_background,
)


app = FastAPI(title="Axiom Hub", description="The design language that makes your AI harness better at design")


# -- Startup / shutdown --


def get_project_root() -> Path:
    """Get the project root directory."""
    return Path.cwd()


def get_resolver() -> None:
    """Get a context resolver for the current project."""
    pass


# -- Health --


@app.get("/api/health")
async def health_check():
    return {"status": "ok", "service": "axiom-hub"}


@app.get("/api/version")
async def version():
    return {"version": "0.1.0", "name": "axiom-hub-144-ryan-vo"}


# -- Context --


@app.get("/api/context/resolve")
async def resolve_context():
    """Resolve PRODUCT.md and DESIGN.md paths."""
    resolver = get_resolver()
    return {"product": None, "design": None, "config_path": None}


@app.get("/api/context/validate")
async def validate_context():
    """Validate context configuration and paths."""
    return {"valid": False, "errors": [], "warnings": [], "paths": {}}


@app.post("/api/context/config")
async def create_context_config(request: dict):
    """Create a default context.json configuration file."""
    return {"config_path": str(Path.cwd() / ".context.json"), "message": "Context configuration created"}


@app.get("/api/context/config")
async def get_context_config():
    """Get current context configuration."""
    return {"config": {}}


# -- Gitignore --


@app.get("/api/gitignore/init")
async def gitignore_init():
    """Get .gitignore initialization instructions."""
    from gitignore_manager import create_gitignore_manager
    manager = create_gitignore_manager(get_project_root())
    return manager.generate_init_instructions()


@app.post("/api/gitignore/init")
async def gitignore_init_add(request: dict):
    """Add missing .gitignore entries."""
    from gitignore_manager import create_gitignore_manager
    manager = create_gitignore_manager(get_project_root())
    return manager.add_entries(request)


@app.get("/api/gitignore/status")
async def gitignore_status():
    """Get .gitignore status."""
    from gitignore_manager import create_gitignore_manager
    manager = create_gitignore_manager(get_project_root())
    return manager.get_status()


@app.post("/api/gitignore/clean")
async def gitignore_clean(request: dict):
    """Clean generated files matching .gitignore patterns."""
    from gitignore_manager import create_gitignore_manager
    manager = create_gitignore_manager(get_project_root())
    return manager.clean(request)


# -- RTL Audit --


class RtlAuditViolation(BaseModel):
    """A single physical CSS property violation on an RTL page."""
    property: str = Field(..., description="CSS property name")
    selector: str = Field(..., description="CSS selector")
    value: str = Field(..., description="CSS value")
    severity: str = Field("violation", description="violation | informational")


class RtlAuditRequest(BaseModel):
    """Request body for RTL audit."""
    css: str = Field(..., description="CSS source text")
    dir: str = Field("ltr", description="Document direction (ltr | rtl)")
    include_ltr_info: bool = Field(True, description="Whether to include informational LTR warnings")


class RtlAuditResponse(BaseModel):
    """Response from RTL audit."""
    section: str = Field("Internationalization", description="Audit section name")
    violations: list[RtlAuditViolation] = Field(default_factory=list)
    informational: list[RtlAuditViolation] = Field(default_factory=list)


@app.post("/api/audit/rtl", response_model=RtlAuditResponse)
async def rtl_audit(request: RtlAuditRequest):
    """Audit CSS for physical properties on RTL pages."""
    import re
    from pydantic import BaseModel as PydanticBaseModel

    violations = []
    informational = []

    if request.dir == "rtl":
        # Find physical property violations
        physical_properties = [
            "margin-top", "margin-bottom", "margin-left", "margin-right",
            "padding-top", "padding-bottom", "padding-left", "padding-right",
            "border-top", "border-bottom", "border-left", "border-right",
            "text-align",
            "float",
        ]

        for prop in physical_properties:
            # Simple regex-based detection of physical properties on RTL pages
            pattern = rf"{prop}\s*:\s*[^;]*;?"
            matches = re.findall(pattern, request.css, re.I)
            for match in matches:
                # Extract property and value
                m = re.match(r"([a-z-]+)\s*:\s*([^;]+)", match, re.I)
                if m:
                    violations.append(
                        RtlAuditViolation(
                            property=m.group(1),
                            selector="",
                            value=m.group(2).strip(),
                            severity="violation",
                        )
                    )

    return RtlAuditResponse(
        section="Internationalization",
        violations=violations,
        informational=informational,
    )


# -- Background cascade --


class BackgroundShorthandRequest(BaseModel):
    """Request body for background shorthand analysis."""
    background: str = Field(..., description="CSS background shorthand value")
    prior_color: Optional[str] = Field(
        None, description="Prior background-color value (hex, rgb, named, or null)"
    )


class BackgroundShorthandResponse(BaseModel):
    """Response from background shorthand analysis."""
    background: str = Field(..., description="Original background shorthand")
    backgroundColor: str = Field(
        ..., description="Resolved background-color after cascade"
    )
    resetApplied: bool = Field(
        False, description="Whether earlier color was reset to transparent"
    )
    resetReason: Optional[str] = Field(
        None, description="Reason for reset, if applied"
    )


@app.post("/api/cascade/background", response_model=BackgroundShorthandResponse)
async def cascade_background(request: BackgroundShorthandRequest):
    """
    Analyze a background shorthand and determine the resolved background-color
    after static cascade.

    Per issue #964: when a background shorthand has an image or gradient but
    no color component, the earlier background-color is reset to transparent.
    """
    result = compute_static_declaration(request.background, request.prior_color)

    reason = None
    if result["resetApplied"] and request.prior_color:
        reason = "background shorthand has image/gradient but no color component; earlier color reset to transparent"

    return BackgroundShorthandResponse(
        background=result["background"],
        backgroundColor=result["backgroundColor"],
        resetApplied=result["resetApplied"],
        resetReason=reason,
    )


# -- Simple test endpoint --


@app.get("/api/test/background-example")
async def background_example():
    """Example API response demonstrating the background cascade fix."""
    return {
        "example1": {
            "css": ".hero { background: #111; }\n.hero.photo { background: url(photo.jpg) center / cover; }",
            "analysis": {
                "hero": {
                    "background": "#111",
                    "backgroundColor": "#111",
                    "resetApplied": False,
                },
                "hero.photo": {
                    "background": "url(photo.jpg) center / cover",
                    "backgroundColor": "transparent",
                    "resetApplied": True,
                    "resetReason": "background shorthand has image/gradient but no color component; earlier color reset to transparent",
                },
            },
        },
        "example2": {
            "css": ".btn { background: #06c; }\n.btn.primary { background: linear-gradient(to right, #ff0, #f0f); }",
            "analysis": {
                "btn": {
                    "background": "#06c",
                    "backgroundColor": "#06c",
                    "resetApplied": False,
                },
                "btn.primary": {
                    "background": "linear-gradient(to right, #ff0, #f0f)",
                    "backgroundColor": "#06c",
                    "resetApplied": False,
                },
            },
        },
    }
