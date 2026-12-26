"""The agent's two tools: plain Python over the catalog.

The model picks a tool and its arguments; this code does the looking up and the checking. So a
"which products meet..." question always covers all 20 products, and every value the model sees
carries the datasheet and page it came from.
"""

from __future__ import annotations

import difflib
import re

from .catalog import NA, NOT_STATED, Catalog, Product

MEETS, UNKNOWN, FAILS, DOES_NOT_APPLY = "meets", "not stated", "fails", "does not apply"
KIND_LABEL = {"module": "module", "kit": "kit", "system": "partner system"}


# ------------------------------------------------------------------ get_product

def get_product(catalog: Catalog, name: str) -> str:
    """Every spec of one product, with sources, 'Not stated' list and caveats."""
    product, candidates = match_product(catalog, name)
    if product:
        return f"## {product.name}\n\n{product.section}"
    if candidates:
        names = "; ".join(p.name for p in candidates)
        return f"Several products match '{name}': {names}. Call get_product once for each one you need."
    names = "; ".join(p.name for p in catalog.products)
    return f"No product in the catalog matches '{name}'. The catalog has: {names}."


def match_product(catalog: Catalog, query: str) -> tuple[Product | None, list[Product]]:
    """Find a product by (part of) its name or ID. Returns (product, []) or (None, candidates)."""
    want = _compact(query)
    if not want:
        return None, []
    by_name = {p.id: _compact(p.name) for p in catalog.products}
    for p in catalog.products:  # the exact name, with or without the manufacturer, or the ID
        if want in (by_name[p.id], _compact(p.values["product_name"]), _compact(p.id)):
            return p, []
    hits = [p for p in catalog.products if want in by_name[p.id]]
    if not hits:  # the same words in another order
        words = set(_words(query)) - {"nvidia", "the", "module", "datasheet"}
        hits = [p for p in catalog.products if words and words <= set(_words(p.name))]
    if not hits:
        close = difflib.get_close_matches(want, list(by_name.values()), n=3, cutoff=0.6)
        hits = [p for p in catalog.products if by_name[p.id] in close]
    return (hits[0], []) if len(hits) == 1 else (None, hits)


def _words(text: str) -> list[str]:
    text = re.sub(r"(\d)\s+(gb)\b", r"\1\2", text.lower())
    return re.findall(r"[a-z0-9]+", text)


def _compact(text: str) -> str:
    return "".join(_words(text))


# ------------------------------------------------------------------ find_products

def find_products(catalog: Catalog, kind: str | None = None, min_ai_tops: float | None = None,
                  min_memory_gb: float | None = None, max_power_w: float | None = None,
                  supply_voltage_v: float | None = None, coldest_temp_c: float | None = None,
                  hottest_temp_c: float | None = None, fanless: bool | None = None,
                  min_poe_ports: int | None = None, min_ethernet_ports: int | None = None,
                  min_camera_inputs: int | None = None, min_ip_rating: str | None = None,
                  keyword: str | None = None, include_eol: bool = False) -> str:
    """Check every product against the requirements and sort them into three groups."""
    fanless, include_eol = _flag(fanless), _flag(include_eol)
    given = {
        "min_ai_tops": min_ai_tops, "min_memory_gb": min_memory_gb, "max_power_w": max_power_w,
        "supply_voltage_v": supply_voltage_v, "coldest_temp_c": coldest_temp_c,
        "hottest_temp_c": hottest_temp_c, "fanless": fanless or None, "min_poe_ports": min_poe_ports,
        "min_ethernet_ports": min_ethernet_ports, "min_camera_inputs": min_camera_inputs,
        "min_ip_rating": (str(min_ip_rating or "").strip().upper() or None),
        "keyword": (keyword or "").strip() or None,
    }
    text_args = ("fanless", "keyword", "min_ip_rating")
    wanted = {k: _number(v) if k not in text_args else v for k, v in given.items() if v is not None}
    kind = (kind or "").strip().lower() or None
    if kind not in (None, "module", "kit", "system"):
        kind = None
    if not wanted:
        return ("No requirements given. Pass at least one, for example supply_voltage_v=24 or "
                "coldest_temp_c=-20. The quick view in your instructions lists every product.")

    groups = {MEETS: [], UNKNOWN: [], FAILS: [], DOES_NOT_APPLY: []}
    left_out = []
    for p in catalog.products:
        if kind and p.kind != kind:
            left_out.append(p)
            continue
        results = [CHECKS[k](p, v) for k, v in wanted.items()]
        status = p.get("lifecycle_status")
        if status == "EOL" and not include_eol:
            results.append((FAILS, f"end of life (EOL){p.cite('lifecycle_status')}"))
        states = {s for s, _ in results}
        group = (FAILS if FAILS in states else DOES_NOT_APPLY if DOES_NOT_APPLY in states
                 else UNKNOWN if UNKNOWN in states else MEETS)
        lines = [f"[{s}] {text}" for s, text in results]
        if status != "EOL":
            lines.append(f"lifecycle status: {status}{p.cite('lifecycle_status')}")
        groups[group].append(f"- {p.name} ({KIND_LABEL[p.kind]}): " + "; ".join(lines))

    checked = len(catalog.products) - len(left_out)
    out = [f"Checked {checked} of {len(catalog.products)} products against: {_describe(kind, wanted)}."]
    if left_out:
        counts = {}
        for p in left_out:
            counts[KIND_LABEL[p.kind]] = counts.get(KIND_LABEL[p.kind], 0) + 1
        out.append(f"Not checked, because they are not a {KIND_LABEL[kind]}: "
                   + ", ".join(f"{n} {k}{'s' if n > 1 else ''}" for k, n in counts.items()) + ".")
    titles = [(MEETS, "MEETS EVERY REQUIREMENT"), (UNKNOWN, "CANNOT BE CONFIRMED (a spec is not stated)"),
              (FAILS, "DOES NOT MEET"), (DOES_NOT_APPLY, "REQUIREMENT DOES NOT APPLY TO THIS KIND OF PRODUCT")]
    for key, title in titles:
        out.append(f"\n{title}: {len(groups[key])}")
        out.extend(groups[key] or ["- none"])
    return "\n".join(out)


def _flag(value) -> bool:
    """A yes/no argument; models sometimes send "false" as a string."""
    if isinstance(value, str):
        return value.strip().lower() in ("true", "yes", "1")
    return bool(value)


def _number(value):
    if isinstance(value, (int, float)):
        return value
    match = re.search(r"-?\d+(?:\.\d+)?", str(value).replace("−", "-"))
    return float(match.group()) if match else value


def _describe(kind, wanted) -> str:
    parts = [f"kind {KIND_LABEL[kind]}"] if kind else []
    words = {
        "min_ai_tops": "AI performance at least {} TOPS", "min_memory_gb": "memory at least {} GB",
        "max_power_w": "power at most {} W", "supply_voltage_v": "power input covers {} V",
        "coldest_temp_c": "operates at {} °C", "hottest_temp_c": "operates at {} °C",
        "fanless": "fanless", "min_poe_ports": "at least {} PoE ports",
        "min_ethernet_ports": "at least {} Ethernet ports", "min_camera_inputs": "at least {} camera inputs",
        "min_ip_rating": "IP rating {} or better", "keyword": "mentions '{}'",
    }
    parts += [words[k].format(_fmt(v)) for k, v in wanted.items()]
    return "; ".join(parts)


def _fmt(value) -> str:
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def _is_num(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _temperature(p: Product) -> str:
    low, high, note = p.get("operating_temp_min_c"), p.get("operating_temp_max_c"), p.get("operating_temp_note")
    text = f"operating temperature {_fmt(low)} to {_fmt(high)} °C"
    if note not in (NOT_STATED, NA, None, ""):
        text += f" ({note})"
    return text + p.cite("operating_temp_min_c")


# Each check returns (status, text). The text always quotes the value and its source.

def _ai(p: Product, wanted):
    base, sup, fp4 = p.get("ai_perf_tops"), p.get("ai_perf_tops_super"), p.get("fp4_tflops")
    basis = p.get("ai_perf_basis")
    basis = f", basis: {basis}" if basis not in (NOT_STATED, NA, None) else ", basis not stated"
    if _is_num(base) and base >= wanted:
        return MEETS, f"AI performance {_fmt(base)} TOPS{p.cite('ai_perf_tops')}{basis}"
    if _is_num(sup) and sup >= wanted:
        return MEETS, (f"AI performance {_fmt(sup)} TOPS in Super mode only{p.cite('ai_perf_tops_super')}, "
                       f"base {_fmt(base)} TOPS{basis}")
    if _is_num(base):
        extra = f", Super mode {_fmt(sup)} TOPS" if _is_num(sup) else ""
        return FAILS, f"AI performance {_fmt(base)} TOPS{p.cite('ai_perf_tops')}{extra}{basis}"
    if _is_num(fp4):
        return UNKNOWN, (f"AI performance in TOPS not stated; FP4 {_fmt(fp4)} TFLOPS{p.cite('fp4_tflops')}, "
                         "which is not comparable with TOPS")
    return UNKNOWN, "AI performance not stated"


def _memory(p: Product, wanted):
    value = p.get("memory_gb")
    if not _is_num(value):
        return UNKNOWN, "memory not stated"
    return (MEETS if value >= wanted else FAILS), f"memory {_fmt(value)} GB{p.cite('memory_gb')}"


def _power(p: Product, wanted):
    low, high = p.get("power_min_w"), p.get("power_max_w")
    if _is_num(low) and _is_num(high):
        text = f"power envelope {_fmt(low)}–{_fmt(high)} W{p.cite('power_min_w')}"
        if high <= wanted:
            return MEETS, text
        if low <= wanted:
            return UNKNOWN, f"{text}: stays within {_fmt(wanted)} W only in a lower power mode"
        return FAILS, text
    most = p.get("max_power_consumption_w")
    if _is_num(most):
        return (MEETS if most <= wanted else FAILS), f"max power consumption {_fmt(most)} W{p.cite('max_power_consumption_w')}"
    return UNKNOWN, "power not stated"


def _supply(p: Product, volts):
    low, high = p.get("input_voltage_min_v"), p.get("input_voltage_max_v")
    if low == NA:
        return DOES_NOT_APPLY, "power input does not apply: a module is powered by its carrier board"
    if not (_is_num(low) and _is_num(high)):
        return UNKNOWN, "power input not stated"
    text = f"power input {_fmt(low)}–{_fmt(high)} V{p.cite('input_voltage_min_v')}"
    return (MEETS if low <= volts <= high else FAILS), text


def _cold(p: Product, degrees):
    low = p.get("operating_temp_min_c")
    if low == NA:
        return DOES_NOT_APPLY, "operating temperature does not apply: module datasheets give chip limits, not an operating range"
    if not _is_num(low):
        return UNKNOWN, "operating temperature not stated"
    return (MEETS if low <= degrees else FAILS), _temperature(p)


def _hot(p: Product, degrees):
    high = p.get("operating_temp_max_c")
    if high == NA:
        return DOES_NOT_APPLY, "operating temperature does not apply: module datasheets give chip limits, not an operating range"
    if not _is_num(high):
        return UNKNOWN, "operating temperature not stated"
    return (MEETS if high >= degrees else FAILS), _temperature(p)


def _fanless(p: Product, _wanted):
    value = p.get("cooling")
    if value == NA:
        return DOES_NOT_APPLY, "cooling does not apply to a bare module"
    if value in (NOT_STATED, None):
        return UNKNOWN, "cooling not stated"
    text = f"cooling: {value}{p.cite('cooling')}"
    note = str(p.get("operating_temp_note"))
    if "airflow" in note.lower():
        text += f", but its temperature rating says '{note}'"
    return (MEETS if "fanless" in str(value).lower() else FAILS), text


def _poe(p: Product, wanted):
    count, flag = p.get("poe_ports"), p.get("poe")
    if count == NA:
        return DOES_NOT_APPLY, "PoE does not apply to a bare module"
    if _is_num(count):
        return (MEETS if count >= wanted else FAILS), f"PoE ports: {_fmt(count)}{p.cite('poe_ports')}"
    if flag == "Yes":
        return UNKNOWN, f"PoE: Yes{p.cite('poe')}, but the number of PoE ports is not stated"
    if flag == "No":
        return FAILS, f"PoE: No{p.cite('poe')}"
    return UNKNOWN, "PoE not stated"


def _ethernet(p: Product, wanted):
    count = p.get("ethernet_ports")
    if count == NA:
        return DOES_NOT_APPLY, "Ethernet ports do not apply"
    if not _is_num(count):
        return UNKNOWN, "number of Ethernet ports not stated"
    return (MEETS if count >= wanted else FAILS), f"Ethernet ports: {_fmt(count)}{p.cite('ethernet_ports')}"


def _cameras(p: Product, wanted):
    kinds = [("gmsl_camera_inputs", "GMSL"), ("mipi_csi_camera_inputs", "MIPI CSI-2")]
    values = [(p.get(col), label, col) for col, label in kinds]
    if all(v == NA for v, _, _ in values):
        return DOES_NOT_APPLY, "camera inputs do not apply"
    stated = [(v, label, col) for v, label, col in values if _is_num(v)]
    if not stated:
        return UNKNOWN, "camera inputs not stated (cameras could still connect over USB or Ethernet)"
    total = sum(v for v, _, _ in stated)
    text = "camera inputs: " + ", ".join(f"{_fmt(v)} {label}{p.cite(col)}" for v, label, col in stated)
    if total >= wanted:
        return MEETS, text
    missing = [label for v, label, _ in values if v == NOT_STATED]
    if missing:
        return UNKNOWN, text + f"; {' and '.join(missing)} inputs not stated"
    return FAILS, text


def _ip(p: Product, wanted):
    """IP ratings compare digit by digit: IP67 covers IP65, IP54 does not cover IP65."""
    value = p.get("ip_rating")
    if value == NA:
        return DOES_NOT_APPLY, "IP rating does not apply to a bare module"
    have, need = _ip_digits(value), _ip_digits(wanted)
    if need is None:
        return UNKNOWN, f"'{wanted}' is not an IP rating like IP65"
    if have is None:
        return UNKNOWN, "IP rating not stated"
    ok = have[0] >= need[0] and have[1] >= need[1]
    return (MEETS if ok else FAILS), f"IP rating: {value}{p.cite('ip_rating')}"


def _ip_digits(value):
    match = re.search(r"IP\s*(\d)(\d)", str(value).upper())
    return (int(match.group(1)), int(match.group(2))) if match else None


# Mounting is left out: "rail" would match "DIN rail".
SEARCHED = ["application_domains", "certifications", "functional_safety", "product_line", "compatible_with",
            "ip_rating", "summary"]


def _keyword(p: Product, words):
    alternatives = [w.strip() for w in re.split(r",|\bor\b|/", str(words)) if w.strip()]
    for column in SEARCHED:
        value = p.get(column)
        if not isinstance(value, str) or value in (NOT_STATED, NA):
            continue
        for word in alternatives:
            if word.lower().replace(" ", "") in value.lower().replace(" ", ""):
                return MEETS, f"'{word}' appears in {p.labels.get(column, column)}: {value}{p.cite(column)}"
    return UNKNOWN, f"'{words}' is not mentioned in its datasheet"


CHECKS = {
    "min_ai_tops": _ai, "min_memory_gb": _memory, "max_power_w": _power, "supply_voltage_v": _supply,
    "coldest_temp_c": _cold, "hottest_temp_c": _hot, "fanless": _fanless, "min_poe_ports": _poe,
    "min_ethernet_ports": _ethernet, "min_camera_inputs": _cameras, "min_ip_rating": _ip, "keyword": _keyword,
}


# ------------------------------------------------------------------ tool definitions for the model

TOOL_SPECS = [
    {
        "type": "function",
        "function": {
            "name": "get_product",
            "description": ("Every spec of one product, each with its datasheet file and page, plus the specs its "
                            "datasheet does not state and any caveats. Use it for spec questions, comparisons "
                            "(call it once per product) and before recommending a product."),
            "parameters": {
                "type": "object",
                "properties": {"name": {"type": "string", "description": "Product name, e.g. 'Jetson Orin NX 16GB' or 'Vecow EAC-2100'"}},
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "find_products",
            "description": ("Check every product in the catalog against the customer's requirements. Returns three "
                            "groups: meets every requirement, cannot be confirmed (a spec is not stated), does not "
                            "meet. End-of-life products count as not meeting. Pass only the requirements the "
                            "customer gave."),
            "parameters": {
                "type": "object",
                "properties": {
                    "kind": {"type": "string", "enum": ["module", "kit", "system"],
                             "description": "module = bare compute module; kit = NVIDIA developer or board kit; system = partner edge AI system (a complete box)"},
                    "min_ai_tops": {"type": "number", "description": "Minimum AI performance in TOPS"},
                    "min_memory_gb": {"type": "number", "description": "Minimum memory in GB"},
                    "max_power_w": {"type": "number", "description": "Maximum power the product may draw, in W"},
                    "supply_voltage_v": {"type": "number", "description": "Supply voltage the product must accept, in V, e.g. 24"},
                    "coldest_temp_c": {"type": "number", "description": "Coldest ambient temperature it must operate at, in °C, e.g. -20"},
                    "hottest_temp_c": {"type": "number", "description": "Hottest ambient temperature it must operate at, in °C, e.g. 70"},
                    "fanless": {"type": "boolean", "description": "true if it must be fanless"},
                    "min_poe_ports": {"type": "integer", "description": "Minimum number of PoE ports, e.g. for PoE cameras"},
                    "min_ethernet_ports": {"type": "integer", "description": "Minimum number of Ethernet ports"},
                    "min_camera_inputs": {"type": "integer", "description": "Minimum number of GMSL or MIPI CSI-2 camera inputs"},
                    "min_ip_rating": {"type": "string", "description": "Minimum ingress protection rating, e.g. 'IP65'"},
                    "keyword": {"type": "string", "description": "Word to look for in application domains, certifications and the summary, e.g. 'railway', 'medical', 'EN50155'. Separate alternatives with commas: 'railway, rail, train'"},
                    "include_eol": {"type": "boolean", "description": "true only if the customer explicitly wants end-of-life products too"},
                },
            },
        },
    },
]


def run_tool(catalog: Catalog, name: str, arguments: dict) -> str:
    """Run a tool call from the model. Bad arguments come back as text the model can correct."""
    arguments = arguments or {}
    try:
        if name == "get_product":
            return get_product(catalog, str(arguments.get("name", "")))
        if name == "find_products":
            allowed = find_products.__code__.co_varnames[1:find_products.__code__.co_argcount]
            unknown = sorted(set(arguments) - set(allowed))
            result = find_products(catalog, **{k: v for k, v in arguments.items() if k in allowed})
            return result + (f"\n(Ignored unknown arguments: {', '.join(unknown)}.)" if unknown else "")
    except (TypeError, ValueError) as error:
        return f"The {name} call failed: {error}. Check the arguments and try again."
    return f"There is no tool called {name}. Use get_product or find_products."
