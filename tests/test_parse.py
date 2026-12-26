"""Unit tests for the value parsers and the summary-line rules. No PDFs needed."""

import pytest

from ingest.parse import as_number, clean, normalize_basis, numbers_in, parse_range, parse_speed, parse_value
from ingest.schema import Field, load_schema
from ingest.summary import compatibility, ethernet_count, summary_claims, summary_notes


def fld(kind, unit=None, columns=()):
    return Field(id="x", label="X", group="g", type=kind, unit=unit, columns=columns)


# ----------------------------------------------------------------------------- numbers and ranges

@pytest.mark.parametrize("token, expected", [("1,792", 1792), ("204.8", 204.8), ("+80", 80), ("-25", -25)])
def test_as_number(token, expected):
    assert as_number(token) == expected


@pytest.mark.parametrize("text, expected", [
    ("15–40 W", (15, 40, False)),      # en dash
    ("40-130 W", (40, 130, False)),    # hyphen
    ("-20~60", (-20, 60, False)),      # tilde, negative start
    ("-25 to +80", (-25, 80, False)),  # "to", signed end
    ("9–50 V", (9, 50, False)),
    ("60 W", (60, 60, True)),          # one number: reported as a single value
    ("n/a", None),
])
def test_parse_range(text, expected):
    assert parse_range(text) == expected


def test_numbers_in_ignores_signs_and_separators():
    assert numbers_in("-25 to +80 °C") == [25.0, 80.0]
    assert numbers_in("1,705 TOPS") == [1705.0]


def test_clean_unifies_spaces_and_minus():
    assert clean("  \u221220\u00a0°C \n") == "-20 °C"


@pytest.mark.parametrize("text, expected", [
    ("1GbE", 1), ("25GbE", 25), ("100Gb/s", 100), ("GbE", 1), ("GigE", 1), ("100 Mbps", 0.1), ("none", None),
])
def test_parse_speed(text, expected):
    assert parse_speed(text) == expected


@pytest.mark.parametrize("text, expected", [
    ("INT8 TOPS (sparse, Base)", "INT8 TOPS, sparse"),
    ("INT8 TOPS (dense)", "INT8 TOPS, dense"),
    ("INT8 TOPS", "INT8 TOPS, sparsity not stated"),
])
def test_normalize_basis(text, expected):
    assert normalize_basis(text) == expected


# ----------------------------------------------------------------------------- parse_value per field type

def test_number_with_thousands_separator():
    parsed = parse_value(fld("number", "TOPS"), "1,705 TOPS")
    assert parsed.values == {"x": 1705} and parsed.warnings == []


def test_number_with_wrong_unit_is_flagged():
    parsed = parse_value(fld("number", "TOPS"), "2,070 TFLOPS")
    assert parsed.values == {"x": 2070}
    assert any("unexpected unit" in w for w in parsed.warnings)


def test_number_without_digits_is_flagged():
    parsed = parse_value(fld("number", "W"), "varies")
    assert parsed.values == {} and parsed.warnings


def test_integer_rejects_fraction():
    assert parse_value(fld("integer"), "3").values == {"x": 3}
    assert parse_value(fld("integer"), "2.5").warnings


def test_range_writes_two_columns():
    parsed = parse_value(fld("range", "W", ("lo", "hi")), "15–40 W")
    assert parsed.values == {"lo": 15, "hi": 40} and parsed.warnings == []


def test_range_single_value_and_reversed_are_flagged():
    assert parse_value(fld("range", "W", ("lo", "hi")), "60 W").warnings
    assert any("min above max" in w for w in parse_value(fld("range", "W", ("lo", "hi")), "40–15 W").warnings)


@pytest.mark.parametrize("text, expected", [("Yes", True), ("No", False), ("supported", True), ("none", False)])
def test_bool(text, expected):
    assert parse_value(fld("bool"), text).values == {"x": expected}


def test_bool_unknown_word_is_kept_and_flagged():
    parsed = parse_value(fld("bool"), "Optional")
    assert parsed.values == {"x": "Optional"} and parsed.warnings


@pytest.mark.parametrize("text, expected", [("-25 °C", -25), ("80 °C", 80), ("35°C", 35), ("-40 C", -40)])
def test_temperature(text, expected):
    assert parse_value(fld("temperature"), text).values == {"x": expected}


def test_temperature_in_fahrenheit_is_converted_and_flagged():
    parsed = parse_value(fld("temperature"), "185 °F")
    assert parsed.values == {"x": 85.0} and parsed.warnings


def test_connector_splits_module_size():
    parsed = parse_value(fld("connector", columns=("conn", "size")), "699-pin B2B (100x87mm)")
    assert parsed.values == {"conn": "699-pin B2B", "size": "100 × 87"}


def test_connector_without_size_is_flagged():
    parsed = parse_value(fld("connector", columns=("conn", "size")), "260-pin SO-DIMM")
    assert parsed.values == {"conn": "260-pin SO-DIMM"} and parsed.warnings


def test_dimensions():
    assert parse_value(fld("dimensions"), "155 x 159 x 57 mm").values == {"x": "155 × 159 × 57"}
    assert parse_value(fld("dimensions"), "palm-sized").warnings


def test_list_normalizes_separators():
    assert parse_value(fld("list"), "JetPack; DeepStream,Isaac").values == {"x": "JetPack, DeepStream, Isaac"}


def test_unknown_type_raises():
    with pytest.raises(ValueError):
        parse_value(fld("colour"), "red")


# ----------------------------------------------------------------------------- summary-line rules

def fills(text):
    """Values a summary line can write into an empty column."""
    return {c.column: c.fill for c in summary_claims(text) if c.column and c.fill is not None}


def checks(text):
    """Every claim, fillable or not, keyed by the column(s) it is about."""
    return {c.columns: c.value for c in summary_claims(text)}


def test_negation_is_read_before_support():
    assert fills("4x 25GbE, 40-130 W; no dGPU support (use IGX T7000).")["dgpu_support"] is False
    assert fills("MicroATX board kit with dGPU support, functional safety")["dgpu_support"] is True


def test_functional_safety_optional_vs_yes():
    assert fills("with optional functional safety")["functional_safety"] == "Optional"
    assert fills("with functional safety")["functional_safety"] == "Yes"
    assert fills("Wi-Fi 6E, safety MCU, 40-130 W")["functional_safety"] == "Yes"


def test_first_part_number_belongs_to_the_product():
    text = "IGX Thor module (P/N 900-23834-0080-000) ... a separate SKU from Jetson T5000 (P/N 900-13834-0080-001)"
    assert fills(text)["part_number"] == "900-23834-0080-000"


def test_summary_fill_values():
    assert fills("Entry Maxwell SoM; 472 GFLOPS FP16, 128 CUDA cores")["fp16_tflops"] == 0.472
    assert fills("Compact dev kit (67 TOPS Super mode), $249; reference carrier")["list_price_usd"] == 249
    assert fills("10-year lifecycle (until 2033).")["lifecycle_until"] == 2033
    assert fills("up to 125 W without dGPU, 10-year lifecycle")["max_power_consumption_w"] == 125
    assert fills("4x 25GbE and dual 100Gb/s ConnectX-7")["max_ethernet_speed_gbps"] == 100
    assert fills("Pascal SoM; dual-Denver + 4-core Cortex-A57, 8GB")["cpu_description"] == "dual-Denver + 4-core Cortex-A57"
    assert fills("supported Jetson families: Jetson Nano; cooling: Fanless.")["module_family"] == "Jetson Nano"
    assert fills("Neousys NRU-120S belongs to NRU-120S Series and lists")["product_line"] == "NRU-120S Series"


def test_ranges_and_counts_that_need_adding_up():
    found = checks("dual-Denver + 4-core Cortex-A57, -20~60C, 12-24 VDC")
    assert found[("cpu_cores",)] == 6
    assert found[(("operating_temp_min_c", "operating_temp_max_c"),)] == (-20, 60)
    assert found[(("input_voltage_min_v", "input_voltage_max_v"),)] == (12, 24)
    usb = next(c for c in summary_claims("3x USB Type-A + OTG Type-C") if c.columns == ("usb_ports",))
    assert usb.value == 4 and usb.counted


def test_power_range_could_be_base_or_super_so_it_only_checks():
    claim = next(c for c in summary_claims("Compact Ampere SoM, 10–40W.") if "W" in c.snippet)
    assert claim.column is None and claim.fill is None


@pytest.mark.parametrize("text, expected", [
    ("2x RJ45 (PoE opt), RS232/422/485+CAN", 2),
    ("4 GigE LAN w/ 2 PoE+, CAN, 9-50V", 4),
    ("1x GbE + 2x GbE PoE PSE (802.3af, 30W total)", 3),
    ("128GB LPDDR5X, 4x 25GbE, 699-pin B2B", 4),
    ("QSFP28 4x25GbE, 5GbE RJ45, Wi-Fi 6E", 1),  # the 4 links behind the QSFP28 cage are not RJ45 ports
    ("PCIe Gen5, 25GbE, dual NVDEC/NVENC", None),  # a speed, but no count
])
def test_ethernet_port_count(text, expected):
    found = ethernet_count(text)
    assert (found[0] if found else None) == expected


def test_ai_performance_basis():
    assert fills("2070 FP4 TFLOPS (sparse), 2560-core Blackwell GPU")["ai_perf_basis"] == "FP4 TFLOPS, sparse"
    basis = next(c for c in summary_claims("up to 248 INT8 TOPS, 2048 CUDA") if c.columns == ("ai_perf_basis",))
    assert basis.fill == "INT8 TOPS, sparsity not stated" and not basis.check  # too vague to contradict the table


def test_summary_notes_mark_optional_features():
    notes = summary_notes("Seeed fanless computer; 2x RJ45 (PoE opt), RS232/422/485+CAN, IP40")
    assert [(n.column, n.snippet, n.severity) for n in notes] == [("poe", "2x RJ45 (PoE opt)", "info")]


def test_summary_notes_keep_a_power_qualifier_with_the_number():
    notes = summary_notes("64GB LPDDR5 with ECC, up to 125 W without dGPU, 10-year lifecycle (until 2033).")
    assert [(n.column, n.snippet, n.severity) for n in notes] == [
        ("max_power_consumption_w", "up to 125 W without dGPU", "warning")]


def test_compatibility_statements():
    pin = compatibility("Industrial-grade Ampere SoM; extended temp, 15–75W; pin-compatible with AGX Orin.")
    assert (pin.names, pin.relation, pin.text) == (["AGX Orin"], "pin-compatible", "AGX Orin (pin-compatible)")
    it = compatibility("a separate SKU from Jetson T5000 (P/N 900-13834-0080-001) but form-factor and pin-compatible "
                       "with it. 2070 FP4 TFLOPS")
    assert (it.names, it.relation) == (["Jetson T5000"], "form-factor and pin-compatible")
    carrier = compatibility("Compact dev kit, $249; reference carrier compatible with all Orin NX/Orin Nano modules.")
    assert (carrier.names, carrier.relation) == (["Orin NX", "Orin Nano"], "carrier")
    assert compatibility("Flagship Ampere SoM; 15–60W.") is None


# ----------------------------------------------------------------------------- schema

def test_schema_loads_and_labels_are_unique():
    schema = load_schema()
    assert schema.match("Max AI Performance (TOPS)").id == "ai_perf_tops"
    assert schema.match("  max ai performance   (tops) ").id == "ai_perf_tops"  # case and spacing
    assert schema.match("Favourite colour") is None
    columns = schema.catalog_columns()
    assert len(columns) == len(set(columns))
