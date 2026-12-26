"""Rules for the one-line summary printed under each datasheet title.

The spec table is the authority. Each rule below finds one claim in the summary and returns it
as a Claim. The build step then does one of two things with it:

  fill  - if the table does not give that column, the claim fills it (marked "summary" in
          Sources, with the exact words as evidence);
  check - if the table does give it, the two are compared and a mismatch goes to the Review sheet.

Notes are qualifiers a person should see (a feature marked optional). Compatibility statements
("pin-compatible with ...") are parsed separately, because they point at other catalog rows.

Regular expressions only. Summaries are marketing sentences, so each rule is narrow and keeps
the text it matched.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .parse import as_number, normalize_basis

CPU_RE = re.compile(r"(?:dual-Denver \+ )?\d+-core (?:Arm )?(?:Cortex-A\w+|Carmel|Neoverse-\w+|Denver)")
ARCH_RE = re.compile(r"\b(Maxwell|Pascal|Volta|Ampere|Blackwell)\b")
# 'for physical AI/humanoid robotics' names a target application; 'for custom carrier boards' does not.
USE_RE = re.compile(r"\bfor ([\w/ -]+?)(?= built on\b| with\b|[;,.(]|$)")
DOMAIN_RE = re.compile(r"\b(?:robot\w*|physical AI|edge AI|IoT|vision|automation|medical|railway|retail|"
                       r"agricultur\w*|drones?|humanoid\w*|smart cit\w+|transport\w*)\b", re.I)

# Ethernet ports, or the Ethernet interfaces of a module, when the summary gives a count.
# Links behind an SFP/QSFP cage ("QSFP28 4x25GbE") are not counted: cages have their own column.
ETHERNET_PATTERNS = [
    r"\b(\d+)x\s*RJ45\b",  # "2x RJ45"
    r"\b(\d+)\s*GigE\b",  # "4 GigE LAN"
    r"(?<!QSFP28 )(?<!SFP28 )(?<!SFP\+ )\b(\d+)x\s*(?:\d+\s*)?GbE\b",  # "1x GbE + 2x GbE", "4x 25GbE"
    r"\b()\d+(?:\.\d+)?\s*GbE RJ45\b",  # "5GbE RJ45": one port
]


@dataclass
class Claim:
    columns: tuple  # the claim is about one of these columns (a pair of columns for a range)
    value: object
    snippet: str  # the summary text it came from
    mode: str = "equal"  # equal, contains, present (Yes or a count of at least 1), items, keys, numbers
    fill: object = None  # value to write when the table leaves the column empty; None: check only
    check: bool = True  # False: a statement too vague to contradict the table (fill only)
    counted: bool = False  # counted or added up from the words ('dual', '1x GbE + 2x GbE'), so not printed

    @property
    def column(self) -> str | None:
        """The single column a claim can fill, or None when it could be one of several."""
        only = self.columns[0] if len(self.columns) == 1 else None
        return only if isinstance(only, str) else None


@dataclass
class Note:
    column: str
    text: str
    snippet: str
    severity: str = "info"  # warning: quoting the value without the qualifier would mislead


@dataclass
class Compat:
    names: list  # products or product lines named, e.g. ["AGX Orin"] or ["Orin NX", "Orin Nano"]
    relation: str  # "form-factor and pin-compatible", "pin-compatible" or "carrier"
    text: str  # value for the compatible_with column
    snippet: str


def _snip(match: re.Match) -> str:
    return match.group(0).strip(" ,;.")


def ethernet_count(summary: str) -> tuple[int, str] | None:
    """'2x RJ45' -> 2, '4 GigE LAN' -> 4, '1x GbE + 2x GbE PoE PSE' -> 3, '4x 25GbE' -> 4, '5GbE RJ45' -> 1."""
    total, parts = 0, []
    for pattern in ETHERNET_PATTERNS:
        for m in re.finditer(pattern, summary):
            total += int(m.group(1)) if m.group(1) else 1
            parts.append(_snip(m))
    return (total, ", ".join(parts)) if parts else None


def summary_claims(summary: str) -> list[Claim]:
    s = summary
    claims: list[Claim] = []

    def add(columns, value, match, mode="equal", fill=None, check=True, counted=False):
        snippet = match if isinstance(match, str) else _snip(match)
        claims.append(Claim(columns, value, snippet, mode, fill, check, counted))

    def single(column, value, match, mode="equal", fill="same", check=True, counted=False):
        add((column,), value, match, mode, value if fill == "same" else fill, check, counted)

    # -- identity
    if m := re.search(r"\$(\d[\d,]*(?:\.\d+)?)", s):
        single("list_price_usd", as_number(m.group(1)), m)
    if m := re.search(r"P/N\s*([0-9A-Z][0-9A-Z-]{5,})", s):
        single("part_number", m.group(1), m)  # the first P/N belongs to the product itself
    if m := re.search(r"until (\d{4})", s):
        single("lifecycle_until", int(m.group(1)), m)
    if m := re.search(r"built on (?:the )?(.+?) module", s):
        single("built_on_module", m.group(1), m)
    elif m := re.search(r"\bon (Jetson [A-Z][\w-]*(?: [A-Z][\w-]*)*)", s):
        single("built_on_module", m.group(1), m)  # "fanless edge AI system on Jetson Xavier NX"
    if m := re.search(r"supported Jetson families: ([^;.]+)", s):
        single("module_family", m.group(1).strip(), m)
    if m := re.search(r"belongs to (.+? Series)\b", s):
        single("product_line", m.group(1), m)

    # -- AI performance
    for m in re.finditer(r"(\d[\d,]*)\s*(?:INT8 )?TOPS\b", s):
        add(("ai_perf_tops", "ai_perf_tops_super"), as_number(m.group(1)), m)  # base or Super: check only
    for m in re.finditer(r"(\d[\d,]*)\s*FP4 TFLOPS", s):
        single("fp4_tflops", as_number(m.group(1)), m)
    bases = [(normalize_basis(m.group(0)), m) for m in
             re.finditer(r"\bINT8 TOPS(?: \((?:sparse|dense)\))?|\bFP4 TFLOPS \((?:sparse|dense)\)", s)]
    if bases:
        value = "; ".join(dict.fromkeys(b for b, _ in bases))
        stated = all("not stated" not in b for b, _ in bases)
        add(("ai_perf_basis",), value, ", ".join(_snip(m) for _, m in bases), fill=value, check=stated)
    if m := re.search(r"(\d+(?:\.\d+)?)\s*(GFLOPS|TFLOPS) FP16", s):
        value = round(float(m.group(1)) / (1000 if m.group(2) == "GFLOPS" else 1), 3)
        single("fp16_tflops", value, m)

    # -- compute
    if m := ARCH_RE.search(s):
        single("gpu_architecture", m.group(1), m)
    for m in re.finditer(r"(\d+)\s*CUDA", s):
        single("gpu_cuda_cores", as_number(m.group(1)), m)
    for m in re.finditer(r"(\d+)-core \w+ GPU", s):
        single("gpu_cuda_cores", as_number(m.group(1)), m)
    for m in re.finditer(r"(\d+)\s*Tensor", s):
        single("gpu_tensor_cores", as_number(m.group(1)), m)
    if m := CPU_RE.search(s):
        single("cpu_description", m.group(0), m)
        cores = sum(int(n) for n in re.findall(r"(\d+)-core", m.group(0))) + (2 if "dual-" in m.group(0) else 0)
        single("cpu_cores", cores, m, counted=True)
    if m := re.search(r"\bdual NVDLA\b", s):
        single("nvdla_engines", 2, m, counted=True)
    # Negation first: "no dGPU support" must not read as support.
    if m := re.search(r"\bno dGPU support\b[^;.]*", s, re.I):
        single("dgpu_support", False, m)
    elif m := re.search(r"\bdGPU support\b", s, re.I):
        single("dgpu_support", True, m)
    if m := re.search(r"\b(optional )?functional safety\b|\bsafety MCU\b", s, re.I):
        single("functional_safety", "Optional" if m.group(1) else "Yes", m)

    # -- memory and storage
    for m in re.finditer(r"(\d+)\s*GB\s*(?:LPDDR\w*|memory)", s):
        single("memory_gb", as_number(m.group(1)), m)
    for m in re.finditer(r"\b(LPDDR\w+)", s):
        single("memory_type", m.group(1), m)
    for m in re.finditer(r"\((\d+(?:\.\d+)?)\s*GB/s\)", s):
        add(("memory_bandwidth_gbs", "memory_bandwidth_super_gbs"), as_number(m.group(1)), m)
    if m := re.search(r"\bwith ECC\b", s):
        single("memory_ecc", True, m)
    for m in re.finditer(r"(\d+)\s*GB\s*(?:NVMe|eMMC|SSD)", s):
        single("storage_gb", as_number(m.group(1)), m)

    # -- power and environment (ranges: base or Super envelope, so check only)
    for m in re.finditer(r"(\d+(?:\.\d+)?)\s*[–-]\s*(\d+(?:\.\d+)?)\s*W\b", s):
        pair = (as_number(m.group(1)), as_number(m.group(2)))
        add((("power_min_w", "power_max_w"), ("power_super_min_w", "power_super_max_w")), pair, m)
    if m := re.search(r"up to (\d+(?:\.\d+)?)\s*W\b[^,;.]*", s):
        single("max_power_consumption_w", as_number(m.group(1)), m)
    for m in re.finditer(r"(\d+(?:\.\d+)?)\s*[–-]\s*(\d+(?:\.\d+)?)\s*V(?:DC)?\b", s):
        pair = (as_number(m.group(1)), as_number(m.group(2)))
        add((("input_voltage_min_v", "input_voltage_max_v"),), pair, m)
    for m in re.finditer(r"([-+]?\d+)\s*(?:~|to)\s*\+?(\d+)\s*°?\s*C\b", s):
        pair = (as_number(m.group(1)), as_number(m.group(2)))
        add((("operating_temp_min_c", "operating_temp_max_c"),), pair, m)
    if m := re.search(r"\bIP\d{2}\b", s):
        single("ip_rating", m.group(0), m)
    if m := re.search(r"\bfanless\b", s, re.I):
        single("cooling", "fanless", m, "contains", fill="Fanless")
    if m := re.search(r"\bshock (\d+)\s*G\b", s):
        single("shock", f"{m.group(1)}G", m, "contains")

    # -- networking and I/O
    if eth := ethernet_count(s):
        single("ethernet_ports", eth[0], eth[1], counted=True)
    speeds = [(float(x.group(1)), x) for x in re.finditer(r"(\d+(?:\.\d+)?)\s*(?:GbE|Gb/s)", s)]
    if speeds:
        value, m = max(speeds, key=lambda pair: pair[0])
        single("max_ethernet_speed_gbps", int(value) if value.is_integer() else value, m)
    if m := re.search(r"\bQSFP\w*|\bSFP\w*", s):
        single("sfp_qsfp_ports", True, m, "present", fill=None)
    for m in re.finditer(r"\b(\d+)x\s*GbE PoE\b|\bw/\s*(\d+)\s*PoE", s):
        single("poe_ports", int(m.group(1) or m.group(2)), m)
    if m := re.search(r"\b802\.3(?:af|at|bt)\b", s):
        single("poe_standard", m.group(0), m)
    elif m := re.search(r"\bPoE\+", s):
        single("poe_standard", "802.3at", m)  # PoE+ is the 802.3at standard
    if m := re.search(r"\b(\d+)\s*W total\b", s):
        single("poe_budget_w", int(m.group(1)), m)
    if m := re.search(r"Wi-?Fi(?: \w+)?", s):
        single("wifi_bluetooth", True, m)
    if m := re.search(r"\b(\d+)x\s*(?:\d-lane\s*)?MIPI", s):
        single("mipi_csi_camera_inputs", int(m.group(1)), m)
    if m := re.search(r"\b(\d+)\s*GMSL", s):
        single("gmsl_camera_inputs", int(m.group(1)), m)
    if m := re.search(r"\b(\d+)x USB Type-A(?: \+ OTG Type-C)?", s):
        single("usb_ports", int(m.group(1)) + ("OTG" in m.group(0)), m, counted=True)
    if m := re.search(r"\bHDMI\b", s):
        single("hdmi", True, m)
    if m := re.search(r"\bCAN\b", s):
        single("can_ports", True, m, "present", fill=None)
    if m := re.search(r"\bRS-?232", s):
        single("serial_ports", True, m, "present", fill=None)
    if m := re.search(r"\b(\d+)x\s*GPIO\b", s):
        single("digital_io_channels", int(m.group(1)), m)
    if m := re.search(r"\bM\.2 ((?:[BEM]/)*[BEM])-key", s):
        keys = tuple(m.group(1).split("/"))
        single("m2_slot_types", keys, m, "keys", fill=", ".join(f"{k}-key" for k in keys))
    if m := re.search(r"PCIe Gen(\d)", s):
        single("pcie_max_gen", int(m.group(1)), m)

    # -- mechanical, software and compliance
    if m := re.search(r"\b(\d+-pin (?:B2B|SO-DIMM))\b", s):
        single("module_connector", m.group(1), m)
    if m := re.search(r"\bSize ([\d.]+) x ([\d.]+) x ([\d.]+) mm", s):
        sizes = tuple(float(x) for x in m.groups())
        single("dimensions_mm", sizes, m, "numbers", fill=" × ".join(m.groups()))
    if m := re.search(r"test references: (.+?)\.?$", s):
        items = tuple(x.strip() for x in m.group(1).split(","))
        single("certifications", items, m, "items", fill=", ".join(items))
    for m in USE_RE.finditer(s):
        if DOMAIN_RE.search(m.group(1)):
            single("application_domains", m.group(1).strip(), m, "contains", check=False)
            break
    if m := re.search(r"\bJetPack\b", s):
        single("sdk", "JetPack", m, "contains")
    if compat := compatibility(s):
        single("compatible_with", compat.text, compat.snippet)
    return claims


def summary_notes(summary: str) -> list[Note]:
    """Qualifiers a person should see.

    '2x RJ45 (PoE opt)'          PoE is an option, not standard
    'up to 125 W without dGPU'   the power figure does not cover a configuration with a dGPU
    """
    columns = {"poe": "poe", "wi-fi": "wifi_bluetooth", "wifi": "wifi_bluetooth", "5g": "cellular", "lte": "cellular"}
    notes = []
    for m in re.finditer(r"([^,;]*?\(([^()]*?)\s+opt(?:ional)?\))", summary):
        feature = m.group(2).strip()
        notes.append(Note(columns.get(feature.lower(), ""), f"the summary line marks {feature} as optional",
                          m.group(1).strip()))
    for m in re.finditer(r"\bup to \d+(?:\.\d+)?\s*W (with(?:out)? [^,;.]+)", summary):
        notes.append(Note("max_power_consumption_w",
                          f"the power figure is rated {m.group(1)}; it does not cover other configurations",
                          m.group(0).strip(), "warning"))
    return notes


def compatibility(summary: str) -> Compat | None:
    """Compatibility the vendor states in the summary line.

    'pin-compatible with AGX Orin'                         -> module pin-compatible with AGX Orin
    'separate SKU from Jetson T5000 (...) but form-factor
     and pin-compatible with it'                           -> 'it' is the product named after 'from'
    'reference carrier compatible with all Orin NX/Orin
     Nano modules'                                         -> a kit whose carrier takes those modules
    """
    s = summary
    if m := re.search(r"\b((?:form-factor and )?pin-compatible) with it\b", s):
        if ante := re.search(r"\bfrom ((?:Jetson|IGX) [\w-]+(?: [\w-]+)*?) \(", s[: m.start()]):
            name = ante.group(1)
            return Compat([name], m.group(1), f"{name} ({m.group(1)})", s[ante.start(): m.end()].strip())
    if m := re.search(r"\b((?:form-factor and )?pin-compatible) with ((?:Jetson |IGX )?[A-Z][\w-]*(?: [A-Z0-9][\w-]*)*)", s):
        return Compat([m.group(2)], m.group(1), f"{m.group(2)} ({m.group(1)})", _snip(m))
    if m := re.search(r"\bcarrier compatible with all ([\w /-]+?) modules\b", s):
        names = [n.strip() for n in m.group(1).split("/")]
        return Compat(names, "carrier", f"all {' / '.join(names)} modules (carrier board)", _snip(m))
    return None
