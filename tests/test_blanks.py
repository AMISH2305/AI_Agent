"""Every "not stated" cell is really not stated anywhere in its datasheet.

For each column, EVIDENCE has a pattern for words that would state it. The test searches each
product's whole datasheet text (title, summary line and every spec-table row) for those words. A
hit on a "not stated" cell fails, unless REVIEWED lists it with the reason the words do not give
the value. After adding a vendor, a new failure means either a rule is missing or a new case needs
a reviewed reason.
"""

import re

import pytest

EVIDENCE = {
    "platform": r"\b(?:Jetson|IGX)\b",
    "built_on_module": r"\b(?:built on|based on|powered by|on Jetson)\b|\+ Jetson",
    "product_line": r"\bSeries\b",
    "lifecycle_status": r"\b(?:EOL|end[- ]of[- ]life|discontinued|lifecycle|in production|active)\b",
    "lifecycle_until": r"\b(?:until|through) 20\d\d\b",
    "part_number": r"\bP/N\b|\bpart number\b|\b\d{3}-\d{5}-\d{4}-\d{3}\b",
    "list_price_usd": r"\$\s*\d|\bUSD\b|\bprice\b",
    "ai_perf_tops": r"\bTOPS\b",
    "ai_perf_tops_super": r"\bSuper\b.*\bTOPS\b|\bTOPS\b.*\bSuper\b",
    "ai_perf_basis": r"\b(?:INT8|INT4|FP8|sparse|dense)\b|\bFP4 TFLOPS \(",
    "fp4_tflops": r"\bFP4\b",
    "fp32_tflops": r"\bFP32\b",
    "fp32_tflops_super": r"\bFP32\b.*\bSuper\b|\bSuper\b.*\bFP32\b",
    "fp16_tflops": r"\bFP16\b",
    "gpu_architecture": r"\b(?:Maxwell|Pascal|Volta|Turing|Ampere|Ada|Hopper|Blackwell)\b",
    "gpu_cuda_cores": r"\bCUDA\b|\d+-core \w+ GPU|\bGPU cores\b",
    "gpu_tensor_cores": r"\bTensor\b",
    "cpu_cores": r"\bCortex|\bCarmel\b|\bDenver\b|\bNeoverse|\bCPU\b",
    "cpu_description": r"\bCortex|\bCarmel\b|\bDenver\b|\bNeoverse",
    "nvdla_engines": r"\bN?DLA\b",
    "dgpu_support": r"\bdGPU\b|\bdiscrete GPU\b",
    "functional_safety": r"\bsafety\b|\bASIL\b|\bIEC 61508\b|\bISO 26262\b",
    "memory_gb": r"\b\d+\s*GB\s*(?:LP)?DDR|\b\d+\s*GB (?:memory|RAM)\b",
    "memory_type": r"\b(?:LP)?DDR\d\w*",
    "memory_bandwidth_gbs": r"\bGB/s\b",
    "memory_bandwidth_super_gbs": r"\bGB/s\b.*\bSuper\b|\bSuper\b.*\bGB/s\b",
    "memory_ecc": r"\bECC\b",
    "storage_gb": r"\b\d+\s*GB\s*(?:NVMe|eMMC|SSD|flash|storage)\b|\beMMC\b",
    "drive_bays_2_5in": r"\b2\.5\s*(?:\"|in\b|-inch)|\bdrive bays?\b",
    "power_min_w": r"\b\d+(?:\.\d+)?\s*[–-]\s*\d+(?:\.\d+)?\s*W\b",
    "power_max_w": r"\b\d+(?:\.\d+)?\s*[–-]\s*\d+(?:\.\d+)?\s*W\b",
    "power_super_min_w": r"\bSuper\b.*\d\s*W\b|\d\s*W\b.*\bSuper\b",
    "power_super_max_w": r"\bSuper\b.*\d\s*W\b|\d\s*W\b.*\bSuper\b",
    "max_power_consumption_w": r"\bup to \d+\s*W\b|\bmax(?:imum)? power\b|\bpower consumption\b|\bTDP\b",
    "input_voltage_min_v": r"\b\d+(?:\.\d+)?\s*V(?:DC)?\b|\bDC[- ]in\b|\bpower input\b",
    "input_voltage_max_v": r"\b\d+(?:\.\d+)?\s*V(?:DC)?\b|\bDC[- ]in\b|\bpower input\b",
    "poe_standard": r"\b802\.3(?:af|at|bt)\b|\bPoE\+",
    "poe_budget_w": r"\bPoE\b.*\b\d+\s*W\b|\b\d+\s*W total\b|\bPoE (?:power )?budget\b",
    "operating_temp_min_c": r"-?\d+\s*(?:°\s*C|C\b)|\b(?:operating|ambient) temp",
    "operating_temp_max_c": r"-?\d+\s*(?:°\s*C|C\b)|\b(?:operating|ambient) temp",
    "operating_temp_note": r"\bairflow\b|\bdepends on\b|\bderat",
    "module_max_ttp_temp_c": r"\bTTP\b",
    "module_max_junction_temp_c": r"\bjunction\b|\bTj\b",
    "cooling": r"\bfanless\b|\bfans?\b|\bpassive(?:ly)? cool|\bheat ?sink\b|\bthermal solution\b|\bactive cooling\b",
    "ip_rating": r"\bIP\d{2}\b|\bIP rating\b",
    "humidity": r"\bhumidity\b|\bRH\b|\bnon-condensing\b",
    "shock": r"\bshock\b",
    "vibration": r"\bvibration\b|\bGrms\b",
    "mipi_csi_camera_inputs": r"\bMIPI\b|\bCSI\b",
    "gmsl_camera_inputs": r"\bGMSL\d?\b",
    "ethernet_ports": r"\b\d+\s*x\s*\d*\s*(?:GbE|GigE|RJ-?45|LAN)\b|\b\d+\s+(?:GigE|GbE|LAN)\b|\bRJ-?45\b|"
                      r"\bEthernet (?:ports?|interfaces?)\b|\bdual \d+\s*Gb",
    "max_ethernet_speed_gbps": r"\b\d+(?:\.\d+)?\s*(?:GbE|Gb/s|Gbps|GigE)\b|\bGigabit\b",
    "sfp_qsfp_ports": r"\bQ?SFP",
    "poe": r"\bPoE\b",
    "poe_ports": r"\bPoE\b",
    "wifi_bluetooth": r"\bWi-?Fi\b|\bBluetooth\b|\b802\.11|\bWLAN\b",
    "cellular": r"\b(?:LTE|4G|5G|cellular|modem)\b",
    "sim_slot": r"\bSIM\b",
    "usb_ports": r"\bUSB\b",
    "hdmi": r"\bHDMI\b",
    "displayport": r"\bDisplayPort\b|\bDP\b",
    "serial_ports": r"\bRS-?(?:232|422|485)|\bCOM\d?\b|\bserial\b|\bUART\b",
    "can_ports": r"\bCAN\b",
    "digital_io_channels": r"\bGPIO\b|\bDIO\b|\bdigital (?:I/O|inputs?|outputs?)\b|\bisolated I/O\b",
    "digital_inputs": r"\bdigital inputs?\b|\bDI\b",
    "digital_outputs": r"\bdigital outputs?\b|\bDO\b",
    "m2_slot": r"\bM\.2\b",
    "m2_slots": r"\bM\.2\b",
    "m2_slot_types": r"\bM\.2\b",
    "mini_pcie_slots": r"\bmini-?PCIe\b|\bmPCIe\b",
    "pcie_max_gen": r"\bPCIe Gen\s*\d|\bPCIe \d\.\d",
    "sd_card": r"\bmicro-?SD\b|\bSD card\b|\bTF card\b|\bSD/TF\b",
    "module_connector": r"\b\d+-pin\b|\bB2B\b|\bSO-DIMM\b",
    "module_size_mm": r"\b\d+(?:\.\d+)?\s*[x×]\s*\d+(?:\.\d+)?\s*mm\b",
    "dimensions_mm": r"\b\d+(?:\.\d+)?\s*[x×]\s*\d+(?:\.\d+)?\s*[x×]\s*\d+(?:\.\d+)?",
    "weight_g": r"\b\d+(?:\.\d+)?\s*(?:kg|g)\b|\bweight\b",
    "mounting": r"\bDIN\b|\bVESA\b|\bwall[- ]mount|\brack[- ]mount|\bmounting\b",
    "compatible_with": r"\bcompatible\b",
    "sdk": r"\bJetPack\b|\bSDK\b|\bDeepStream\b|\bIsaac\b|\bHoloscan\b|\bL4T\b",
    "certifications": r"\bCE\b|\bFCC\b|\bUL\b|\bEN ?\d{4,5}\b|\bIEC \d|\bMIL-STD|\bE-?mark\b|\bcertif",
    "application_domains": r"\bfor (?:[\w/-]+ ){0,3}?(?:robot\w*|physical AI|edge AI|IoT|vision|automation|medical|"
                           r"railway|retail|drones?|humanoid)|\bapplications?\b|\buse cases?\b",
}

# (product ID, column): why the words found do not state the value. Each entry was checked by hand.
REVIEWED = {
    ("nvidia-jetson-orin-nano-8gb", "fp32_tflops"):
        "only the Super mode figure is printed ('Max FP32 TFLOPS, Super mode: 2.1 TFLOPS'); it is in the Super column",
    ("nvidia-jetson-orin-nano-super-developer-kit", "fp32_tflops"):
        "only the Super mode figure is printed ('Max FP32 TFLOPS, Super mode: 2.1 TFLOPS'); it is in the Super column",
    ("nvidia-igx-orin-700", "lifecycle_status"):
        "'10-year lifecycle (until 2033)' gives the end year (Available until: 2033), not a status such as Active",
    ("nvidia-igx-orin-700", "ethernet_ports"):
        "'dual 100Gb/s ConnectX-7' gives two 100 Gb/s links but not the connector, so they are neither RJ45 ports "
        "(this column) nor SFP/QSFP cages; the summary line is in the agent file",
    ("nvidia-igx-thor-developer-kit-mini", "cooling"):
        "'thermal solution' appears only in what the height includes; fan or fanless is not stated",
    ("ai-blox-blox-mx1010-1", "poe_ports"):
        "'PoE: Yes' says PoE is supported, not on how many ports (Review: count not stated)",
    ("ai-blox-blox-mx1010-1", "m2_slots"):
        "'M.2 Slot: Yes' says there is M.2, not how many slots (Review: count not stated)",
    ("ai-blox-blox-mx1010-1", "m2_slot_types"):
        "'M.2 Slot: Yes' gives no key or size",
}


def datasheet_text(product) -> list[str]:
    ds = product.datasheet
    return [ds.title, ds.summary] + [f"{row.section} {row.label} {row.value}" for row in ds.rows]


def hits(product, column) -> list[str]:
    pattern = re.compile(EVIDENCE[column], re.I if column not in CASE_SENSITIVE else 0)
    return [line for line in datasheet_text(product) if pattern.search(line)]


# Abbreviations that are also ordinary words in lower case ("can", "do", "ce").
# Memory bandwidth is in GB/s, network speed in Gb/s.
CASE_SENSITIVE = {"can_ports", "certifications", "digital_inputs", "digital_outputs", "displayport", "sim_slot",
                  "cellular", "ip_rating", "nvdla_engines", "memory_ecc", "max_ethernet_speed_gbps"}


def test_every_column_has_an_evidence_pattern(catalog):
    columns = set(catalog.schema.catalog_columns())
    derived = {"product_id", "product_name", "manufacturer", "product_type", "module_family", "built_on_module_id",
               "summary", "datasheet", "source_pages"}  # always filled, or a pointer to another row
    assert columns - derived - set(EVIDENCE) == set()


def test_no_blank_is_stated_in_its_datasheet(catalog):
    unexplained = []
    for product in catalog.products:
        for column in EVIDENCE:
            if product.state(column) != "not stated" or (product.id, column) in REVIEWED:
                continue
            found = hits(product, column)
            if found:
                unexplained.append(f"{product.id}.{column}: {found[0][:140]!r}")
    assert not unexplained, "words that may state a blank cell:\n" + "\n".join(unexplained)


@pytest.mark.parametrize("key", sorted(REVIEWED), ids=lambda k: f"{k[0]}.{k[1]}")
def test_reviewed_entries_are_still_blank_and_still_found(catalog, key):
    """A reviewed reason goes stale if the cell gets a value or the words disappear."""
    product_id, column = key
    product = next(p for p in catalog.products if p.id == product_id)
    assert product.state(column) == "not stated"
    assert hits(product, column)
