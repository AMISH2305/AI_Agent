"""Load the catalog schema (schema.yaml) and match datasheet labels to fields."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

SCHEMA_PATH = Path(__file__).with_name("schema.yaml")
CATEGORIES = ("module", "kit", "system")


@dataclass(frozen=True)
class Field:
    id: str
    label: str
    group: str
    type: str = "text"
    unit: str | None = None
    labels: tuple[str, ...] = ()
    source: str = "table"  # "from" in the YAML: where the value comes from if no table row gives it
    applies_to: tuple[str, ...] = CATEGORIES
    core: tuple[str, ...] = ()  # categories for which a missing value is reported
    catalog: bool = True
    columns: tuple[str, ...] = ()
    column_labels: tuple[str, ...] = ()
    why: str = ""

    @property
    def out_columns(self) -> tuple[str, ...]:
        """Column names this field writes: two for ranges and connectors, else one."""
        return self.columns or (self.id,)

    def column_label(self, column: str) -> str:
        if self.columns and self.column_labels:
            return self.column_labels[self.columns.index(column)]
        return self.label


def norm_label(text: str) -> str:
    """Compare labels without case or spacing differences."""
    return " ".join(text.lower().split())


class Schema:
    def __init__(self, groups: dict, fields: list[Field]):
        self.groups = groups
        self.fields = fields
        self.by_id = {f.id: f for f in fields}
        self.by_column = {c: f for f in fields for c in f.out_columns}
        self._by_label: dict[str, Field] = {}
        for f in fields:
            if f.group not in groups:
                raise ValueError(f"field {f.id}: unknown group {f.group!r}")
            for label in f.labels:
                key = norm_label(label)
                if key in self._by_label:
                    raise ValueError(f"label {label!r} is mapped to two fields")
                self._by_label[key] = f

    def match(self, label: str) -> Field | None:
        """Return the field a datasheet label feeds, or None if the label is unknown."""
        return self._by_label.get(norm_label(label))

    def catalog_columns(self) -> list[str]:
        return [c for f in self.fields if f.catalog for c in f.out_columns]

    def field_for(self, column: str) -> Field:
        return self.by_column[column]

    def label(self, column: str) -> str:
        """The column's heading in the Catalog sheet: 'ai_perf_tops' -> 'AI performance, base (TOPS)'."""
        return self.field_for(column).column_label(column)


def _core(raw: dict) -> tuple[str, ...]:
    """core: true means every category the field applies to; a list names the categories."""
    core = raw.get("core", False)
    if core is True:
        return tuple(raw.get("applies_to", CATEGORIES))
    return tuple(core or ())


def load_schema(path: Path = SCHEMA_PATH) -> Schema:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    fields = []
    for raw in data["fields"]:
        fields.append(
            Field(
                id=raw["id"],
                label=raw.get("label", raw["id"]),
                group=raw["group"],
                type=raw.get("type", "text"),
                unit=raw.get("unit"),
                labels=tuple(raw.get("labels", ())),
                source=raw.get("from", "table"),
                applies_to=tuple(raw.get("applies_to", CATEGORIES)),
                core=_core(raw),
                catalog=bool(raw.get("catalog", True)),
                columns=tuple(raw.get("columns", ())),
                column_labels=tuple(raw.get("column_labels", ())),
                why=raw.get("why", ""),
            )
        )
    return Schema(data["groups"], fields)
