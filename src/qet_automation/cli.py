from __future__ import annotations

from pathlib import Path
from typing import Optional

import typer
import yaml
from pydantic import ValidationError

from .generator import generate_elem
from .layout import apply_layout
from .models import ComponentDefinition

app = typer.Typer(name="qet", help="QElectroTech automation tools.", add_completion=False)


def _load(yaml_file: Path) -> ComponentDefinition:
    if not yaml_file.exists():
        typer.echo(f"Error: {yaml_file} not found.", err=True)
        raise typer.Exit(1)
    raw = yaml.safe_load(yaml_file.read_text(encoding="utf-8"))
    try:
        return ComponentDefinition.model_validate(raw)
    except ValidationError as exc:
        typer.echo(f"Invalid component definition:\n{exc}", err=True)
        raise typer.Exit(1)


@app.command()
def generate(
    yaml_file: Path = typer.Argument(..., help="YAML component definition file."),
    output: Optional[Path] = typer.Option(
        None, "-o", "--output", help="Output .elem file or directory (default: same location as input)."
    ),
) -> None:
    """Generate a QElectroTech .elem file from a YAML component definition."""
    comp = _load(yaml_file)

    if output is None:
        out_path = yaml_file.with_suffix(".elmt")
    elif output.is_dir():
        out_path = output / yaml_file.with_suffix(".elmt").name
    else:
        out_path = output

    out_path.write_text(generate_elem(comp), encoding="utf-8")
    typer.echo(f"Generated: {out_path}")


@app.command()
def validate(
    yaml_file: Path = typer.Argument(..., help="YAML component definition file to validate."),
) -> None:
    """Validate a YAML component definition without generating output."""
    comp = apply_layout(_load(yaml_file))
    terminal_count = sum(1 for el in comp.description if el.type == "terminal")
    typer.echo(f"OK  {yaml_file.name}  ({terminal_count} terminals, {len(comp.description)} elements)")


def main() -> None:
    app()
