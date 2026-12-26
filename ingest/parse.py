"""Turn printed spec values ("15–40 W", "1,792", "-20 °C") into typed values.

Pure functions with no PDF access, so every rule can be unit-tested on its own.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

NUM = r"[-+]?\d[\d,]*(?:\.\d+)?"
_NUM_RE = re.compile(NUM)
# A range is two numbers joined by an en dash, hyphen, tilde or "to": "15–40", "40-130", "-20~60", "-25 to +80".
_RANGE_RE = re.compile(rf"({NUM})\s*(?:–|-|~|to)\s*({NUM})")

YES = {"yes", "y", "true", "supported", "✓"}
NO = {"no", "n", "false", "not supported", "none"}

# Words allowed next to the number for each unit. Anything else is flagged.
UNIT_WORDS = {
    "W": {"w"},
    "V": {"v", "vdc"},
    "GB": {"gb"},
    "GB/s": {"gb/s"},
    "TOPS": {"tops"},
    "TFLOPS": {"tflops"},
    "g": {"g"},
    "USD": {"usd", "$"},
}


@dataclass
class Parsed:
    values: dict = field(default_factory=dict)  # column -> typed value
    warnings: list = field(default_factory=list)


def clean(text: str) -> str:
    """Unify non-breaking spaces, the Unicode minus sign and runs of whitespace."""
    text = (text or "").replace("\u00a0", " ").replace("\u2212", "-")
    return " ".join(text.split())


def as_number(token: str) -> int | float:
    """'1,792' -> 1792, '204.8' -> 204.8, '+80' -> 80. Assumes comma thousands separators."""
    value = float(token.replace(",", "").lstrip("+"))
    return int(value) if value.is_integer() else value


def first_number(text: str) -> int | float | None:
    match = _NUM_RE.search(text)
    return as_number(match.group()) if match else None


def numbers_in(text: str) -> list[float]:
    """Every number printed in a string, ignoring signs (a hyphen may be a range dash)."""
    return [abs(float(as_number(m))) for m in _NUM_RE.findall(text)]


def parse_range(text: str):
    """Return (low, high) for '15–40 W', '-25 to +80', or (v, v) for a single number."""
    match = _RANGE_RE.search(text)
    if match:
        return as_number(match.group(1)), as_number(match.group(2)), False
    value = first_number(text)
    if value is None:
        return None
    return value, value, True


def parse_speed(text: str) -> int | float | None:
    """'1GbE' -> 1, '25GbE' -> 25, '100Gb/s' -> 100, 'GbE' or 'GigE' -> 1, '100 Mbps' -> 0.1 (Gb/s)."""
    match = re.search(r"(\d+(?:\.\d+)?)?\s*(G|M)(?:bE|b/s|bps|igE)", text)
    if not match:
        return None
    value = float(match.group(1)) if match.group(1) else 1.0
    if match.group(2) == "M":
        value /= 1000
    return int(value) if value.is_integer() else value


def normalize_basis(text: str) -> str:
    """'INT8 TOPS (sparse, Base)' -> 'INT8 TOPS, sparse'; 'INT8 TOPS' -> 'INT8 TOPS, sparsity not stated'."""
    precision = re.search(r"\b(INT8|INT4|FP4|FP8|FP16)\b", text, re.I)
    unit = re.search(r"\b(TOPS|TFLOPS)\b", text, re.I)
    if re.search(r"\bsparse\b", text, re.I):
        sparsity = "sparse"
    elif re.search(r"\bdense\b", text, re.I):
        sparsity = "dense"
    else:
        sparsity = "sparsity not stated"
    head = " ".join(m.group(1).upper() for m in (precision, unit) if m)
    return f"{head}, {sparsity}" if head else clean(text)


def check_unit(unit: str | None, text: str, parsed: Parsed) -> None:
    """Flag a printed unit that is not the one the field expects (for example TFLOPS in a TOPS field)."""
    if not unit:
        return
    rest = _NUM_RE.sub(" ", text)
    words = {w.lower() for w in re.findall(r"[A-Za-z$/]+", rest)} - {"to"}
    allowed = UNIT_WORDS.get(unit, {unit.lower()})
    if words and not words <= allowed:
        parsed.warnings.append(f"unexpected unit in {text!r} (expected {unit})")


def parse_value(fld, raw: str) -> Parsed:
    """Parse one printed value for a schema field. Returns typed values per column, plus warnings."""
    text = clean(raw)
    parsed = Parsed()
    kind = fld.type

    if kind == "text":
        parsed.values[fld.id] = text

    elif kind == "list":
        items = [s.strip() for s in re.split(r"[;,]", text) if s.strip()]
        parsed.values[fld.id] = ", ".join(items)

    elif kind in ("number", "integer"):
        value = first_number(text)
        if value is None:
            parsed.warnings.append(f"no number in {raw!r}")
        elif kind == "integer" and not float(value).is_integer():
            parsed.warnings.append(f"expected a whole number in {raw!r}")
            parsed.values[fld.id] = value
        else:
            parsed.values[fld.id] = int(value) if kind == "integer" else value
        check_unit(fld.unit, text, parsed)

    elif kind == "range":
        result = parse_range(text)
        if result is None:
            parsed.warnings.append(f"no number in {raw!r}")
        else:
            low, high, single = result
            if single:
                parsed.warnings.append(f"single value {raw!r}, not a range")
            if low > high:
                parsed.warnings.append(f"range {raw!r} has min above max")
            low_col, high_col = fld.out_columns
            parsed.values[low_col], parsed.values[high_col] = low, high
        check_unit(fld.unit, text, parsed)

    elif kind == "bool":
        low = text.lower()
        if low in YES:
            parsed.values[fld.id] = True
        elif low in NO:
            parsed.values[fld.id] = False
        else:
            parsed.warnings.append(f"not a yes/no value: {raw!r}")
            parsed.values[fld.id] = text

    elif kind == "temperature":
        match = re.search(rf"({NUM})\s*°?\s*([CF])\b", text)
        if not match:
            parsed.warnings.append(f"no °C or °F temperature in {raw!r}")
        else:
            value = as_number(match.group(1))
            if match.group(2) == "F":
                value = round((value - 32) * 5 / 9, 1)
                parsed.warnings.append(f"converted {raw!r} from °F")
            parsed.values[fld.id] = value

    elif kind == "speed":
        value = parse_speed(text)
        if value is None:
            parsed.warnings.append(f"no network speed in {raw!r}")
        else:
            parsed.values[fld.id] = value

    elif kind == "connector":
        # "699-pin B2B (100x87mm)" -> connector "699-pin B2B", size "100 × 87"
        connector_col, size_col = fld.out_columns
        match = re.fullmatch(r"(.+?)\s*\(\s*(\d+(?:\.\d+)?)\s*[x×]\s*(\d+(?:\.\d+)?)\s*mm\s*\)", text)
        if match:
            parsed.values[connector_col] = match.group(1)
            parsed.values[size_col] = f"{match.group(2)} × {match.group(3)}"
        else:
            parsed.values[connector_col] = text
            parsed.warnings.append(f"no module size found in {raw!r}")

    elif kind == "dimensions":
        sizes = re.findall(r"\d+(?:\.\d+)?", text)
        if len(sizes) == 3 and re.search(r"\bmm\b", text):
            parsed.values[fld.id] = " × ".join(sizes)
        else:
            parsed.values[fld.id] = text
            parsed.warnings.append(f"dimensions not in 'a × b × c mm' form: {raw!r}")

    elif kind == "basis":
        parsed.values[fld.id] = normalize_basis(text)

    else:
        raise ValueError(f"field {fld.id}: unknown type {kind!r}")

    return parsed
