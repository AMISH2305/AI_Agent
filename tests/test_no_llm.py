"""The brief: no LLM or AI model inside the ingestion pipeline. Fail if one is imported or required."""

import ast
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
BANNED = {
    # LLM APIs and frameworks
    "openai", "anthropic", "langchain", "langchain_openai", "llama_index", "cohere", "mistralai", "ollama",
    "google", "vertexai", "litellm",
    # Model runtimes, OCR and AI layout tools
    "torch", "tensorflow", "transformers", "sentence_transformers", "onnxruntime", "pytesseract", "easyocr",
    "pymupdf4llm", "pymupdf_layout", "unstructured", "docling", "marker",
    # Network clients: the pipeline never calls out
    "requests", "httpx", "aiohttp", "urllib3",
}


def imported_modules(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            names.add(node.module.split(".")[0])
    return names


def test_pipeline_imports_no_ai_or_network_library():
    for path in sorted((REPO / "ingest").glob("*.py")):
        bad = imported_modules(path) & BANNED
        assert not bad, f"{path.name} imports {sorted(bad)}"


def test_requirements_name_no_ai_library():
    lines = (REPO / "requirements.txt").read_text(encoding="utf-8").splitlines()
    packages = {line.split("==")[0].strip().lower().replace("-", "_") for line in lines
                if line.strip() and not line.startswith("#")}
    assert not packages & BANNED, sorted(packages & BANNED)
