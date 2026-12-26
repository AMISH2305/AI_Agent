"""Golden values, checked by hand against the printed PDFs, plus whole-catalog invariants.

Each expected value below was read off the datasheet itself, not copied from pipeline output.
Skipped when the PDFs are not available (see conftest.py).
"""

import pytest

GOLDEN = [
    # product_id, column, expected value, page of its spec-table row (None: from the summary line)
    ("nvidia-jetson-agx-orin-32gb", "ai_perf_tops", 200, 1),
    ("nvidia-jetson-agx-orin-32gb", "ai_perf_tops_super", 241, 1),
    ("nvidia-jetson-agx-orin-32gb", "ai_perf_basis", "INT8 TOPS, sparse", 1),
    ("nvidia-jetson-agx-orin-32gb", "power_min_w", 15, 1),
    ("nvidia-jetson-agx-orin-32gb", "power_max_w", 40, 1),
    ("nvidia-jetson-agx-orin-32gb", "power_super_max_w", 60, 1),
    ("nvidia-jetson-agx-orin-32gb", "gpu_cuda_cores", 1792, 1),          # printed "1,792"
    ("nvidia-jetson-agx-orin-32gb", "memory_bandwidth_gbs", 204.8, 1),
    ("nvidia-jetson-agx-orin-32gb", "module_connector", "699-pin B2B", 1),
    ("nvidia-jetson-orin-nx-16gb", "ai_perf_tops", 100, 1),
    ("nvidia-jetson-orin-nx-16gb", "ai_perf_tops_super", 157, 1),
    ("nvidia-jetson-orin-nx-16gb", "power_super_max_w", 40, 1),
    ("nvidia-jetson-agx-thor-t5000", "ai_perf_tops", 1035, 1),
    ("nvidia-jetson-agx-thor-t5000", "fp4_tflops", 2070, 1),
    ("nvidia-jetson-agx-xavier-32gb", "ai_perf_tops", 32, 1),
    ("nvidia-jetson-tx2", "lifecycle_status", "EOL", 1),
    ("nvidia-jetson-tx2", "fp32_tflops", 0.666, 1),
    ("nvidia-jetson-orin-nano-super-developer-kit", "operating_temp_min_c", 0, 1),
    ("nvidia-jetson-orin-nano-super-developer-kit", "operating_temp_max_c", 35, 1),
    ("nvidia-jetson-orin-nano-super-developer-kit", "ai_perf_tops_super", 67, 1),
    ("nvidia-igx-orin-700", "ai_perf_tops", 1705, 1),                     # printed "1,705"
    ("nvidia-igx-t5000", "module_connector", "699-pin B2B", 1),           # "699-pin B2B (100x87mm)"
    ("nvidia-igx-t5000", "module_size_mm", "100 × 87", 1),
    ("aetina-aib-mn33-s1", "operating_temp_min_c", -25, 1),
    ("aetina-aib-mn33-s1", "operating_temp_max_c", 80, 1),
    ("aetina-aib-mn33-s1", "input_voltage_min_v", 12, 1),
    ("aetina-aib-mn33-s1", "input_voltage_max_v", 24, 1),
    ("aetina-aib-mn33-s1", "ethernet_ports", 3, 1),
    ("aetina-aib-mn33-s1", "max_power_consumption_w", 78, 1),
    ("aetina-aib-mn33-s1", "ai_perf_tops_super", 117, 2),
    ("aetina-aib-mn33-s1", "vibration", "1 Grms, IEC 60068-2-64, random, 5 ~ 500 Hz, 1 hr/axis", 2),  # wraps
    ("aetina-aib-mn33-s1", "built_on_module", "Jetson Orin NX 8GB", 2),
    ("vecow-eac-2100", "input_voltage_min_v", 9, 1),
    ("vecow-eac-2100", "input_voltage_max_v", 50, 1),
    ("vecow-eac-2100", "gmsl_camera_inputs", 4, 1),
    ("vecow-eac-2100", "vibration", "MIL-STD-810G, Method 514.7, Procedure I, Category 4", 2),       # wraps
    ("vecow-eac-2100", "application_domains", "railway", 2),
    ("seeed-studio-recomputer-industrial-j2012", "lifecycle_status", "EOL", 2),
    ("seeed-studio-recomputer-industrial-j2012", "ip_rating", "IP40", 2),
    ("seeed-studio-recomputer-industrial-j2012", "operating_temp_min_c", -20, 1),
    ("seeed-studio-recomputer-industrial-j2012", "cooling", "Fanless", 1),
    ("seeed-studio-recomputer-industrial-j2012", "operating_temp_note", "Requires airflow", 1),
    ("ai-blox-blox-mx1010-1", "ip_rating", "IP67", 1),
    ("ai-blox-blox-mx1010-1", "poe", True, 1),
    ("neousys-nru-120s", "ai_perf_tops", 22, 2),
    ("neousys-nru-120s", "ai_perf_basis", "INT8 TOPS, dense", 2),
    ("neousys-nru-120s", "input_voltage_max_v", 35, 1),
    ("neousys-nru-120s", "max_power_consumption_w", 30, 1),
    # From the summary line under the title (the table does not give these)
    ("nvidia-igx-t5000", "dgpu_support", False, None),                    # "no dGPU support (use IGX T7000)"
    ("nvidia-igx-t5000", "part_number", "900-23834-0080-000", None),      # first of two P/Ns
    ("nvidia-igx-t5000", "functional_safety", "Optional", None),
    ("nvidia-igx-t5000", "ethernet_ports", 4, None),                      # "4x 25GbE"
    ("nvidia-igx-t5000", "ai_perf_basis", "FP4 TFLOPS, sparse", None),    # "2070 FP4 TFLOPS (sparse)"
    ("nvidia-igx-t5000", "compatible_with", "Jetson T5000 (form-factor and pin-compatible)", None),
    ("nvidia-igx-orin-700", "dgpu_support", True, None),
    ("nvidia-igx-orin-700", "lifecycle_until", 2033, None),
    ("nvidia-igx-orin-700", "max_ethernet_speed_gbps", 100, None),
    ("nvidia-igx-orin-700", "memory_ecc", True, None),                    # "64GB LPDDR5 with ECC"
    ("nvidia-igx-thor-developer-kit-mini", "ethernet_ports", 1, None),    # "5GbE RJ45"; the QSFP28 cage is separate
    ("nvidia-igx-thor-developer-kit-mini", "ai_perf_basis", "FP4 TFLOPS, sparse", None),
    ("nvidia-igx-thor-developer-kit-mini", "wifi_bluetooth", True, None),  # "Wi-Fi 6E"
    ("nvidia-igx-thor-developer-kit-mini", "application_domains", "robotic safety", None),
    ("nvidia-jetson-orin-nano-super-developer-kit", "list_price_usd", 249, None),
    ("nvidia-jetson-orin-nano-super-developer-kit", "compatible_with",
     "all Orin NX / Orin Nano modules (carrier board)", None),
    ("nvidia-jetson-agx-orin-industrial", "compatible_with", "AGX Orin (pin-compatible)", None),
    ("nvidia-jetson-agx-thor-t5000", "pcie_max_gen", 5, None),            # "PCIe Gen5"
    ("nvidia-jetson-agx-thor-t5000", "max_ethernet_speed_gbps", 25, None),
    ("nvidia-jetson-agx-thor-t5000", "application_domains", "physical AI/humanoid robotics", None),
    ("nvidia-jetson-nano", "fp16_tflops", 0.472, None),                   # "472 GFLOPS FP16"
    ("nvidia-jetson-tx2", "fp16_tflops", 1.33, None),                     # "1.33 TFLOPS FP16"
    ("nvidia-jetson-tx2", "cpu_description", "dual-Denver + 4-core Cortex-A57", None),
    ("vecow-eac-2100", "built_on_module", "Jetson Xavier NX", None),      # "fanless edge AI system on Jetson Xavier NX"
]

# Values taken from another datasheet in the set: product_id, column, expected, source datasheet, page
FROM_OTHER_DATASHEET = [
    # the module the datasheet names
    ("neousys-nru-120s", "gpu_architecture", "Volta", "NVIDIA_Jetson_AGX_Xavier_32GB_datasheet.pdf", 1),
    ("neousys-nru-120s", "cpu_description", "8-core Carmel", "NVIDIA_Jetson_AGX_Xavier_32GB_datasheet.pdf", 1),
    ("seeed-studio-recomputer-industrial-j2012", "cpu_description", "6-core Carmel",
     "NVIDIA_Jetson_Xavier_NX_16GB_datasheet.pdf", 1),
    ("nvidia-igx-thor-developer-kit-mini", "cpu_description", "14-core Neoverse-V3AE", "NVIDIA_IGX_T5000_datasheet.pdf", 1),
    # a module the vendor calls form-factor and pin-compatible
    ("nvidia-jetson-agx-thor-t5000", "module_connector", "699-pin B2B", "NVIDIA_IGX_T5000_datasheet.pdf", 1),
    ("nvidia-jetson-agx-thor-t5000", "module_size_mm", "100 × 87", "NVIDIA_IGX_T5000_datasheet.pdf", 1),
    # the module family (GPU architecture only)
    ("aetina-aib-mn33-s1", "gpu_architecture", "Ampere", "NVIDIA_Jetson_Orin_NX_16GB_datasheet.pdf", 1),
    ("vecow-eac-2100", "gpu_architecture", "Volta", "NVIDIA_Jetson_Xavier_NX_16GB_datasheet.pdf", 1),
    ("ai-blox-blox-mx1010-1", "gpu_architecture", "Maxwell", "NVIDIA_Jetson_Nano_datasheet.pdf", 1),
]


@pytest.mark.parametrize("product_id, column, expected, page", GOLDEN, ids=lambda v: str(v)[:40])
def test_golden_value(products, product_id, column, expected, page):
    product = products[product_id]
    cell = product.cells.get(column)
    assert cell is not None, f"{product_id}.{column} is missing"
    assert cell.value == expected
    assert cell.file == product.datasheet.file
    if page is None:
        assert cell.method == "summary" and cell.page == 1
    else:
        assert cell.method == "table" and cell.page == page


@pytest.mark.parametrize("product_id, column, expected, file, page", FROM_OTHER_DATASHEET, ids=lambda v: str(v)[:40])
def test_value_from_another_datasheet(products, product_id, column, expected, file, page):
    cell = products[product_id].cells.get(column)
    assert cell is not None, f"{product_id}.{column} is missing"
    assert (cell.value, cell.method, cell.file, cell.page) == (expected, "other datasheet", file, page)
    assert cell.note  # says why the other datasheet applies


def test_copies_never_carry_performance_or_power(catalog):
    """A system vendor may rate the module differently, so only facts about the module itself are copied."""
    for p in catalog.products:
        for column, cell in p.cells.items():
            if cell.method == "other datasheet":
                assert not column.startswith(("ai_perf", "fp", "power", "max_power", "memory_gb")), (p.id, column)


def test_nothing_is_copied_from_a_guessed_or_missing_module(products):
    kit = products["nvidia-jetson-orin-nano-super-developer-kit"]  # module inferred, not named
    assert kit.cells["built_on_module"].method == "rule"
    assert not [c for c, cell in kit.cells.items() if cell.method == "other datasheet"]
    aetina = products["aetina-aib-mn33-s1"]  # Orin NX 8GB has no datasheet here; the 16GB has 8 CPU cores, the 8GB 6
    assert aetina.state("cpu_cores") == "not stated" and aetina.state("gpu_cuda_cores") == "not stated"


def test_product_counts(catalog):
    kinds = [p.category for p in catalog.products]
    assert len(kinds) == 20
    assert (kinds.count("module"), kinds.count("kit"), kinds.count("system")) == (12, 3, 5)


def test_every_table_row_is_mapped(catalog):
    assert all(not p.unmapped for p in catalog.products)


def test_every_value_has_a_source(catalog):
    for p in catalog.products:
        for column, cell in p.cells.items():
            assert cell.file.endswith(".pdf"), (p.id, column)
            if cell.method in ("table", "summary", "title", "other datasheet"):
                assert cell.page, (p.id, column)
            if cell.method in ("other datasheet", "rule", "link"):
                assert cell.note, (p.id, column)


def test_every_number_is_printed_in_the_source(catalog):
    """Doc AI's rule: no parsed number may be missing from the text it came from. The only exception
    is a count added up from the words of the summary line, such as '5GbE RJ45' (one port)."""
    checked = [(c.method, c.number_check) for p in catalog.products for c in p.cells.values() if c.number_check]
    assert checked
    assert all(check == "ok" or (method in ("summary", "other datasheet") and check == "counted")
               for method, check in checked)


def test_summary_claims_agree_with_the_tables(catalog):
    """Summary lines are checked against the spec tables; none of the 20 contradicts its own table."""
    assert sum(p.claims["mismatch"] for p in catalog.products) == 0
    assert sum(p.claims["matched"] for p in catalog.products) > 100


def test_not_applicable_vs_not_stated(products):
    module, system = products["nvidia-jetson-orin-nx-16gb"], products["vecow-eac-2100"]
    assert module.state("ip_rating") == "na" and module.state("input_voltage_min_v") == "na"
    assert system.state("module_max_ttp_temp_c") == "na"
    assert system.state("ip_rating") == "not stated"  # applies to a system, but this datasheet does not say


def test_known_problems_are_reported(catalog):
    found = {(i.severity, i.product_id, i.column) for i in catalog.issues}
    assert ("conflict", "neousys-nru-120s", "ai_perf_tops") in found  # 22 TOPS vs its module's 32
    assert ("warning", "nvidia-igx-orin-700", "ai_perf_tops") in found  # 1,705 TOPS, likely with dGPU
    assert ("warning", "seeed-studio-recomputer-industrial-j2012", "operating_temp_note") in found  # fanless, needs airflow
    assert ("info", "seeed-studio-recomputer-industrial-j2012", "poe") in found  # "(PoE opt)" in the summary
    assert ("warning", "nvidia-igx-orin-700", "max_power_consumption_w") in found  # "125 W without dGPU"
    eol = {i.product_id for i in catalog.issues if i.check == "end of life"}
    assert eol == {"nvidia-jetson-tx2", "neousys-nru-120s", "seeed-studio-recomputer-industrial-j2012"}


def test_module_links(products):
    assert products["neousys-nru-120s"].get("built_on_module_id") == "nvidia-jetson-agx-xavier-32gb"
    assert products["seeed-studio-recomputer-industrial-j2012"].get("built_on_module_id") == "nvidia-jetson-xavier-nx-16gb"
    assert products["nvidia-igx-thor-developer-kit-mini"].get("built_on_module_id") == "nvidia-igx-t5000"
    assert products["aetina-aib-mn33-s1"].get("built_on_module_id") is None  # Orin NX 8GB has no datasheet here
    assert products["vecow-eac-2100"].get("built_on_module_id") is None  # "Jetson Xavier NX", memory size not named


def test_every_datasheet_value_has_a_page(products):
    """The brief: record the datasheet and page of every value. Only bookkeeping columns have no page."""
    bookkeeping = {"product_id", "datasheet", "source_pages"}
    missing = [(pid, column) for pid, p in products.items() for column, cell in p.cells.items()
               if column not in bookkeeping and not cell.page]
    assert not missing, missing
