# Demo Pack: NVIDIA Marketplace product assistant

For the sales rep, to read before Tuesday's dry run and Thursday's 30-minute call with NVIDIA Marketplace's Director of Applications Engineering and two people from their Sales team.

## In one minute

- **What we built:** an assistant that answers product questions from NVIDIA Marketplace's own 20 datasheets: 12 Jetson modules, 3 NVIDIA kits and 5 partner systems. Every spec in an answer comes with the datasheet and page where it's printed.
- **How:** a Python program reads the 20 PDFs and builds one Excel catalog in under a second, with no AI in that step. The assistant answers only from that catalog.
- **The problem it solves:** the questions their applications engineers answer all day: which product fits a spec, how two products compare, and where a value is in the datasheet. Website customers get those answers themselves instead of emailing.
- **Why us, not the generic chatbot:**
  - it checks all 20 products;
  - it cites a page for every number;
  - it knows where these datasheets mislead;
  - when the datasheet doesn't say, it hands the question to their team instead of guessing.
- **Proof:** 5 demo questions, one of each type. All 5 got the right answer, with sources (section 2).

## 1. The catalog

**Download:** [nvidia_marketplace_catalog.xlsx](https://github.com/AMISH2305/AI_Agent/raw/main/output/nvidia_marketplace_catalog.xlsx). It opens in Excel, Numbers or Google Sheets. The README explains its format in [Catalog format, and why](https://github.com/AMISH2305/AI_Agent#catalog-format-and-why), and why each spec was picked in [What I picked from the datasheets, and why](https://github.com/AMISH2305/AI_Agent#what-i-picked-from-the-datasheets-and-why).

**How to read it:**
- **Quick view:** start here. It has one row per product and the 14 specs people ask about most, such as AI speed, memory, power, power input, operating temperature, cameras and lifecycle status.
- **Catalog:** everything, in 20 rows and 90 columns, ready to filter and compare.
- **The source of a value:** hover over any cell to see the datasheet and page it came from.
- **Grey "not stated":** the datasheet doesn't give it, so nobody should guess.
- **Grey "N/A":** the spec doesn't apply, for example an IP rating on a bare module.
- **Red:** end of life.
- **Orange:** a value to check. The **Review** sheet explains each one.

**Worth quoting:**
- Every value records its datasheet and page.
- All 285 numbers the program read were found again in the printed text.

## 2. Use cases and demo questions

### The use cases

| Use case | Who asks | What happens today | Demo question |
|---|---|---|---|
| Find a product that fits a set of requirements | Website customers, distributors | They email applications engineering | 3 (filter), 4 (recommend) |
| Compare two products, or check a claim | Customers, NVIDIA Marketplace Sales | An engineer reads both datasheets | 2 |
| Look up a spec and where it's printed | Distributors, customers, Sales on a call | An engineer finds the page | 1 |
| Pass on what the datasheets can't answer | Anyone | A guessed answer, or a long email thread | 5 |

**Suggested order on the call:**
1. Start with what their website customers would ask: question 4, then 3.
2. Then the engineers' questions: 1 and 2.
3. End on 5, so the last thing they see is the assistant declining to guess.

Each answer takes about 5 to 20 seconds. Use the wait to say what a careless answer would get wrong, the "trap" under each question.

### Question 1: look up a spec, and where it is in the datasheet

**Who'd ask:** a distributor, or a customer's engineer choosing a power supply.

> How much power does the Jetson Orin NX 16GB need to reach its 157 TOPS, and where is that in the datasheet?

**The answer, in short:**
- 157 TOPS is the Super mode figure. Super mode needs the 10–40 W power envelope (Orin NX 16GB datasheet, page 1).
- In base mode, the module gives 100 TOPS at 10–25 W (page 1).
- It points to the summary line on page 1 where this appears.
- It warns that the datasheet doesn't say whether the figure is sparse or dense, so it may not compare directly with other products.

**The trap:** quoting 157 TOPS next to the 10–25 W figure undersizes the power supply.

<details><summary>The assistant's full answer (24 seconds)</summary>

To reach 157 TOPS, the NVIDIA Jetson Orin NX 16GB needs **Super mode**, which has a power envelope of **10–40 W** (40 W max) [NVIDIA_Jetson_Orin_NX_16GB_datasheet.pdf p.1]. That appears on **page 1** of `NVIDIA_Jetson_Orin_NX_16GB_datasheet.pdf`, including in the summary line: "up to 157 INT8 TOPS (Super mode), ... 10–40W" [NVIDIA_Jetson_Orin_NX_16GB_datasheet.pdf p.1, summary line].

- **Super mode:** 157 TOPS with a 10–40 W power envelope [NVIDIA_Jetson_Orin_NX_16GB_datasheet.pdf p.1].
- **Base mode:** 100 TOPS with a 10–25 W power envelope [NVIDIA_Jetson_Orin_NX_16GB_datasheet.pdf p.1].
- **Caveat:** The AI performance basis is INT8 TOPS, but the datasheet does not state whether it is sparse or dense [NVIDIA_Jetson_Orin_NX_16GB_datasheet.pdf p.1, summary line], so these figures may not be directly comparable with products whose sparsity is stated.

</details>

### Question 2: compare products

**Who'd ask:** NVIDIA Marketplace's own Sales team, or a customer checking a marketing claim.

> Compare the Jetson AGX Thor T5000 and the Jetson T4000. Is the T4000 really "over 4x" an AGX Orin?

**The answer, in short:**
- **A side-by-side table, with a page on every row:**
  - AI speed: T5000 1,035 TOPS, T4000 600 TOPS.
  - Memory: 128 GB vs 64 GB.
  - Power: 40–130 W vs 40–70 W.
- **On "over 4x":** the claim is in the T4000's summary line.
  - It only works out by dividing the T4000's 1,200 FP4 TFLOPS by the AGX Orin 64GB's 275 INT8 TOPS. FP4 and INT8 are different measures, so that isn't like for like.
  - Counted in TOPS, it is 600 vs 275, about 2.2 times.
  - Even 2.2 times assumes both figures were measured the same way, and neither Thor datasheet says how.

**The trap:** repeating "over 4x" as fact. This is the moment to show the Director we read their datasheets closely.

<details><summary>The assistant's full answer (36 seconds)</summary>

The Jetson AGX Thor T5000 has roughly 1.7× the rated AI compute, twice the memory, and nearly double the maximum power envelope of the Jetson T4000 (both Blackwell-generation Jetson Thor modules). The T4000 datasheet's "over 4x AGX Orin AI compute" claim cannot be confirmed on a like-for-like basis: it only exceeds 4× if you compare **FP4 TFLOPS** against **INT8 TOPS**, which are not comparable units.

| Spec | Jetson AGX Thor T5000 | Jetson T4000 |
|---|---|---|
| Architecture / family | Blackwell / Jetson Thor [NVIDIA_Jetson_AGX_Thor_T5000_datasheet.pdf p.1] | Blackwell / Jetson Thor [NVIDIA_Jetson_T4000_datasheet.pdf p.1] |
| AI performance, base (TOPS) | 1035 (precision/sparsity not stated) [NVIDIA_Jetson_AGX_Thor_T5000_datasheet.pdf p.1] | 600 (precision/sparsity not stated) [NVIDIA_Jetson_T4000_datasheet.pdf p.1] |
| FP4 AI performance (TFLOPS) | 2070 [NVIDIA_Jetson_AGX_Thor_T5000_datasheet.pdf p.1] | 1200 [NVIDIA_Jetson_T4000_datasheet.pdf p.1] |
| FP32 performance, base (TFLOPS) | 8.064 [NVIDIA_Jetson_AGX_Thor_T5000_datasheet.pdf p.1] | 4.7 [NVIDIA_Jetson_T4000_datasheet.pdf p.1] |
| GPU CUDA cores / CPU cores | 2560 / 14 [NVIDIA_Jetson_AGX_Thor_T5000_datasheet.pdf p.1] | 1536 / 12 [NVIDIA_Jetson_T4000_datasheet.pdf p.1] |
| Memory | 128 GB LPDDR5X [NVIDIA_Jetson_AGX_Thor_T5000_datasheet.pdf p.1] | 64 GB LPDDR5X [NVIDIA_Jetson_T4000_datasheet.pdf p.1] |
| Memory bandwidth, base | 273 GB/s [NVIDIA_Jetson_AGX_Thor_T5000_datasheet.pdf p.1] | 273 GB/s [NVIDIA_Jetson_T4000_datasheet.pdf p.1] |
| Power envelope, base | 40–130 W [NVIDIA_Jetson_AGX_Thor_T5000_datasheet.pdf p.1] | 40–70 W [NVIDIA_Jetson_T4000_datasheet.pdf p.1] |
| Max TTP / junction temp | 80 °C / 115 °C [NVIDIA_Jetson_AGX_Thor_T5000_datasheet.pdf p.1] | 75 °C / 115 °C [NVIDIA_Jetson_T4000_datasheet.pdf p.1] |
| Max Ethernet speed / PCIe gen | 25 Gb/s / Gen 5 [NVIDIA_Jetson_AGX_Thor_T5000_datasheet.pdf p.1] | Not stated |
| Module size / connector | 100 × 87 mm / 699-pin B2B [NVIDIA_IGX_T5000_datasheet.pdf p.1]* | Not stated |

\*The T5000 mechanical dimensions come from the IGX T5000 datasheet, which says it is form-factor and pin-compatible with Jetson T5000 (matched by name to Jetson AGX Thor T5000). Note that max TTP and junction temperatures are module limits, not ambient operating temperatures. Neither datasheet states a lifecycle status, price, ECC, camera inputs, or Ethernet port count.

**Is the T4000 really "over 4x" an AGX Orin?**

The T4000 summary states: "over 4x AGX Orin AI compute with high energy efficiency" [NVIDIA_Jetson_T4000_datasheet.pdf p.1]. That claim mixes incompatible metrics:

- **FP4 TFLOPS vs. INT8 TOPS (not comparable):** Dividing the T4000's 1200 FP4 TFLOPS [NVIDIA_Jetson_T4000_datasheet.pdf p.1] by the AGX Orin 64GB's 275 INT8 TOPS (sparse) [NVIDIA_Jetson_AGX_Orin_64GB_datasheet.pdf p.1] gives ~4.36× (or more against the 32GB and Industrial models), but FP4 TFLOPS are not comparable with INT8 TOPS.
- **TOPS vs. TOPS (basis may still differ):** The T4000's 600 TOPS [NVIDIA_Jetson_T4000_datasheet.pdf p.1] has no stated precision or sparsity, so it may not be directly comparable either. As raw numbers, 600 TOPS is ~2.2× the AGX Orin 64GB's 275 INT8 TOPS (sparse) [NVIDIA_Jetson_AGX_Orin_64GB_datasheet.pdf p.1], ~2.4× the AGX Orin Industrial's 248 INT8 TOPS (sparsity not stated) [NVIDIA_Jetson_AGX_Orin_Industrial_datasheet.pdf p.1], and 3.0× the AGX Orin 32GB's 200 INT8 TOPS (sparse) in base mode (or ~2.5× its 241 INT8 TOPS Super mode) [NVIDIA_Jetson_AGX_Orin_32GB_datasheet.pdf p.1].
- **FP32, base (same basis):** The T4000 is rated at 4.7 TFLOPS [NVIDIA_Jetson_T4000_datasheet.pdf p.1], which is lower than the AGX Orin 64GB (5.3 TFLOPS) [NVIDIA_Jetson_AGX_Orin_64GB_datasheet.pdf p.1] and AGX Orin Industrial (4.8 TFLOPS) [NVIDIA_Jetson_AGX_Orin_Industrial_datasheet.pdf p.1], and ~1.24× the AGX Orin 32GB (3.8 TFLOPS) [NVIDIA_Jetson_AGX_Orin_32GB_datasheet.pdf p.1].

Because the T4000 and AGX Thor T5000 datasheets do not state the precision or sparsity of their TOPS figures, I cannot confirm an exact apples-to-apples AI speedup over AGX Orin. I can pass this to the NVIDIA Marketplace applications engineering team, who will reply by email. Would you like me to do that?

</details>

### Question 3: filter by requirements

**Who'd ask:** a website customer building outdoor or factory equipment.

> Which systems can run fanless at −20 °C on a 24 V supply and power at least 2 PoE cameras?

**The answer, in short:** it checks all 5 partner systems and sorts them into three groups.
- **Meets every requirement:** the Vecow EAC-2100.
  - 9–50 V power input.
  - −20 to 65 °C.
  - Fanless.
  - 2 PoE ports.
  - Still being made.
- **Can't be confirmed (it offers to ask applications engineering about both):**
  - AI Blox MX1010-1: the datasheet says "PoE: Yes" but not how many ports.
  - Aetina AIB-MN33-S1: the datasheet doesn't say how it is cooled.
- **Doesn't meet:**
  - Neousys NRU-120S: end of life.
  - Seeed reComputer J2012: 1 PoE port, and end of life. The answer also notes it is fanless, but its temperature rating "requires airflow".

**The trap:** recommending an end-of-life product, or dropping the two systems whose datasheets leave a spec out. A chatbot that reads only a few pages can't promise it checked every product.

<details><summary>The assistant's full answer (33 seconds)</summary>

One partner system in the catalog meets every requirement: the **Vecow EAC-2100**. Two others cannot be confirmed because a required spec is not stated in their datasheets, and two do not meet the requirements.

**Meets every requirement**
- **Vecow EAC-2100**: Fanless [Vecow_EAC_2100_datasheet.pdf p.1], -20 to 65 °C (depends on power mode) [Vecow_EAC_2100_datasheet.pdf p.1], 9–50 V input [Vecow_EAC_2100_datasheet.pdf p.1], 2 PoE ports [Vecow_EAC_2100_datasheet.pdf p.1], Active [Vecow_EAC_2100_datasheet.pdf p.1].

**Cannot be confirmed**
- **AI Blox Blox - MX1010-1**: PoE is listed as Yes, but the datasheet does not state the number of PoE ports or lifecycle status [AI_Blox_Blox_MX1010_1_datasheet.pdf p.1]. Meets fanless, -25 to 60 °C, and 12–24 V [AI_Blox_Blox_MX1010_1_datasheet.pdf p.1].
- **Aetina AIB-MN33-S1**: The datasheet does not state the cooling method (fanless or not). Meets 2 PoE ports, -25 to 80 °C (depends on power mode), 12–24 V, and Active status [Aetina_AIB_MN33_S1_datasheet.pdf p.1].

**Does not meet**
- **Neousys NRU-120S**: End of life (EOL) [Neousys_NRU_120S_datasheet.pdf p.2] — not for new designs.
- **Seeed Studio reComputer Industrial J2012**: Only 1 PoE port [Seeed_Studio_reComputer_Industrial_J2012_datasheet.pdf p.1] and end of life (EOL) [Seeed_Studio_reComputer_Industrial_J2012_datasheet.pdf p.2] (note: listed as fanless, its -20 to 60 °C rating requires airflow [Seeed_Studio_reComputer_Industrial_J2012_datasheet.pdf p.1]).

If you want to confirm the PoE port count for the AI Blox Blox - MX1010-1 or the cooling method for the Aetina AIB-MN33-S1, I can pass this to the NVIDIA Marketplace applications engineering team, who will reply by email. Would you like me to do that?

</details>

### Question 4: recommend for a use case

**Who'd ask:** a company fitting AI cameras to trains, through the website.

> We're adding AI video analytics to trains: 4 cameras, powered from the train's 24 V supply, and no fans. What do you recommend?

**The answer, in short:** the Vecow EAC-2100.
- **Why it fits:**
  - 4 GMSL camera inputs.
  - 9–50 V power input.
  - Fanless (page 1).
  - Lists railway as an application (page 2).
  - EN50155 and EN50121-3-2 rail certifications (page 1).
  - MIL-STD-810G shock and vibration (page 2).
- **Caveats it gives before ordering:**
  - Only 2 of its 4 Ethernet ports have PoE, so 4 PoE cameras would need an external switch or injectors. The Neousys NRU-120S has 4 PoE ports but is end of life.
  - The datasheet doesn't state the IP rating, which matters on a train. Nor does it state the power consumption, the PoE power budget, or how long the product will be available. The assistant offers to ask applications engineering.
  - Whether 21 TOPS is enough depends on their AI model and the 4 camera streams, which a datasheet can't tell you.
- **It ends by asking:** are the cameras GMSL or PoE?

**The trap:** a generic answer like "any Jetson box will do", without checking power input, cooling and rail certification.

<details><summary>The assistant's full answer (33 seconds)</summary>

I recommend the **Vecow EAC-2100**. It is the only active system in the catalog that meets all of your requirements (4 camera inputs, 24 V supply, fanless) and is built and certified for railway use.

**Why it fits**
- **4 cameras:** 4 GMSL camera inputs [Vecow_EAC_2100_datasheet.pdf p.1].
- **24 V supply:** 9–50 V power input [Vecow_EAC_2100_datasheet.pdf p.1].
- **No fans:** Fanless cooling [Vecow_EAC_2100_datasheet.pdf p.1].
- **Train / railway suitability:** Lists `railway` under application domains [Vecow_EAC_2100_datasheet.pdf p.2] and carries EN50155 and EN50121-3-2 certifications (along with CE and FCC) [Vecow_EAC_2100_datasheet.pdf p.1]. Shock rating is MIL-STD-810G, Method 516.7, Procedure I, and vibration rating is MIL-STD-810G, Method 514.7, Procedure I, Category 4 [Vecow_EAC_2100_datasheet.pdf p.2].
- **Operating temperature:** -20 to 65 °C, depending on power mode [Vecow_EAC_2100_datasheet.pdf p.1].
- **Status:** Active [Vecow_EAC_2100_datasheet.pdf p.1]. (Note: the Neousys NRU-120S also covers 24 V via 8–35 V input, offers Fan/Fanless cooling, and has 4 PoE ports [Neousys_NRU_120S_datasheet.pdf p.1], but it is EOL and not for new designs [Neousys_NRU_120S_datasheet.pdf p.2].)

**Caveats before ordering**
- **Camera interface:** The 4 camera inputs are GMSL [Vecow_EAC_2100_datasheet.pdf p.1]. The system has 4 Ethernet ports (up to 1 Gb/s), but only 2 support PoE (802.3at) [Vecow_EAC_2100_datasheet.pdf p.1], so it will not directly power 4 PoE cameras without an external switch or injectors.
- **Not stated in the datasheet:** IP rating (important for vehicle/dusty/wet installations), maximum power consumption (W), PoE power budget (W), and how long the product will be available are not stated. If you need those values confirmed, I can pass this to the NVIDIA Marketplace applications engineering team, who will reply by email.
- **AI performance:** Rated at 21 TOPS (base) [Vecow_EAC_2100_datasheet.pdf p.2], with no precision or sparsity stated—so it may not be directly comparable with other TOPS figures. Whether 21 TOPS is enough depends on your AI model and the 4 camera streams, which the datasheet cannot tell you.
- **Module note:** It is built on `Jetson Xavier NX` [Vecow_EAC_2100_datasheet.pdf p.1], which does not have a separate datasheet in this catalog.

Are your 4 cameras GMSL, or are they PoE/Ethernet cameras?

</details>

### Question 5: a question the datasheets can't answer

**Who'd ask:** a medical device maker.

> Is the IGX Orin 700 certified to IEC 60601 for medical equipment, and what does it cost?

**The answer, in short:**
- It says the datasheet lists no certifications and no price.
- It gives what the datasheet does state: functional safety, and availability until 2033 (a 10-year lifecycle).
- It offers to pass the question to applications engineering, who reply by email.

**The trap:** IGX is often described as a platform for medical devices, so a chatbot answering from general knowledge may say yes. A wrong yes on a medical certification is exactly what an applications team can't afford.

<details><summary>The assistant's full answer (23 seconds)</summary>

The datasheet for the NVIDIA IGX Orin 700 does not state any certifications (including IEC 60601 for medical equipment) or a list price.

What the datasheet does state that comes closest:
- **Functional safety:** Yes [NVIDIA_IGX_Orin_700_datasheet.pdf p.1, summary line]
- **Lifecycle / availability:** 10-year lifecycle, available until 2033 [NVIDIA_IGX_Orin_700_datasheet.pdf p.1, summary line]

I can pass this to the NVIDIA Marketplace applications engineering team, who will reply by email. Would you like me to do that?

</details>

### If they ask their own questions

These were also tested, and answered correctly with sources:
- **"What can replace the Jetson TX2 in an existing design?"**
  - It says there is no drop-in replacement in the catalog: the TX2 uses a 400-pin connector that no other module shares.
  - It suggests the Orin Nano 8GB, which is the closest on memory and power, and the Orin NX 16GB for more AI speed. Both need a new carrier board.
  - It asks whether they can redesign the board and must stay at 15 W. This one takes about a minute.
- **"Is the Vecow EAC-2100 IP67 rated, and can it run YOLOv8 on 4 cameras at 30 fps?"** It says the datasheet states no IP rating. It gives the specs that are stated, and says the datasheet can't tell whether 21 TOPS is enough for their model.
- **"What does the Jetson Orin Nano 8GB cost, and can you get me a quote by Friday?"** It says the catalog lists no price, promises nothing, and offers to pass the request to applications engineering.

## 3. Why us, not a generic chatbot

| What we say | The proof on the call |
|---|---|
| It checks every product, not just the pages that look relevant | Question 3: all 5 systems sorted, including the 2 it couldn't confirm |
| Every number has a source | Every answer gives the datasheet and page; the catalog shows the source of any cell |
| It knows where these datasheets mislead | Question 1: Super mode power. Question 2: FP4 vs INT8. Question 3: "fanless" but "requires airflow". End-of-life products are never recommended |
| It doesn't guess | Question 5, and the "can't be confirmed" group in question 3 |
| It stays on task, and can't be turned against them | Tested with requests to ignore its rules, show its instructions, read files on the computer, or write code. Each got a one-line refusal and a suggested product question |
| It's built from their own data | One command rebuilds the catalog from the PDFs in under a second, so a new datasheet means a re-run, not a project |

### What we found in their datasheets

These are worth raising with the Director: they show we understand the products. Each one is also a question in section 4.
1. **Most AI speed figures can't be compared directly.** Only 3 of 15 TOPS figures say how they were measured (precision, and sparse or dense).
2. **The IGX Orin 700's figures don't match each other.**
   - Its 1,705 TOPS probably includes the optional add-in graphics card.
   - Its "up to 125 W" is stated "without dGPU", that is, without that card.
   - Quoted together, they undersize the power supply.
3. **The Neousys NRU-120S and its module disagree.** The system's datasheet says 22 TOPS, while the datasheet of the module inside it says 32.
4. **Lifecycle status is mostly missing.** Only 5 of 20 products state it, and 3 of those 5 are end of life.
5. **One module datasheet is missing.** The Aetina system is built on a Jetson Orin NX 8GB, and the set has no datasheet for that module.

## 4. Questions for you

**About the call**
1. What does the Director want most: fewer repeat questions for the team, faster replies to distributors, or more sales from the website? Do we have any numbers to use, such as emails a week or hours spent?
2. What do the two Sales people need: answers during customer calls, or something to give distributors?
3. Which generic chatbot vendor are they looking at, and what has it shown them?
4. What would a successful pilot look like to them?

**About their products and data**

5. Are these 20 datasheets the whole catalog or a sample? How many are there, and how often do they change?
6. Could they share 20–30 real customer or distributor emails? Testing on their real questions would make a pilot convincing.
7. Do they have other documents, such as app notes, design guides, end-of-life notices or price lists? Common questions about price, certification and availability can't be answered from the datasheets.
8. Can they fill the gaps in section 3?
   - How the TOPS figures were measured.
   - What the IGX Orin 700 and Neousys figures include.
   - The lifecycle status of every product.
   - The Orin NX 8GB datasheet.

**About how they'd use it**

9. When the assistant can't answer, where should the question go: an email to applications engineering, a form, or their CRM? Who replies?
10. Should it answer about end-of-life products and suggest replacements? Today it answers about them but never recommends them for new designs.
11. Should it show prices or link to where to buy? Do they sell the partner systems themselves, or send customers to the partner?
12. On the website, should it collect the customer's contact details? Does it need languages other than English?

## 5. Assumptions

Where I didn't know, I assumed:
1. The 20 datasheets are a sample. The full catalog is larger, and the same program extends to it, as the README describes in [Taking this to a full customer catalog](https://github.com/AMISH2305/AI_Agent#taking-this-to-a-full-customer-catalog).
2. The datasheets are the only source of truth. For anything they don't state, such as price, stock or certifications not listed, the assistant says "not stated" and offers to pass the question on.
3. Website customers are engineers who know terms like TOPS, PoE and GMSL, so the assistant explains caveats but not basics.
4. "Systems" means the 5 partner systems. Modules and kits are reported separately.
5. Customers can ask about end-of-life products, but the assistant never recommends them for new designs.
6. Questions are passed to "the NVIDIA Marketplace applications engineering team, who will reply by email", until they tell us their real process.
7. "Page" means the page number shown in a PDF viewer.
8. Some partner systems' datasheets name the exact module inside. There, chip details missing from the system's datasheet are taken from the module's datasheet, which is cited. AI speed and power are never copied this way, because they depend on how the system is built.
9. English only.
10. For the demo, the assistant runs on the FDE's laptop using Google's Gemini model through the Antigravity CLI. It stands in for Rapidflare's platform, which would host it for real.

## 6. Running the demo

- **Setup:** the FDE runs the assistant from their laptop. `python -m agent` opens a chat page, and nothing is installed on NVIDIA Marketplace's side.
- **Speed:** answers take about 5 to 20 seconds, and longer if Google's service is slow. Start the chat page a minute early: it opens its connection to the model once, and every answer after that is quicker.
- **Backup:** the assistant's full answers in this pack were recorded on 26 December 2026. Use them if the live demo is slow or down. The times shown with them are from before the assistant kept one connection open, which is why they read 23 to 36 seconds.
- **Wording:** it changes a little from run to run. The facts and pages always come from the catalog.
- **Limits:** it's a demo. It isn't connected to their website, and it knows only these 20 datasheets.

## Terms used

- **TOPS:** a measure of AI speed, in trillions of operations per second. **TFLOPS** is a similar measure for a different kind of maths.
- **INT8, FP4:** two different number formats an AI speed figure can be measured in. Figures in different formats can't be compared directly.
- **Sparse or dense:** two ways of measuring the same chip. A sparse figure can be about twice the dense one.
- **Super mode:** a higher-power setting on some newer Jetson modules. It gives more AI speed but needs more power.
- **PoE:** Power over Ethernet, so a camera gets power and data from one cable.
- **GMSL:** a type of camera connection used in vehicles.
- **End of life (EOL):** no longer made, so not for new designs.

---

Prepared for the Rapidflare Forward Deployed Engineer take-home. NVIDIA Marketplace is the brief's fictional prospect; this pack is not made by or affiliated with NVIDIA. The code, the catalog and the README are at [github.com/AMISH2305/AI_Agent](https://github.com/AMISH2305/AI_Agent).
