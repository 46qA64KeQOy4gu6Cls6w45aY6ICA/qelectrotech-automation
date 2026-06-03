from __future__ import annotations

from typing import Annotated, Literal, Optional, Union
from uuid import uuid4

from pydantic import BaseModel, Field, model_validator


def _new_uuid() -> str:
    return str(uuid4())


def fmt_uuid(u: str) -> str:
    """Wrap a UUID string in curly braces as QET expects."""
    u = u.strip("{}")
    return "{" + u + "}"


class Style(BaseModel):
    line_style: Literal["normal", "dashed"] = "normal"
    # "hight" and "eleve" are non-obvious QET internal names for heavy/elevated weight;
    # kept as str rather than Literal so the generator passes them through faithfully.
    line_weight: str = "normal"
    filling: Literal["none", "white", "black"] = "none"
    color: str = "black"

    def to_attr(self) -> str:
        return (
            f"line-style:{self.line_style};"
            f"line-weight:{self.line_weight};"
            f"filling:{self.filling};"
            f"color:{self.color}"
        )


class RectElement(BaseModel):
    type: Literal["rect"]
    x: float
    y: float
    width: float
    height: float
    rx: float = 0
    ry: float = 0
    antialias: bool = False
    style: Style = Field(default_factory=Style)


class LineElement(BaseModel):
    type: Literal["line"]
    x1: float
    y1: float
    x2: float
    y2: float
    end1: str = "none"
    end2: str = "none"
    length1: float = 1.5
    length2: float = 1.5
    antialias: bool = False
    style: Style = Field(default_factory=Style)


class CircleElement(BaseModel):
    type: Literal["circle"]
    x: float
    y: float
    diameter: float
    antialias: bool = False
    style: Style = Field(default_factory=Style)


class EllipseElement(BaseModel):
    type: Literal["ellipse"]
    x: float
    y: float
    width: float
    height: float
    antialias: bool = False
    style: Style = Field(default_factory=Style)


class ArcElement(BaseModel):
    type: Literal["arc"]
    x: float
    y: float
    width: float
    height: float
    start: float  # degrees; 0 = 3 o'clock
    angle: float  # sweep in degrees
    antialias: bool = False
    style: Style = Field(default_factory=Style)


class PolygonElement(BaseModel):
    type: Literal["polygon"]
    points: list[tuple[float, float]]
    closed: bool = True
    antialias: bool = False
    style: Style = Field(default_factory=Style)


class TextElement(BaseModel):
    type: Literal["text"]
    x: float
    y: float
    text: str
    color: str = "#000000"
    # Use `size` for the older integer-size format, `font` for the full Qt font string.
    # If both are absent the font string default is used; if both are set, `size` wins.
    size: Optional[int] = None
    font: str = "Sans Serif,7,-1,5,50,0,0,0,0,0"
    rotation: float = 0


class DynamicTextElement(BaseModel):
    """Modern QET label element — replaces the older <input> in v0.80+ elements."""
    type: Literal["dynamic_text"]
    x: float
    y: float
    z: int = 3
    rotation: float = 0
    font: str = "Sans Serif,9,-1,5,50,0,0,0,0,0"
    halignment: str = "AlignLeft"
    valignment: str = "AlignTop"
    frame: bool = False
    text_width: int = -1
    # "UserText": static text; "ElementInfo": pulls a named info field; "CompositeText": mixed
    text_from: Literal["UserText", "ElementInfo", "CompositeText"] = "UserText"
    text: str = ""
    # Required when text_from="ElementInfo" — names the info field (e.g. "label", "comment")
    info_name: Optional[str] = None
    # Only present in v0.90+ elements; omit from YAML for older-format elements.
    keep_visual_rotation: Optional[bool] = None
    uuid: Optional[str] = None

    def resolved_uuid(self) -> str:
        return fmt_uuid(self.uuid or _new_uuid())


class InputElement(BaseModel):
    """Older editable text field (pre-dynamic_text). Still common in the standard library."""
    type: Literal["input"]
    x: float
    y: float
    text: str = "_"
    size: int = 9
    rotate: bool = False
    # tagg links this field to an element info key (e.g. "label")
    tagg: Optional[str] = None


class TerminalElement(BaseModel):
    type: Literal["terminal"]
    name: Optional[str] = None
    x: float
    y: float
    orientation: Literal["n", "s", "e", "w"]
    terminal_type: Optional[str] = None
    uuid: Optional[str] = None

    def resolved_uuid(self) -> str:
        return fmt_uuid(self.uuid or _new_uuid())


DescriptionElement = Annotated[
    Union[
        RectElement,
        LineElement,
        CircleElement,
        EllipseElement,
        ArcElement,
        PolygonElement,
        TextElement,
        DynamicTextElement,
        InputElement,
        TerminalElement,
    ],
    Field(discriminator="type"),
]


# ---------------------------------------------------------------------------
# Kind informations (master/slave cross-reference metadata)
# ---------------------------------------------------------------------------

class KindInformationItem(BaseModel):
    name: str           # e.g. "type", "state", "number"
    value: str          # e.g. "coil", "NO", "1"
    show: Optional[int] = None  # 0 or 1; absent in some versions


# ---------------------------------------------------------------------------
# Auto-layout models
# ---------------------------------------------------------------------------

class LayoutConfig(BaseModel):
    font_size: int = 7      # pt; used to estimate label pixel dimensions
    margin: int = 10        # px from body edge to first/last terminal on each side


class LayoutDefinition(BaseModel):
    # Terminal names grouped by side.  Any side may be omitted or left empty.
    terminals: dict[str, list[str]]
    config: LayoutConfig = Field(default_factory=LayoutConfig)
    terminal_type: str = "Generic"
    include_labels: bool = True   # whether to emit text labels next to each terminal


# ---------------------------------------------------------------------------
# Component definition
# ---------------------------------------------------------------------------

class ComponentDefinition(BaseModel):
    # Single-language shorthand: name + lang.  For multi-language, use the `names` dict.
    # At least one of `name` or `names` must be provided.
    name: Optional[str] = None
    lang: str = "en"
    names: Optional[dict[str, str]] = None

    version: str = "0.90"
    link_type: str = "simple"

    # Geometry — required when no `layout` is given; computed by apply_layout() otherwise.
    width: Optional[int] = None
    height: Optional[int] = None
    hotspot_x: Optional[int] = None
    hotspot_y: Optional[int] = None

    uuid: Optional[str] = None
    informations: str = ""
    # Cross-reference metadata for master/slave elements (relay coils, contacts).
    # Only present when link_type is "master" or "slave".
    kind_informations: Optional[list[KindInformationItem]] = None
    # List of element info field names to expose in QET (e.g. ["label", "comment"]).
    # Empty list (default) emits <elementInformations/>.
    # Set to None to omit the element entirely (needed for pre-v0.80 elements).
    element_informations: Optional[list[str]] = Field(default_factory=list)
    description: list[DescriptionElement] = Field(default_factory=list)

    # When present, geometry and description are computed by apply_layout().
    layout: Optional[LayoutDefinition] = None

    @model_validator(mode="after")
    def _validate(self) -> "ComponentDefinition":
        if self.name is None and not self.names:
            raise ValueError("Provide either 'name' or a 'names' dict with language codes as keys.")
        if self.layout is None:
            missing = [f for f in ("width", "height", "hotspot_x", "hotspot_y") if getattr(self, f) is None]
            if missing:
                raise ValueError(f"Fields {missing} are required when no 'layout' is specified.")
        return self

    def resolved_uuid(self) -> str:
        return fmt_uuid(self.uuid or _new_uuid())

    def resolved_names(self) -> dict[str, str]:
        """Return the full {lang: name} dict used for XML generation."""
        if self.names:
            return self.names
        return {self.lang: self.name}  # type: ignore[return-value]
