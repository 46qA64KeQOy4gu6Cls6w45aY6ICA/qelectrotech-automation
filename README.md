# qelectrotech-automation

## Disclaimer
This project was largely generated automatically by a Sonnet 4.6 model. I only intend on testing and updating it manually to the extent required to enable productivity when making electrical schematics for my personal projects.

I was curious to see how the latest general purpose models performed for general data transformation tasks and this is the result.

Buyer beware. There are no Gods here.

## Summary
Tooling for generating and maintaining [QElectroTech](https://qelectrotech.org) element files (`.elmt`) from YAML definitions. Instead of hand-editing XML, you define a component in a YAML file and run a command to produce the `.elmt` file QElectroTech expects.

## Setup

Requires [uv](https://docs.astral.sh/uv/getting-started/installation/).

```
git clone <repo>
cd qelectrotech-automation
uv sync
```

`uv sync` will install Python 3.11 if you don't have it and create a virtualenv with all dependencies. After that, the `qet` CLI is available via `uv run qet`.

## Usage

```
uv run qet generate path/to/component.yaml
```

This writes a `.elmt` file next to the YAML. Use `-o` to write somewhere else:

```
uv run qet generate path/to/component.yaml -o output/dir/
uv run qet generate path/to/component.yaml -o specific/path.elmt
```

To check that a YAML file is valid without writing anything:

```
uv run qet validate path/to/component.yaml
```

See the `examples/` folder for complete working examples.

## Tests

```
uv run pytest tests/
```

The test suite in `tests/test_examples.py` runs end-to-end against every YAML file in `examples/`. For each example it checks schema validation, XML well-formedness, required structural elements, and geometry sanity. Per-example tests also assert specific element counts, terminal orientations, and XML attribute values.

## YAML schema

### Component metadata

```yaml
name: "My Component"       # single-language name (uses lang below)
lang: en                   # language code for `name`, default: en

# For multi-language names, use `names` instead of `name`/`lang`:
names:
  en: "My Component"
  fr: "Mon composant"
  de: "Mein Bauteil"

width: 110                 # bounding box width (pixels)
height: 140                # bounding box height (pixels)
hotspot_x: 55              # attachment point x (usually centre of bounding box)
hotspot_y: 66              # attachment point y
uuid: "xxxxxxxx-..."       # optional — auto-generated if absent; pin it to keep .elmt stable across regenerations
version: "0.90"            # optional, default: "0.90"
link_type: simple          # optional, default: simple
                           # other values: terminal, master, slave, previous_report, next_report
informations: ""           # optional free-text field (author, licence, notes)

# Info fields exposed in QET's element properties panel.
# Empty list (default) → <elementInformations/>.
# null (~) → omit the element entirely (needed for pre-v0.80 elements).
element_informations:
  - label
  - comment

# Optional; used by master/slave elements for QET's contact cross-reference table.
# Omit entirely for simple/terminal elements.
kind_informations:
  - name: type             # common keys: type, state, number, tempoType
    value: coil            # coil for master elements; simple/power for contacts
  # slave contacts also carry state (NO/NC/SW) and number:
  # - {name: state, value: "NO", show: 1}
  # - {name: number, value: "1", show: 1}
```

### description

The `description` list defines the geometry. Each entry has a `type` field that determines which element it is.

**rect**
```yaml
- type: rect
  x: -50
  y: -60
  width: 100
  height: 120
  rx: 0          # optional corner radius x
  ry: 0          # optional corner radius y
  antialias: false
  style:
    line_style: normal    # normal | dashed
    line_weight: normal   # normal | thin | none | hight | eleve
    filling: none         # none | white | black
    color: black
```

All `style` fields are optional and default to the values shown above. `hight` and `eleve` are QElectroTech's internal names for heavy/elevated line weights.

**line**
```yaml
- type: line
  x1: -10
  y1: 0
  x2: 10
  y2: 0
  end1: none     # none | simple | triangle | circle | diamond
  end2: none
  length1: 1.5
  length2: 1.5
  antialias: false
  style: ...
```

**circle**
```yaml
- type: circle
  x: 0           # upper-left corner of the bounding square
  y: 0
  diameter: 20
  antialias: false
  style: ...
```

**ellipse**
```yaml
- type: ellipse
  x: 0
  y: 0
  width: 30
  height: 20
  antialias: false
  style: ...
```

**arc**
```yaml
- type: arc
  x: 0
  y: 0
  width: 20
  height: 20
  start: 0       # starting angle in degrees; 0 = 3 o'clock
  angle: 90      # sweep in degrees (negative = clockwise)
  antialias: false
  style: ...
```

**polygon**
```yaml
- type: polygon
  points:
    - [0, 0]
    - [10, 20]
    - [20, 0]
  closed: true   # optional, default true; set false for an open polyline
  antialias: false
  style: ...
```

**text** — static, non-editable label
```yaml
- type: text
  x: -25
  y: 45
  text: "R2"
  rotation: 0              # optional, degrees, default 0
  color: "#000000"         # optional, default "#000000"
  font: "Sans Serif,7,-1,5,50,0,0,0,0,0"   # Qt font string (v0.80+)
  # Use `size` instead of `font` for pre-v0.80 elements — they are mutually
  # exclusive in output; if `size` is set it takes precedence over `font`.
  size: 7
```

**dynamic_text** — modern editable/info-linked label (v0.80+, recommended for new elements)
```yaml
- type: dynamic_text
  x: 7
  y: -11.5
  z: 3                     # draw order; higher = on top
  rotation: 0
  font: "Sans Serif,9,-1,5,50,0,0,0,0,0"
  halignment: AlignLeft    # AlignLeft | AlignRight | AlignCenter
  valignment: AlignTop     # AlignTop | AlignBottom | AlignCenter
  frame: false
  text_width: -1           # -1 = auto
  text_from: ElementInfo   # UserText | ElementInfo | CompositeText
  text: ""                 # static content (used when text_from=UserText)
  info_name: label         # info field to display (used when text_from=ElementInfo)
  keep_visual_rotation: true   # optional; omit (or set ~) to suppress the attribute
                               # entirely — required for pre-v0.90 compatibility
  uuid: "xxxxxxxx-..."     # optional
```

**input** — older editable text field (pre-v0.80, still common in the standard library)
```yaml
- type: input
  x: 5
  y: 2.55
  text: "_"
  size: 9
  rotate: false
  tagg: label              # optional; links to an element info field.
                           # use the string "none" (not YAML null) to explicitly
                           # mark an input as unlinked, matching the standard library convention.
```

**terminal**
```yaml
- type: terminal
  name: R1                 # optional; omit for older-format elements
  x: -30
  y: 65
  orientation: s           # n | s | e | w
  terminal_type: Generic   # optional; omit for older-format elements
  uuid: "xxxxxxxx-..."     # optional; omit for older-format elements
```

### Auto-layout

When you don't know the terminal positions up front, use a `layout` section instead of specifying `width`, `height`, `hotspot_x`, `hotspot_y`, and `description` manually. The tool computes the smallest body that fits all pin labels without overlap and places terminals evenly along each side.

```yaml
name: "IC 8-pin DIP (generic)"
lang: en
version: "0.90"
link_type: simple
element_informations:
  - label
  - comment

layout:
  terminals:
    w: [IN+, IN-, VS+, VS-]   # left side
    e: [OUT, NC, CLK, CS]     # right side
    # sides with no terminals can be omitted entirely
  config:
    font_size: 7    # pt; drives minimum spacing between terminals
    margin: 10      # px inset from body edge to outermost terminal
  terminal_type: Generic
  include_labels: true   # set false to omit pin-name text elements
```

You can mix `layout` with a hand-authored `description` list — any elements in `description` are included verbatim before the auto-generated geometry.

**How spacing is calculated**

Labels on N/S sides are rendered rotated 90°, so adjacent labels in the horizontal direction each occupy one font line-height (~9 px at 7 pt). Labels on E/W sides are horizontal, so adjacent labels in the vertical direction each occupy the same line-height. In both cases the minimum spacing between terminals is `max(10, line_height + 2)` px.

Body width is the larger of:
- enough horizontal room to space out the N or S terminals with margin on each side
- enough width to contain the longest E/W label text inside the body on both sides

Body height follows the same logic with the axes swapped.

### UUIDs

QElectroTech uses UUIDs to identify elements and terminals so that conductors in a diagram can reference them persistently. If you omit `uuid` from the component or any terminal, a new UUID is generated each time you run `generate`. This is fine for first-time generation, but it will break existing diagrams that reference those elements by UUID.

The recommended approach is to run `generate` once, copy the UUIDs from the generated `.elmt` back into your YAML, and keep them there. The `.elmt` file then becomes a derived artifact you can regenerate at will without affecting any diagrams that use it.
