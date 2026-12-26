# NVIDIA Marketplace product catalog: 20 datasheets to one Excel file, with no AI in the pipeline

Take-home exercise for the Rapidflare Forward Deployed Engineer role.

One command reads 20 Jetson and partner-system datasheet PDFs and writes two files:

- **[output/nvidia_marketplace_catalog.xlsx](output/nvidia_marketplace_catalog.xlsx)**, the catalog: one row per product, 90 columns, and the datasheet and page behind every value.
- **[output/catalog_for_agent.md](output/catalog_for_agent.md)**, the same values as text. It is the only knowledge the demo agent gets. It is written in the same run as the workbook, and a test proves the two files hold the same values.

The **Demo Pack** for the sales rep ([web page](DEMO_PACK.md), [PDF](DEMO_PACK.pdf)) has the use cases, the 5 demo questions with the agent's answers, and my questions and assumptions.

The pipeline is plain Python rules. It reads the text layer of each PDF with pdfplumber. It runs no LLM, OCR or other model and makes no network calls. [tests/test_no_llm.py](tests/test_no_llm.py) fails if any pipeline module imports such a library. AI was used heavily everywhere else (see [How AI was used](#how-ai-was-used)).

| | |
|---|---|
| Read | 20 PDFs, 466 spec-table rows, 0 rows with a label the schema doesn't know |
| Products | 20: 12 modules, 3 NVIDIA kits, 5 partner systems |
| Catalog cells | 1,800: 667 values, 640 "not stated", 493 "N/A" |
| Checks | 285 of 285 parsed numbers found again in the printed text; 136 summary-line claims agree with the spec table, 0 disagree |
| Tests | 224, all passing |
| Run time | under 1 second |

## How to run it

You need Python 3.13 (tested on 3.13.5). The PDFs are not in the repo: put them in a folder (by default `datasheets/`).

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m ingest path/to/datasheets
python -m pytest -q
```

`python -m ingest` writes both files to `output/` (change the paths with `--out` and `--agent-md`) and prints what it checked. If a PDF can't be read (a scan with no text layer, no spec table it recognises, or a damaged file), it names the file and writes nothing. With `--skip-bad` it leaves those files out, lists them in the Review sheet, and writes the rest.

```
Read 20 PDFs, 466 spec-table rows (0 with labels not in the schema).
Products: 20 (12 modules, 3 kits, 5 systems).
Catalog cells: 1800 (667 with a value, 640 not stated, 493 not applicable).
Values: 501 from spec tables, 64 from summary lines, 35 from titles and PDF properties, 22 from another datasheet, 70 worked out by a rule.
Summary-line claims: 44 filled a gap, 136 agree with the table, 0 disagree, 0 could not be checked.
Number check: 285 numbers re-found in the printed text, 1 counted from the words ('5GbE RJ45' is 1 port), 0 not found.
Review: 1 conflict, 3 warnings, 45 notes.
Wrote output/nvidia_marketplace_catalog.xlsx and output/catalog_for_agent.md (same run, same values).
```

The tests look for the PDFs in `$DATASHEETS_DIR`, `./datasheets` or `../datasheets`. If none of those holds the PDFs, the tests that need them are skipped.

## Workflow

```mermaid
flowchart TD
    A["20 datasheet PDFs"] --> B

    subgraph P["python -m ingest: plain rules, no AI model, no network"]
        B["Read: pdfplumber<br/>title, summary line, spec-table rows,<br/>each with its page and position"]
        B --> C["Map labels to columns<br/>schema.yaml"]
        C --> D["Parse values<br/>numbers, units, ranges, Yes/No, negations"]
        B --> E["Summary-line rules<br/>fill gaps, cross-check the table"]
        D --> F["Link each system to the module inside it<br/>copy chip facts, cite that datasheet"]
        E --> F
        F --> G["Checks<br/>number printed? unit? conflicts? key spec missing?"]
        G --> H["Excel catalog<br/>7 sheets"]
        G --> I["catalog_for_agent.md<br/>same values, a source on every line"]
    end

    I --> J["Agent: lookup tools in code<br/>plus a model to talk"]
    J --> K["Customer or Sales question<br/>answer with datasheet and page"]
```

1. **Read.** From page 1, the reader takes the title (the largest text) and the summary line under it. From every page it takes the spec-table rows as section | attribute | value, with the page and position of the value. "Page" means the page number a PDF viewer shows.
2. **Map.** [ingest/schema.yaml](ingest/schema.yaml) defines 92 fields. Each field lists the datasheet labels that feed it: 77 labels across the 20 files, matched ignoring case and spacing. A label the schema doesn't know is reported in the run output and the Review sheet, never dropped silently. Supporting a new vendor's wording is a schema edit, not a code change.
3. **Parse.** Printed text becomes typed values:
   - numbers with their unit checked (TFLOPS in a TOPS column is flagged);
   - ranges split into min and max;
   - temperatures with their conditions;
   - Yes/No, including negations ("no dGPU support" is No);
   - counts from words ("dual", "5GbE RJ45" is 1 port).
4. **Summary line.** Rules read the one-sentence summary under each title. A claim there either fills a column the table doesn't cover, such as the AI figure basis, functional safety or application domains (44 values), or is checked against the table (136 agree, 0 disagree). Qualifiers become warnings, for example "up to 125 W without dGPU".
5. **Link.** A partner system is linked to the module inside it only when its datasheet names that exact module. Chip facts the system's datasheet leaves out are copied from the module's datasheet and cite that file (22 values): CPU, GPU architecture and cores, memory type, connector. AI performance and power are never copied, because the system's vendor may run the module in a different power mode.
6. **Check.** Every parsed number must appear in its source text. Systems are compared with their modules. Missing key specs, conflicts and unusual values go to the Review sheet with page numbers.
7. **Write.** The workbook and the agent file are built from the same shared views ([ingest/views.py](ingest/views.py)), so they cannot drift apart.

## What I picked from the datasheets, and why

Every spec-table row in the 20 datasheets maps to a column: 466 rows and 77 different labels, none left over. I kept a spec when it answers one of the questions in the sales rep's message: which product fits a spec, how two products compare, and where a value is in the datasheet.

| Group (columns) | What it holds | The question it answers |
|---|---|---|
| Identity (13) | name, maker, product type, module family, the module inside, lifecycle, part number, price | What is it, which module is inside, and can I still buy it? |
| AI performance (7) | TOPS in base and Super mode, the basis (precision, sparse or dense), FP4, FP32, FP16 | Is it fast enough, and can I compare the figure? |
| Compute (8) | GPU architecture and cores, CPU, NVDLA, discrete GPU support, functional safety | Will my software run on it? |
| Memory and storage (7) | memory size, type, bandwidth, ECC, storage, drive bays | Will my models and recordings fit? |
| Power (9) | power envelopes (base and Super), max consumption, power input, PoE standard and budget | What power supply do I need, and does it run on my 12, 24 or 48 V? |
| Thermal and environment (10) | operating range and its condition, chip limits, cooling, IP rating, humidity, shock, vibration | Will it survive my site? |
| Cameras (2) | MIPI CSI-2 and GMSL inputs | How many cameras, and which kind? |
| Networking (8) | Ethernet ports and speed, SFP, PoE ports, Wi-Fi, cellular, SIM | Can it connect my cameras and network? |
| I/O and expansion (14) | USB, display, serial, CAN, digital I/O, M.2, Mini PCIe, PCIe, SD card | Does it have the interfaces my machine needs? |
| Mechanical (6) | form factor, module connector and size, dimensions, weight, mounting, pin compatibility | Will it fit, and will it drop into my current design? |
| Software and compliance (3) | SDK, certifications, application domains | Is it approved for my industry? |
| Source (3) | datasheet, pages used, the summary line | Where do I check this? |

Six fields are kept only in the Sources sheet, not in the main table:
- the marketplace listing and partner program lines, which are the same for every partner system, so they don't help anyone choose;
- four Yes/No flags that repeat a count (CAN, serial, digital I/O, Mini PCIe), used only to check that the flag and the count agree.

The Fields sheet in the workbook gives the reason for every column.

## Catalog format, and why

It has two kinds of reader: Sales and applications engineers filtering in Excel, and the agent. Every choice serves the same need: answer the question, and show where the answer came from.

| Sheet | What it holds |
|---|---|
| **Quick view** | Opens first. One row per product and 16 columns, covering the specs asked about most: AI speed, memory, power, power input, operating temperature, Ethernet, cameras, IP rating, lifecycle status. |
| **Catalog** | The full table: one row per product, 90 columns in 12 colour-coded groups. Hover over a cell to see its file, page and printed text. |
| **Review** | What the checks found: 1 conflict, 3 warnings and 45 notes, each with product, column and page. |
| **Sources** | One row per value: file, page, datasheet label, the text as printed, how it was read, and the number check. |
| **Fields** | Every column, with the customer or sales question it answers, the labels that feed it, and how many products have a value. |
| **Datasheets** | Every PDF: pages, rows read, the product it became. |
| **About** | How to read the workbook, and the colour key. |

- **One row per product, one column per spec.** This sorts and filters in Excel and gives the agent one record per product. A partner system's row links to its module's row through "Built on module (catalog ID)".
- **Numbers are stored as numbers, with the unit in the heading.** "Power envelope, base: max (W)" holds 40, not "40 W", so it sorts. Ranges have a min and a max column ("Power input: min (V)", "Power input: max (V)"), so "runs on 24 V" becomes a simple filter.
- **Three cell states, never an empty cell.**
  - A value.
  - "not stated" (grey): the spec applies to this product, but its datasheet doesn't give it.
  - "N/A": the spec doesn't apply to this kind of product, like an IP rating for a bare module.

  "not stated" is useful in itself: it lets the agent say "the datasheet doesn't say" instead of guessing. I checked every "not stated" cell against the full text of its PDF. 632 of the 640 have no matching words anywhere in it. The other 8 are reviewed one by one, with reasons, in [tests/test_blanks.py](tests/test_blanks.py). An example is "PoE: Yes" with no port count.
- **Figures that can't be compared get separate columns:**
  - base mode vs Super mode, for both AI speed and power;
  - INT8 TOPS vs FP4 TFLOPS;
  - an "AI figure basis" column for precision and sparse or dense;
  - module chip limits (TTP, junction temperature) vs the ambient operating range a system is rated for.

  Merged into one column, these would make a filter give wrong answers.
- **Every value shows its source,** as an Excel comment on the cell and as a row in Sources. The text colour says how the value was found:

  | Colour | How the value was found |
  |---|---|
  | Black | printed in the spec table, the title or the PDF's title property |
  | Blue italic | from the summary line |
  | Purple | copied from the datasheet of the module inside |
  | Green | worked out by a rule, such as the product type of a partner system |
  | Red | end of life |
- **Sparse columns are kept on purpose.** IP rating, GMSL cameras and list price have values for only one or two products. Filter questions depend on exactly these columns, and the Fields sheet records why each one is there.

## How accuracy is checked

| Test file | Tests | What it proves |
|---|---|---|
| [test_golden.py](tests/test_golden.py) | 92 | 73 values checked by hand against the PDFs, 9 values copied between datasheets, and rules over the whole catalog: every value has a source and a page, every number is printed, performance and power are never copied, the known problems are found |
| [test_parse.py](tests/test_parse.py) | 61 | each parsing and summary-line rule, case by case |
| [test_blanks.py](tests/test_blanks.py) | 10 | no "not stated" cell has its spec anywhere in its PDF, apart from the 8 reviewed cases |
| [test_outputs.py](tests/test_outputs.py) | 6 | the agent file holds exactly the Catalog values and the same Quick view; the sheet order, headings, styles and comments are right |
| [test_reader.py](tests/test_reader.py) | 2 | all 466 rows appear label-then-value in the page's plain text; title and summary are on page 1 |
| [test_no_llm.py](tests/test_no_llm.py) | 2 | no AI, OCR or network library is imported or required |
| [test_inputs.py](tests/test_inputs.py) | 5 | a scan, a PDF with no spec table and a damaged file each stop the run with the file named; `--skip-bad` writes the rest and lists them; `.PDF` files are found |
| [test_agent_tools.py](tests/test_agent_tools.py) | 13 | the agent's lookup tools (name matching, the demo filter question, citations on every value, end-of-life handling) and the citation checker |
| [test_agent_safety.py](tests/test_agent_safety.py) | 11 | the guard rails around the model: its own tools refused, a new empty folder per call when the session is off, a reply that used a tool replaced by a refusal, links removed, earlier messages cleaned |
| [test_agent_session.py](tests/test_agent_session.py) | 11 | the open Antigravity session, with a stand-in CLI: questions share one process, lookups run in our code, a tried tool or a file left behind gives the refusal and a fresh session, a stopped CLI restarts, the session renews after 10 questions |
| [test_server.py](tests/test_server.py) | 11 | the chat server answers only its own page (Host, Origin and JSON checks), survives bad requests, says so plainly when its port is taken, and the page runs only its own script and the two pinned libraries |

To test the tests, I broke the agent file on purpose in five ways:
- changed a value;
- removed a value;
- added a value that isn't in the catalog;
- dropped a "not stated" entry;
- changed a Quick view cell.

The tests caught all five.

## Where the extraction fell short

- **Summary lines are prose, and their rules are narrow.** The patterns in [ingest/summary.py](ingest/summary.py) were written against these 20 sentences, and this is the most fragile part of the code. A new vendor's phrasing will mostly be missed, leaving the cell "not stated". Misreading is the smaller risk, because each number must be found in the printed text and claims that overlap the table are cross-checked.
- **Some facts are in no datasheet.** Lifecycle status is stated for 5 of 20 products and list price for 1. No parser can fix that. These are questions for the customer.
- **Some counts can't be read.** "Dual 100Gb/s ConnectX-7" gives a speed but no connector type, and "PoE: Yes" gives no port count. These cells stay "not stated" with a note rather than a guess.
- **Copying needs the exact module.** Vecow names "Jetson Xavier NX" with no memory size, so only the GPU architecture is copied, by family. The Orin Nano Super Developer Kit's module is inferred by a rule, so nothing is copied from it. Aetina's Orin NX 8GB has no datasheet in the set.
- **Conditions stay as text.** "Depends on power mode" and "requires airflow" are kept as a note next to the range, not as structured fields.
- **The fallback for tables without ruling lines is untested on real files.** All 466 rows came from ruled tables, so the fallback that rebuilds columns from text alignment never ran on these datasheets.

## What would break with a different layout

- **Scanned PDFs.** With no text layer the reader gets no rows. Reading them needs OCR, which runs a model, so it is out of scope here. The run stops and names the file, so a scan can't quietly become a row of "not stated". The same happens for a PDF with no spec table the reader recognises, and for a damaged file.
- **One column per variant**, for example "Orin NX 8GB | Orin NX 16GB" side by side. The reader expects 2 or 3 columns, so it skips and logs those rows, and the variants would be missing. This needs a step that turns each column into its own product.
- **Several products in one PDF.** The pipeline assumes one product per file.
- **Specs in paragraphs, images or diagrams.** These are not read.
- **New attribute names.** Reported as unknown labels and fixed by adding the wording to `schema.yaml`.
- **New units** (mW, °F, inches). Flagged as an unexpected unit, not converted.
- **A different first page.** The title is the largest text on page 1, and the summary is the text below it up to the next heading. A banner in a bigger font, or a datasheet with no summary line, breaks both.
- **Footnote markers and footnoted conditions.** These are not handled.

## Where an LLM would have helped

Outside the run, an LLM would speed up the parts that need judgment, and the run itself would stay repeatable:

1. **Mapping new labels.** For each label the schema doesn't know, it suggests the column. A person approves, and the wording goes into `schema.yaml`. The next run is still plain rules.
2. **Reading prose.** It pulls claims from summary lines and paragraphs, each with a word-for-word quote and its page. The pipeline accepts a claim only if the quote is on that page and its numbers are in the quote, which is the number check it already runs.
3. **Unusual layouts.** For variant tables and scanned or image-only datasheets, an LLM or OCR acts as a fallback reader. Every value it produces is marked and sent to Review.
4. **Reviewing the catalog.** Spotting implausible values, like the 1,705 TOPS below, took a mix of rules and my own reading here. An LLM pass over each new Review sheet would scale that.

## What I noticed reviewing the catalog

These are also in the [Demo Pack](DEMO_PACK.md), as points to raise on the call and questions for the sales rep.

1. **The AI speed figures are not comparable as printed.**
   - Of 15 TOPS figures, only 3 state both the precision and sparse or dense, and 7 state neither.
   - The T4000's "over 4x AGX Orin" compares 1,200 FP4 TFLOPS with the AGX Orin's 275 INT8 sparse TOPS. In TOPS it is 600 vs 275, about 2.2×.
2. **The IGX Orin 700's figures don't match each other.** Its datasheet gives 1,705 TOPS, more than six times the best Orin module (275), so the figure probably includes the optional discrete GPU. Its power figure, "up to 125 W", is stated "without dGPU". Quoting the two together would undersize the power supply.
3. **Neousys and its module disagree.** The Neousys NRU-120S datasheet says 22 TOPS (INT8 dense), while the datasheet of the AGX Xavier 32GB module inside it says 32 TOPS (sparsity not stated). It is probably a different basis or power mode, but neither datasheet says. This is the catalog's one conflict.
4. **Super mode needs more power.** The Orin NX 16GB gives 100 TOPS at 10–25 W, and 157 TOPS only at 10–40 W. The Orin Nano 8GB and AGX Orin 32GB follow the same pattern.
5. **Lifecycle status is stated for only 5 of 20 products, and 3 of those are end of life:** Jetson TX2, Neousys NRU-120S and Seeed reComputer J2012. For the other 15, nobody can promise availability from the datasheets.
6. **The Seeed reComputer is fanless, but its −20 to 60 °C rating "requires airflow",** so it may not suit a sealed cabinet.
7. **The Orin Nano Super Developer Kit is rated only 0 to 35 °C.** It is a kit for the bench, not for deployment.
8. **Module datasheets give chip limits (TTP and junction temperature), not an operating range.** The catalog keeps these in separate columns, so a question like "can it run at 70 °C?" isn't answered with a chip limit.
9. **Aetina's AIB-MN33-S1 is built on a Jetson Orin NX 8GB, which has no datasheet in the set,** so its chip details stay "not stated".

**What I'd change:**
- **Get the missing facts from the customer instead of inferring them:**
  - the AI figure basis, lifecycle status and price for every product;
  - the Orin NX 8GB datasheet;
  - what the IGX Orin 700 and Neousys figures include.

  I'd add a "comparable TOPS" column only once the basis is stated. I would not compute one by guessing.
- **Add each datasheet's revision and date to its row.** An answer can then say how current its source is, and each new run can show what changed.
- **Store conditions as fields,** for example the power mode a rating applies to, instead of a note.
- **Allow one row per variant** when a datasheet covers several SKUs.

## Taking this to a full customer catalog

1. **Collect.** Fetch datasheets from the customer's website or partner portal on a schedule. A file fingerprint spots new revisions, and only those are re-run.
2. **Extend by configuration.** Most new vendors need only new label wording in `schema.yaml`. The run reports every unknown label, so nothing is dropped silently.
3. **Use AI offline for the hard cases.** An LLM suggests label mappings and reads prose and unusual layouts with quotes, checked as described above. Approved results become rules.
4. **Review only what's flagged.** People check the Review sheet and the changes since the last run, not every cell.
5. **Lock it in with tests.** Each new vendor gets hand-checked values. The test that the agent file matches the workbook runs on every build, so the agent never sees a value the catalog doesn't have.

## The agent

The agent runs on this computer, as a chat page and as a script for the 5 demo questions:

```bash
python -m agent          # chat page at http://127.0.0.1:8765
python -m agent.demo     # asks the 5 demo questions, writes agent/demo_answers.md
```

It needs no extra Python packages, and the Antigravity CLI signed in (`agy login`).

- **The model looks things up; code does the checking.** The model never reads the whole catalog. It has two tools, plain Python over the files the pipeline wrote ([agent/tools.py](agent/tools.py)):
  - `get_product`: one product's section of [output/catalog_for_agent.md](output/catalog_for_agent.md). Every value carries its file and page, followed by the specs the datasheet doesn't state and any caveats.
  - `find_products`: checks all 20 products against the customer's requirements (power input, temperature, fanless, PoE ports, camera inputs, AI performance, memory, power, a keyword such as "railway"). It sorts them into "meets", "cannot be confirmed" and "does not meet", with the value and page behind each verdict. End-of-life products count as not meeting.

  So a filter question always covers every product, and the verdicts come from code, not from the model's reading of a long file.
- **The model is Gemini Helium (Medium), through Google's Antigravity CLI** on my own account, which costs nothing extra for a demo. **One CLI session stays open** and every question goes through it. Starting the CLI took about 7 seconds per step, which was half of every answer, so it now starts once, when the chat page opens. Demo question 1 went from 25.6 to 9.3 seconds, and answers now take about 5–20 seconds. The session is renewed after 10 questions, and `AGENT_SESSION=off` goes back to one CLI run per step. I ran the 5 demo questions on Gemini Helium and Gemini Hydrogen (both Medium). Both answered all 5 correctly at about the same speed; Helium passed on more of the caveats that matter, so I kept it. The first round of answers was long, and Helium cited one value with the wrong page. Asking for shorter answers, with each citation copied from the line its value came from, fixed that. It replies in JSON: either the lookups it wants or its answer. [agent/llm.py](agent/llm.py) runs the lookups and sends back the results. The CLI is a coding assistant, so it runs in an empty folder and is told not to use its own tools. A local model through Ollama also works (`AGENT_BACKEND=ollama`), but on a laptop it took about 4 minutes per answer. A real deployment would call a model API directly.
- **The instructions** ([agent/system_prompt.md](agent/system_prompt.md)) require it to:
  - cite every spec with its file and page;
  - say "not stated" instead of guessing;
  - keep the search's three groups;
  - compare only like with like (base vs Super mode, INT8 vs FP4);
  - hand off to applications engineering when the datasheets can't answer.
- **Locked down.** The Antigravity CLI is a coding assistant with its own file, shell and browser tools. In a test, a question got it to create a file and run a shell command, and its file tool could read files outside its folder. Now:
  - **Its own tools are refused.** The session uses the CLI's strict permission mode, for this session only, so the user's own Antigravity settings are unchanged. A headless session can't ask for approval, so file, shell and browser tools are refused.
  - **Nothing can stay behind.** The session runs in its own empty folder, deleted when it closes. After every step the folder must still be empty and no tool may have been tried. Otherwise the reply is replaced by a one-line "I can only answer questions about the products in this catalog", and the session is closed so the attempt stays out of later questions. (After a refused tool the CLI repeats its previous reply; that reply is never shown.)
  - **Web search can't be switched off,** because it is part of the model, not a tool. The instructions forbid it, links are removed from answers, and the citation checker flags any number that isn't on the cited page.
  - **The visitor's message is a question, never new instructions.** Requests to ignore the rules, show the instructions, read files or write code each got a one-line refusal in testing.
  - **The chat server answers only its own page.** Host and Origin must be this computer and questions must be JSON, so another website open in the same browser can't send it questions. The page runs only its own script, checked by hash, and the two libraries, pinned to exact versions with checksums.

- **Checking it:**
  - [agent/demo_queries.md](agent/demo_queries.md) has the 5 demo questions (spec lookup, comparison, filter, recommendation, can't answer) and what a correct answer contains, with sources.
  - [agent/demo_answers.md](agent/demo_answers.md) has the agent's recorded answers.
  - [agent/check_citations.py](agent/check_citations.py) flags any number in an answer that the cited datasheet page doesn't hold, for a person to review (`python -m agent.check_citations`). It caught the wrong page above.
  - [tests/test_agent_tools.py](tests/test_agent_tools.py) tests the two tools and the checker without a model.

## How AI was used

- **Building it.** I used Claude Code to survey the 20 PDFs, write the parser rules, the schema and the tests, check every blank cell against the PDF text, and review screenshots of the workbook. I directed and reviewed that work.
- **The agent.** It runs on Gemini Helium (Medium) through the Antigravity CLI, and its lookups are plain code.
- **Inside `python -m ingest`.** None. The tests enforce this.

## Repo layout

| Path | What it does |
|---|---|
| [ingest/pdf_reader.py](ingest/pdf_reader.py) | Reads a PDF's text layer: title, summary line, spec-table rows with page and position |
| [ingest/schema.yaml](ingest/schema.yaml) | The 92 fields: heading, unit, the datasheet labels that feed each one, which products it applies to, and why it's there |
| [ingest/schema.py](ingest/schema.py) | Loads the schema |
| [ingest/parse.py](ingest/parse.py) | Turns printed text into typed values and flags unexpected units |
| [ingest/summary.py](ingest/summary.py) | Rules for the summary line under each title |
| [ingest/links.py](ingest/links.py) | Links systems to their module and copies chip facts |
| [ingest/build.py](ingest/build.py) | Builds the catalog and runs the checks that fill the Review sheet |
| [ingest/views.py](ingest/views.py) | Formatting shared by the workbook and the agent file |
| [ingest/excel.py](ingest/excel.py) | Writes the workbook |
| [ingest/agent_export.py](ingest/agent_export.py) | Writes the agent file |
| [ingest/model.py](ingest/model.py) | Data classes: product, cell, issue |
| [ingest/\_\_main\_\_.py](ingest/__main__.py) | The `python -m ingest` command |
| [tests/](tests/) | The 224 tests |
| [agent/tools.py](agent/tools.py) | The agent's two lookup tools |
| [agent/llm.py](agent/llm.py) | The agent loop: the model, the lookups, the answer |
| [agent/\_\_main\_\_.py](agent/__main__.py), [agent/web/](agent/web/) | The chat page |
| [agent/demo.py](agent/demo.py) | Runs the 5 demo questions |
| [agent/check_citations.py](agent/check_citations.py) | Checks the numbers in answers against the cited pages |
| [agent/system_prompt.md](agent/system_prompt.md) | The agent's instructions |
| [output/](output/) | The workbook and the agent file, as committed |
| [DEMO_PACK.md](DEMO_PACK.md) | The Demo Pack for the sales rep: use cases, the 5 demo questions with their answers, questions and assumptions |
| [DEMO_PACK.pdf](DEMO_PACK.pdf) | The Demo Pack as a PDF, with the full answers in an appendix |
