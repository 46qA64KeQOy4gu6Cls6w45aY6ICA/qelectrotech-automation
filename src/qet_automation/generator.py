from __future__ import annotations

import xml.etree.ElementTree as ET

from .layout import apply_layout
from .models import (
    ArcElement,
    CircleElement,
    ComponentDefinition,
    DynamicTextElement,
    EllipseElement,
    InputElement,
    LineElement,
    PolygonElement,
    RectElement,
    TerminalElement,
    TextElement,
)


def _num(v: float) -> str:
    """Format a number: integers without decimal point, floats as-is."""
    if v == int(v):
        return str(int(v))
    return str(v)


def _bool(b: bool) -> str:
    return "true" if b else "false"


def _indent(elem: ET.Element, level: int = 0) -> None:
    """In-place pretty-print indentation for ElementTree."""
    pad = "\n" + "    " * level
    child_pad = "\n" + "    " * (level + 1)
    if len(elem):
        if not elem.text or not elem.text.strip():
            elem.text = child_pad
        for child in elem:
            _indent(child, level + 1)
        if not child.tail or not child.tail.strip():
            child.tail = pad
    if level and (not elem.tail or not elem.tail.strip()):
        elem.tail = pad


def _add_description_element(parent: ET.Element, item: object) -> None:
    if isinstance(item, RectElement):
        el = ET.SubElement(parent, "rect")
        el.set("ry", _num(item.ry))
        el.set("height", _num(item.height))
        el.set("x", _num(item.x))
        el.set("y", _num(item.y))
        el.set("width", _num(item.width))
        el.set("rx", _num(item.rx))
        el.set("antialias", _bool(item.antialias))
        el.set("style", item.style.to_attr())

    elif isinstance(item, LineElement):
        el = ET.SubElement(parent, "line")
        el.set("x1", _num(item.x1))
        el.set("y1", _num(item.y1))
        el.set("x2", _num(item.x2))
        el.set("y2", _num(item.y2))
        el.set("end1", item.end1)
        el.set("length1", _num(item.length1))
        el.set("end2", item.end2)
        el.set("length2", _num(item.length2))
        el.set("antialias", _bool(item.antialias))
        el.set("style", item.style.to_attr())

    elif isinstance(item, CircleElement):
        el = ET.SubElement(parent, "circle")
        el.set("x", _num(item.x))
        el.set("y", _num(item.y))
        el.set("diameter", _num(item.diameter))
        el.set("antialias", _bool(item.antialias))
        el.set("style", item.style.to_attr())

    elif isinstance(item, EllipseElement):
        el = ET.SubElement(parent, "ellipse")
        el.set("x", _num(item.x))
        el.set("y", _num(item.y))
        el.set("width", _num(item.width))
        el.set("height", _num(item.height))
        el.set("antialias", _bool(item.antialias))
        el.set("style", item.style.to_attr())

    elif isinstance(item, ArcElement):
        el = ET.SubElement(parent, "arc")
        el.set("x", _num(item.x))
        el.set("y", _num(item.y))
        el.set("width", _num(item.width))
        el.set("height", _num(item.height))
        el.set("start", _num(item.start))
        el.set("angle", _num(item.angle))
        el.set("antialias", _bool(item.antialias))
        el.set("style", item.style.to_attr())

    elif isinstance(item, PolygonElement):
        el = ET.SubElement(parent, "polygon")
        for i, (px, py) in enumerate(item.points, 1):
            el.set(f"x{i}", _num(px))
            el.set(f"y{i}", _num(py))
        if not item.closed:
            el.set("closed", "false")
        el.set("antialias", _bool(item.antialias))
        el.set("style", item.style.to_attr())

    elif isinstance(item, TextElement):
        el = ET.SubElement(parent, "text")
        el.set("x", _num(item.x))
        el.set("y", _num(item.y))
        el.set("color", item.color)
        el.set("text", item.text)
        el.set("rotation", _num(item.rotation))
        if item.size is not None:
            el.set("size", str(item.size))
        else:
            el.set("font", item.font)

    elif isinstance(item, DynamicTextElement):
        el = ET.SubElement(parent, "dynamic_text")
        el.set("uuid", item.resolved_uuid())
        el.set("x", _num(item.x))
        el.set("y", _num(item.y))
        el.set("z", str(item.z))
        el.set("rotation", _num(item.rotation))
        el.set("font", item.font)
        el.set("Halignment", item.halignment)
        el.set("Valignment", item.valignment)
        el.set("frame", _bool(item.frame))
        el.set("text_width", str(item.text_width))
        el.set("text_from", item.text_from)
        if item.keep_visual_rotation is not None:
            el.set("keep_visual_rotation", _bool(item.keep_visual_rotation))
        text_el = ET.SubElement(el, "text")
        text_el.text = item.text
        if item.info_name is not None:
            info_el = ET.SubElement(el, "info_name")
            info_el.text = item.info_name

    elif isinstance(item, InputElement):
        el = ET.SubElement(parent, "input")
        el.set("x", _num(item.x))
        el.set("y", _num(item.y))
        el.set("text", item.text)
        el.set("size", str(item.size))
        el.set("rotate", _bool(item.rotate))
        if item.tagg is not None:
            el.set("tagg", item.tagg)

    elif isinstance(item, TerminalElement):
        el = ET.SubElement(parent, "terminal")
        el.set("x", _num(item.x))
        el.set("y", _num(item.y))
        el.set("orientation", item.orientation)
        if item.name is not None:
            el.set("name", item.name)
        if item.terminal_type is not None:
            el.set("type", item.terminal_type)
        if item.uuid is not None:
            el.set("uuid", item.resolved_uuid())


def generate_elem(comp: ComponentDefinition) -> str:
    """Convert a ComponentDefinition to a QElectroTech .elmt XML string."""
    comp = apply_layout(comp)
    root = ET.Element("definition")
    root.set("hotspot_y", str(comp.hotspot_y))
    root.set("link_type", comp.link_type)
    root.set("height", str(comp.height))
    root.set("hotspot_x", str(comp.hotspot_x))
    root.set("version", comp.version)
    root.set("width", str(comp.width))
    root.set("type", "element")

    uuid_el = ET.SubElement(root, "uuid")
    uuid_el.set("uuid", comp.resolved_uuid())

    names_el = ET.SubElement(root, "names")
    for lang, name in comp.resolved_names().items():
        name_el = ET.SubElement(names_el, "name")
        name_el.set("lang", lang)
        name_el.text = name

    if comp.kind_informations is not None:
        ki_el = ET.SubElement(root, "kindInformations")
        for ki in comp.kind_informations:
            child = ET.SubElement(ki_el, "kindInformation")
            child.set("name", ki.name)
            if ki.show is not None:
                child.set("show", str(ki.show))
            child.text = ki.value

    ei = comp.element_informations
    if ei is not None:
        ei_el = ET.SubElement(root, "elementInformations")
        for field_name in ei:
            child = ET.SubElement(ei_el, "elementInformation")
            child.set("name", field_name)
            child.set("show", "1")

    info_el = ET.SubElement(root, "informations")
    if comp.informations:
        info_el.text = comp.informations

    desc_el = ET.SubElement(root, "description")
    for item in comp.description:
        _add_description_element(desc_el, item)

    _indent(root)
    return ET.tostring(root, encoding="unicode") + "\n"
