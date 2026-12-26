"""The agent's lookup tools: plain code over the committed catalog files, so no model and no PDFs needed."""

import json

import pytest

from agent.catalog import load_catalog
from agent.demo import demo_questions
from agent.llm import REPLY_SCHEMA, system_prompt
from agent.tools import TOOL_SPECS, find_products, get_product, match_product, run_tool


@pytest.fixture(scope="module")
def cat():
    return load_catalog()


def group(result: str, title: str) -> str:
    """The lines of one group in find_products' output."""
    block = result.split(title, 1)[1]
    return block.split("\n\n", 1)[0]


def test_catalog_loads_every_product_with_its_section(cat):
    assert len(cat.products) == 20
    assert all(p.section for p in cat.products)
    assert {p.kind for p in cat.products} == {"module", "kit", "system"}
    for title in ["Rules for comparing products", "Known data problems", "Quick view"]:
        assert f"## {title}" in cat.overview


def test_name_matching(cat):
    cases = {
        "Jetson Orin NX 16GB": "NVIDIA Jetson Orin NX 16GB",
        "orin nx 16 gb": "NVIDIA Jetson Orin NX 16GB",
        "AGX Thor T5000": "NVIDIA Jetson AGX Thor T5000",
        "EAC2100": "Vecow EAC-2100",
        "Neousys NRU 120S": "Neousys NRU-120S",
        "IGX Orin 700": "NVIDIA IGX Orin 700",
    }
    for query, name in cases.items():
        product, _ = match_product(cat, query)
        assert product and product.name == name, query
    product, candidates = match_product(cat, "Jetson AGX Orin")
    assert product is None and len(candidates) == 3


def test_get_product_returns_the_section_with_sources(cat):
    text = get_product(cat, "Jetson Orin NX 16GB")
    assert "157" in text and "10–40" in text
    assert "[NVIDIA_Jetson_Orin_NX_16GB_datasheet.pdf p.1]" in text
    assert "Several products match" in get_product(cat, "T5000")
    assert "No product in the catalog matches" in get_product(cat, "Raspberry Pi 5")


def test_demo_filter_question(cat):
    """Demo question 3: fanless at -20 °C on 24 V with at least 2 PoE ports."""
    result = find_products(cat, kind="system", supply_voltage_v=24, coldest_temp_c=-20, fanless=True,
                           min_poe_ports=2)
    assert "Checked 5 of 20 products" in result
    meets = group(result, "MEETS EVERY REQUIREMENT")
    unknown = group(result, "CANNOT BE CONFIRMED")
    fails = group(result, "DOES NOT MEET")
    assert "Vecow EAC-2100" in meets and meets.count("\n- ") == 1
    assert "AI Blox" in unknown and "number of PoE ports is not stated" in unknown
    assert "Aetina" in unknown and "cooling not stated" in unknown
    assert "Neousys" in fails and "Seeed" in fails and "end of life (EOL)" in fails
    assert "PoE ports: 1" in fails  # Seeed


def test_every_value_in_a_result_is_cited(cat):
    result = find_products(cat, kind="system", supply_voltage_v=24, fanless=True, min_camera_inputs=4,
                           keyword="railway, rail, train")
    for line in result.splitlines():
        for part in line.split("; "):
            if part.startswith(("[meets]", "- ")) and ":" in part and "not stated" not in part:
                assert ".pdf p." in part, part


def test_keyword_ignores_din_rail(cat):
    """'rail' must not match the Seeed's 'DIN rail' mounting."""
    result = find_products(cat, kind="system", keyword="rail")
    assert "Vecow EAC-2100" in group(result, "MEETS EVERY REQUIREMENT")
    assert "Seeed" not in group(result, "MEETS EVERY REQUIREMENT")


def test_modules_are_not_judged_on_system_specs(cat):
    result = find_products(cat, supply_voltage_v=24)
    na = group(result, "REQUIREMENT DOES NOT APPLY")
    assert na.count("(module)") == 11 and "carrier board" in na
    assert "Jetson TX2 (module)" in group(result, "DOES NOT MEET")  # the 12th module is end of life


def test_super_mode_and_power_mode_are_spelled_out(cat):
    result = find_products(cat, kind="module", min_ai_tops=150)
    assert "Super mode only" in result  # Orin NX 16GB: 157 TOPS only in Super mode
    result = find_products(cat, kind="module", max_power_w=20)
    assert "only in a lower power mode" in result


def test_tool_calls_from_a_model_are_forgiving(cat):
    assert "Vecow EAC-2100" in run_tool(cat, "find_products", {"supply_voltage_v": "24 V", "fanless": "true",
                                                               "coldest_temp_c": "-20", "kind": "system"})
    assert "No requirements given" in run_tool(cat, "find_products", {"fanless": "false"})
    assert "Ignored unknown arguments: colour" in run_tool(cat, "find_products", {"fanless": True, "colour": "red"})
    assert "There is no tool called" in run_tool(cat, "delete_everything", {})


def test_model_instructions_and_reply_format(cat):
    prompt = system_prompt(cat)
    assert "get_product" in prompt and "find_products" in prompt and "## Quick view" in prompt
    names = {t["function"]["name"] for t in TOOL_SPECS}
    assert set(REPLY_SCHEMA["properties"]["calls"]["items"]["properties"]["tool"]["enum"]) == names
    json.dumps(REPLY_SCHEMA)  # must serialise for the CLI


def test_demo_questions_parse():
    questions = demo_questions()
    assert len(questions) == 5
    assert all(q.endswith("?") for _, q in questions)


def test_citation_checker_catches_a_wrong_page():
    from agent.check_citations import check, values_by_page
    known = values_by_page()
    seeed = "Seeed_Studio_reComputer_Industrial_J2012_datasheet.pdf"
    assert check(f"AI performance 21 TOPS [{seeed} p.1]", known)  # 21 TOPS is printed on page 2
    assert not check(f"AI performance 21 TOPS [{seeed} p.2]", known)


def test_ip_rating_requirement(cat):
    result = find_products(cat, min_ip_rating="IP65")
    meets = group(result, "MEETS EVERY REQUIREMENT")
    assert "AI Blox" in meets and meets.count("\n- ") == 1  # IP67 covers IP65
    assert "IP40" in group(result, "DOES NOT MEET")  # Seeed
    assert "IP rating not stated" in group(result, "CANNOT BE CONFIRMED")
