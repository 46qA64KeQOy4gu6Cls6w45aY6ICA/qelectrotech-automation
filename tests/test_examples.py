"""End-to-end tests for all YAML examples in examples/.

Each example is tested for:
  - schema validation (YAML → ComponentDefinition)
  - XML generation (no exception, well-formed output)
  - required structural elements present in generated XML
  - geometry values are positive after layout resolution

Per-example tests capture the specific element/terminal counts and key
XML attributes so regressions in layout or generation are caught precisely.
"""
from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
import yaml

from qet_automation.generator import generate_elem
from qet_automation.layout import apply_layout
from qet_automation.models import ComponentDefinition

EXAMPLES_DIR = Path(__file__).parent.parent / "examples"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _load(name: str) -> ComponentDefinition:
    path = EXAMPLES_DIR / name
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    return ComponentDefinition.model_validate(raw)


def _xml(comp: ComponentDefinition) -> ET.Element:
    return ET.fromstring(generate_elem(comp))


def _terminals(comp: ComponentDefinition) -> list:
    return [el for el in comp.description if el.type == "terminal"]


# ---------------------------------------------------------------------------
# Shared parametrised tests — run for every example
# ---------------------------------------------------------------------------

ALL_EXAMPLES = sorted(p.name for p in EXAMPLES_DIR.glob("*.yaml"))


@pytest.mark.parametrize("filename", ALL_EXAMPLES)
def test_schema_validates(filename):
    _load(filename)


@pytest.mark.parametrize("filename", ALL_EXAMPLES)
def test_generates_well_formed_xml(filename):
    comp = _load(filename)
    root = _xml(comp)
    assert root.tag == "definition"


@pytest.mark.parametrize("filename", ALL_EXAMPLES)
def test_required_xml_children(filename):
    comp = _load(filename)
    root = _xml(comp)
    assert root.find("uuid") is not None
    assert root.find("names") is not None
    assert root.find("informations") is not None
    assert root.find("description") is not None


@pytest.mark.parametrize("filename", ALL_EXAMPLES)
def test_geometry_positive(filename):
    comp = apply_layout(_load(filename))
    assert comp.width > 0
    assert comp.height > 0
    assert comp.hotspot_x >= 0
    assert comp.hotspot_y >= 0


@pytest.mark.parametrize("filename", ALL_EXAMPLES)
def test_at_least_one_terminal(filename):
    comp = apply_layout(_load(filename))
    assert len(_terminals(comp)) >= 1


@pytest.mark.parametrize("filename", ALL_EXAMPLES)
def test_uuid_format(filename):
    comp = _load(filename)
    root = _xml(comp)
    uuid_attr = root.find("uuid").get("uuid")
    assert uuid_attr.startswith("{") and uuid_attr.endswith("}")


@pytest.mark.parametrize("filename", ALL_EXAMPLES)
def test_names_have_lang_attribute(filename):
    comp = _load(filename)
    root = _xml(comp)
    for name_el in root.find("names"):
        assert name_el.get("lang"), f"<name> missing lang attribute in {filename}"


# ---------------------------------------------------------------------------
# Per-example tests
# ---------------------------------------------------------------------------

class TestKeypad:
    """3×4 matrix keypad — hand-authored geometry, single-language name."""

    def setup_method(self):
        self.comp = apply_layout(_load("3x4_matrix_keypad.yaml"))
        self.root = _xml(self.comp)

    def test_element_count(self):
        assert len(self.comp.description) == 27

    def test_terminal_count(self):
        assert len(_terminals(self.comp)) == 7

    def test_geometry(self):
        assert self.comp.width == 110
        assert self.comp.height == 140
        assert self.comp.hotspot_x == 55
        assert self.comp.hotspot_y == 66

    def test_link_type(self):
        assert self.root.get("link_type") == "simple"

    def test_definition_attributes(self):
        assert self.root.get("width") == "110"
        assert self.root.get("height") == "140"
        assert self.root.get("type") == "element"


class TestIc8Pin:
    """8-pin DIP IC — auto-layout, E/W terminals."""

    def setup_method(self):
        self.comp = apply_layout(_load("ic_8pin.yaml"))
        self.root = _xml(self.comp)

    def test_terminal_count(self):
        assert len(_terminals(self.comp)) == 8

    def test_element_count(self):
        assert len(self.comp.description) == 25

    def test_geometry_multiples_of_ten(self):
        assert self.comp.width % 10 == 0
        assert self.comp.height % 10 == 0

    def test_terminals_on_correct_sides(self):
        terms = _terminals(self.comp)
        orientations = {t.orientation for t in terms}
        assert orientations == {"e", "w"}

    def test_element_informations_present(self):
        assert self.root.find("elementInformations") is not None


class TestConnector6Pin:
    """6-pin connector — auto-layout, N terminals only."""

    def setup_method(self):
        self.comp = apply_layout(_load("connector_6pin.yaml"))
        self.root = _xml(self.comp)

    def test_terminal_count(self):
        assert len(_terminals(self.comp)) == 6

    def test_element_count(self):
        assert len(self.comp.description) == 19

    def test_all_terminals_face_north(self):
        for t in _terminals(self.comp):
            assert t.orientation == "n"

    def test_geometry_multiples_of_ten(self):
        assert self.comp.width % 10 == 0
        assert self.comp.height % 10 == 0


