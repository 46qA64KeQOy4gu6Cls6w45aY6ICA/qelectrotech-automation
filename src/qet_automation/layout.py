"""
Automatic terminal layout — "pack" strategy.

Given terminal names grouped by side (n/s/e/w), computes:
  - The smallest rectangular body that fits all pin labels inside without overlap
  - Even spacing along each side
  - Wire stub lines from body edge to each terminal point
  - Text labels positioned inside the body near each terminal

Font metric model
-----------------
QElectroTech renders text using Qt at screen resolution (~96 DPI).
1 pt ≈ 1.33 QET coordinate units.

For labels on N/S sides the labels are rotated 90°, so their footprint in
the horizontal direction equals the font line-height, not the string length.
String length determines how far the label extends *into* the body vertically.

For labels on E/W sides the labels are horizontal, so their footprint in the
vertical direction equals the font line-height, and string length determines
how far they extend horizontally into the body.

In both cases the minimum spacing between adjacent terminals on the same side
is driven by the same quantity: one font line-height plus a small gap.
"""
from __future__ import annotations

import math

from .models import (
    ComponentDefinition,
    LineElement,
    RectElement,
    Style,
    TerminalElement,
    TextElement,
)

_PT_TO_PX = 1.33   # 1 typographic point in QET coordinate units


def _ch(font_pt: int) -> float:
    """Approximate font line-height in QET units."""
    return font_pt * _PT_TO_PX


def _cw(font_pt: int) -> float:
    """Approximate average character width in QET units."""
    return font_pt * _PT_TO_PX * 0.55


def _ceil10(v: float) -> int:
    """Round up to the nearest multiple of 10 (QET bounding-box grid)."""
    return math.ceil(v / 10) * 10


def apply_layout(comp: ComponentDefinition) -> ComponentDefinition:
    """
    Resolve the `layout` section of a ComponentDefinition into explicit geometry
    and description elements, returning a new ComponentDefinition ready for XML
    generation.  If `comp.layout` is None this is a no-op.
    """
    if comp.layout is None:
        return comp

    cfg = comp.layout.config
    font_pt = cfg.font_size
    margin = cfg.margin
    STUB = 5   # wire stub length from body edge to terminal point, in QET units

    ch = _ch(font_pt)   # ~9.3 px at 7 pt
    cw = _cw(font_pt)   # ~5.1 px/char at 7 pt
    font_str = f"Sans Serif,{font_pt},-1,5,50,0,0,0,0,0"

    groups = comp.layout.terminals
    n_terms = groups.get("n", [])
    s_terms = groups.get("s", [])
    e_terms = groups.get("e", [])
    w_terms = groups.get("w", [])

    # ------------------------------------------------------------------
    # Step 1 — minimum spacing between adjacent terminals on the same side
    #
    # Labels rotated 90° (N/S sides) each occupy `ch` px in the x-direction.
    # Horizontal labels (E/W sides) each occupy `ch` px in the y-direction.
    # Add 2 px gap so labels never touch.
    # ------------------------------------------------------------------
    spacing = max(10.0, ch + 2)

    # ------------------------------------------------------------------
    # Step 2 — minimum body width
    #
    # Must be wide enough to space out N or S terminals (whichever has more)
    # with `margin` px inset from each side to the outermost terminal.
    # Also wide enough to contain E/W label text inside the body.
    # ------------------------------------------------------------------
    ns_count = max(len(n_terms), len(s_terms))
    ew_count = max(len(e_terms), len(w_terms))

    min_w_from_ns = (2 * margin + (ns_count - 1) * spacing) if ns_count else 20.0

    max_ew_label_len = max((len(t) for t in e_terms + w_terms), default=2)
    ew_label_depth = cw * max_ew_label_len + 4   # px a horizontal label reaches into body
    if e_terms and w_terms:
        min_w_from_ew_labels = 2 * (ew_label_depth + margin / 2)
    elif e_terms or w_terms:
        min_w_from_ew_labels = ew_label_depth + margin
    else:
        min_w_from_ew_labels = 0.0

    body_w = _ceil10(max(min_w_from_ns, min_w_from_ew_labels, 20.0))

    # ------------------------------------------------------------------
    # Step 3 — minimum body height (symmetric argument)
    # ------------------------------------------------------------------
    min_h_from_ew = (2 * margin + (ew_count - 1) * spacing) if ew_count else 20.0

    max_ns_label_len = max((len(t) for t in n_terms + s_terms), default=2)
    ns_label_depth = cw * max_ns_label_len + 4   # px a vertical (rotated) label reaches into body
    if n_terms and s_terms:
        min_h_from_ns_labels = 2 * (ns_label_depth + margin / 2)
    elif n_terms or s_terms:
        min_h_from_ns_labels = ns_label_depth + margin
    else:
        min_h_from_ns_labels = 0.0

    body_h = _ceil10(max(min_h_from_ew, min_h_from_ns_labels, 20.0))

    # ------------------------------------------------------------------
    # Step 4 — total bounding box and hotspot
    # ------------------------------------------------------------------
    total_w = _ceil10(body_w + (STUB if w_terms else 0) + (STUB if e_terms else 0))
    total_h = _ceil10(body_h + (STUB if n_terms else 0) + (STUB if s_terms else 0))

    hotspot_x = total_w // 2
    hotspot_y = total_h // 2

    # Body corners in hotspot-relative coordinates
    bx  = -(body_w // 2)
    by  = -(body_h // 2)
    bx2 =  (body_w // 2)
    by2 =  (body_h // 2)

    # Terminal connection points (just outside body)
    t_n_y = by  - STUB
    t_s_y = by2 + STUB
    t_e_x = bx2 + STUB
    t_w_x = bx  - STUB

    # ------------------------------------------------------------------
    # Step 5 — spread terminals evenly along each side
    # ------------------------------------------------------------------
    def _spread_x(names: list[str], y: float, side: str) -> list[dict]:
        n = len(names)
        if not n:
            return []
        half = (n - 1) * spacing / 2
        return [
            {"name": nm, "x": round(-half + i * spacing, 3), "y": y, "side": side}
            for i, nm in enumerate(names)
        ]

    def _spread_y(names: list[str], x: float, side: str) -> list[dict]:
        n = len(names)
        if not n:
            return []
        half = (n - 1) * spacing / 2
        return [
            {"name": nm, "x": x, "y": round(-half + i * spacing, 3), "side": side}
            for i, nm in enumerate(names)
        ]

    placed = (
        _spread_x(n_terms, t_n_y, "n")
        + _spread_x(s_terms, t_s_y, "s")
        + _spread_y(e_terms, t_e_x, "e")
        + _spread_y(w_terms, t_w_x, "w")
    )

    # ------------------------------------------------------------------
    # Step 6 — build description elements
    # ------------------------------------------------------------------
    description = list(comp.description)  # preserve any manually-authored elements

    # Body rectangle (white fill so interior is opaque on the schematic)
    description.append(RectElement(
        type="rect",
        x=bx, y=by, width=body_w, height=body_h,
        style=Style(filling="white"),
    ))

    include_labels = comp.layout.include_labels
    ttype = comp.layout.terminal_type

    for t in placed:
        tx: float = t["x"]
        ty: float = t["y"]
        side: str = t["side"]
        name: str = t["name"]

        if side == "n":
            # Wire stub downward from body top to terminal point above body
            description.append(LineElement(type="line", x1=tx, y1=by, x2=tx, y2=ty))
            if include_labels:
                # Label rotated 90° inside body near top edge.
                # Anchor x is slightly left of the terminal so the rotated glyph
                # centres visually on the terminal x.
                description.append(TextElement(
                    type="text",
                    x=round(tx - ch * 0.45, 2),
                    y=round(by + ns_label_depth, 2),
                    text=name, rotation=90, font=font_str,
                ))

        elif side == "s":
            # Wire stub upward from body bottom to terminal point below body
            description.append(LineElement(type="line", x1=tx, y1=by2, x2=tx, y2=ty))
            if include_labels:
                description.append(TextElement(
                    type="text",
                    x=round(tx - ch * 0.45, 2),
                    y=round(by2 - 4, 2),
                    text=name, rotation=90, font=font_str,
                ))

        elif side == "e":
            # Wire stub rightward from body right edge to terminal point
            description.append(LineElement(type="line", x1=bx2, y1=ty, x2=tx, y2=ty))
            if include_labels:
                # Horizontal label inside body, anchored so text ends near right edge.
                # Since QET text anchors at left-baseline, shift left by label width.
                description.append(TextElement(
                    type="text",
                    x=round(bx2 - ew_label_depth - 2, 2),
                    y=round(ty + ch * 0.35, 2),
                    text=name, rotation=0, font=font_str,
                ))

        elif side == "w":
            # Wire stub leftward from body left edge to terminal point
            description.append(LineElement(type="line", x1=bx, y1=ty, x2=tx, y2=ty))
            if include_labels:
                # Horizontal label inside body, anchored near left edge.
                description.append(TextElement(
                    type="text",
                    x=round(bx + 4, 2),
                    y=round(ty + ch * 0.35, 2),
                    text=name, rotation=0, font=font_str,
                ))

        description.append(TerminalElement(
            type="terminal",
            name=name,
            x=tx, y=ty,
            orientation=side,  # type: ignore[arg-type]
            terminal_type=ttype,
        ))

    return comp.model_copy(update={
        "width": total_w,
        "height": total_h,
        "hotspot_x": hotspot_x,
        "hotspot_y": hotspot_y,
        "description": description,
    })
