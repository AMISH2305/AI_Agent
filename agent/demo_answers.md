# Demo answers

Recorded 2026-12-26 with Gemini Helium (Medium) through the Antigravity CLI. Each answer is the agent's own text, unedited. What a correct answer contains is in demo_queries.md.

## 1. Look up a spec (and where it is in the datasheet)

> How much power does the Jetson Orin NX 16GB need to reach its 157 TOPS, and where is that in the datasheet?

To reach 157 TOPS, the NVIDIA Jetson Orin NX 16GB needs **Super mode**, which has a power envelope of **10–40 W** (40 W max) [NVIDIA_Jetson_Orin_NX_16GB_datasheet.pdf p.1]. That appears on **page 1** of `NVIDIA_Jetson_Orin_NX_16GB_datasheet.pdf`, including in the summary line: "up to 157 INT8 TOPS (Super mode), ... 10–40W" [NVIDIA_Jetson_Orin_NX_16GB_datasheet.pdf p.1, summary line].

- **Super mode:** 157 TOPS with a 10–40 W power envelope [NVIDIA_Jetson_Orin_NX_16GB_datasheet.pdf p.1].
- **Base mode:** 100 TOPS with a 10–25 W power envelope [NVIDIA_Jetson_Orin_NX_16GB_datasheet.pdf p.1].
- **Caveat:** The AI performance basis is INT8 TOPS, but the datasheet does not state whether it is sparse or dense [NVIDIA_Jetson_Orin_NX_16GB_datasheet.pdf p.1, summary line], so these figures may not be directly comparable with products whose sparsity is stated.

*Lookups: get_product(name='Jetson Orin NX 16GB'). Time: 23.6 s.*

## 2. Compare products

> Compare the Jetson AGX Thor T5000 and the Jetson T4000. Is the T4000 really "over 4x" an AGX Orin?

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

### Is the T4000 really "over 4x" an AGX Orin?

The T4000 summary states: "over 4x AGX Orin AI compute with high energy efficiency" [NVIDIA_Jetson_T4000_datasheet.pdf p.1]. That claim mixes incompatible metrics:

- **FP4 TFLOPS vs. INT8 TOPS (not comparable):** Dividing the T4000's 1200 FP4 TFLOPS [NVIDIA_Jetson_T4000_datasheet.pdf p.1] by the AGX Orin 64GB's 275 INT8 TOPS (sparse) [NVIDIA_Jetson_AGX_Orin_64GB_datasheet.pdf p.1] gives ~4.36× (or more against the 32GB and Industrial models), but FP4 TFLOPS are not comparable with INT8 TOPS.
- **TOPS vs. TOPS (basis may still differ):** The T4000's 600 TOPS [NVIDIA_Jetson_T4000_datasheet.pdf p.1] has no stated precision or sparsity, so it may not be directly comparable either. As raw numbers, 600 TOPS is ~2.2× the AGX Orin 64GB's 275 INT8 TOPS (sparse) [NVIDIA_Jetson_AGX_Orin_64GB_datasheet.pdf p.1], ~2.4× the AGX Orin Industrial's 248 INT8 TOPS (sparsity not stated) [NVIDIA_Jetson_AGX_Orin_Industrial_datasheet.pdf p.1], and 3.0× the AGX Orin 32GB's 200 INT8 TOPS (sparse) in base mode (or ~2.5× its 241 INT8 TOPS Super mode) [NVIDIA_Jetson_AGX_Orin_32GB_datasheet.pdf p.1].
- **FP32, base (same basis):** The T4000 is rated at 4.7 TFLOPS [NVIDIA_Jetson_T4000_datasheet.pdf p.1], which is lower than the AGX Orin 64GB (5.3 TFLOPS) [NVIDIA_Jetson_AGX_Orin_64GB_datasheet.pdf p.1] and AGX Orin Industrial (4.8 TFLOPS) [NVIDIA_Jetson_AGX_Orin_Industrial_datasheet.pdf p.1], and ~1.24× the AGX Orin 32GB (3.8 TFLOPS) [NVIDIA_Jetson_AGX_Orin_32GB_datasheet.pdf p.1].

Because the T4000 and AGX Thor T5000 datasheets do not state the precision or sparsity of their TOPS figures, I cannot confirm an exact apples-to-apples AI speedup over AGX Orin. I can pass this to the NVIDIA Marketplace applications engineering team, who will reply by email. Would you like me to do that?

*Lookups: get_product(name='NVIDIA Jetson AGX Thor T5000'); get_product(name='NVIDIA Jetson T4000'); get_product(name='NVIDIA Jetson AGX Orin 64GB'); get_product(name='NVIDIA Jetson AGX Orin 32GB'); get_product(name='NVIDIA Jetson AGX Orin Industrial'). Time: 36.4 s.*

## 3. Filter by requirements

> Which systems can run fanless at −20 °C on a 24 V supply and power at least 2 PoE cameras?

One partner system in the catalog meets every requirement: the **Vecow EAC-2100**. Two others cannot be confirmed because a required spec is not stated in their datasheets, and two do not meet the requirements.

### Meets every requirement
- **Vecow EAC-2100**: Fanless [Vecow_EAC_2100_datasheet.pdf p.1], -20 to 65 °C (depends on power mode) [Vecow_EAC_2100_datasheet.pdf p.1], 9–50 V input [Vecow_EAC_2100_datasheet.pdf p.1], 2 PoE ports [Vecow_EAC_2100_datasheet.pdf p.1], Active [Vecow_EAC_2100_datasheet.pdf p.1].

### Cannot be confirmed
- **AI Blox Blox - MX1010-1**: PoE is listed as Yes, but the datasheet does not state the number of PoE ports or lifecycle status [AI_Blox_Blox_MX1010_1_datasheet.pdf p.1]. Meets fanless, -25 to 60 °C, and 12–24 V [AI_Blox_Blox_MX1010_1_datasheet.pdf p.1].
- **Aetina AIB-MN33-S1**: The datasheet does not state the cooling method (fanless or not). Meets 2 PoE ports, -25 to 80 °C (depends on power mode), 12–24 V, and Active status [Aetina_AIB_MN33_S1_datasheet.pdf p.1].

### Does not meet
- **Neousys NRU-120S**: End of life (EOL) [Neousys_NRU_120S_datasheet.pdf p.2] — not for new designs.
- **Seeed Studio reComputer Industrial J2012**: Only 1 PoE port [Seeed_Studio_reComputer_Industrial_J2012_datasheet.pdf p.1] and end of life (EOL) [Seeed_Studio_reComputer_Industrial_J2012_datasheet.pdf p.2] (note: listed as fanless, its -20 to 60 °C rating requires airflow [Seeed_Studio_reComputer_Industrial_J2012_datasheet.pdf p.1]).

If you want to confirm the PoE port count for the AI Blox Blox - MX1010-1 or the cooling method for the Aetina AIB-MN33-S1, I can pass this to the NVIDIA Marketplace applications engineering team, who will reply by email. Would you like me to do that?

*Lookups: find_products(coldest_temp_c=-20, fanless=True, kind='system', min_poe_ports=2, supply_voltage_v=24). Time: 33.4 s.*

## 4. Recommend for a use case

> We're adding AI video analytics to trains: 4 cameras, powered from the train's 24 V supply, and no fans. What do you recommend?

I recommend the **Vecow EAC-2100**. It is the only active system in the catalog that meets all of your requirements (4 camera inputs, 24 V supply, fanless) and is built and certified for railway use.

### Why it fits
- **4 cameras:** 4 GMSL camera inputs [Vecow_EAC_2100_datasheet.pdf p.1].
- **24 V supply:** 9–50 V power input [Vecow_EAC_2100_datasheet.pdf p.1].
- **No fans:** Fanless cooling [Vecow_EAC_2100_datasheet.pdf p.1].
- **Train / railway suitability:** Lists `railway` under application domains [Vecow_EAC_2100_datasheet.pdf p.2] and carries EN50155 and EN50121-3-2 certifications (along with CE and FCC) [Vecow_EAC_2100_datasheet.pdf p.1]. Shock rating is MIL-STD-810G, Method 516.7, Procedure I, and vibration rating is MIL-STD-810G, Method 514.7, Procedure I, Category 4 [Vecow_EAC_2100_datasheet.pdf p.2].
- **Operating temperature:** -20 to 65 °C, depending on power mode [Vecow_EAC_2100_datasheet.pdf p.1].
- **Status:** Active [Vecow_EAC_2100_datasheet.pdf p.1]. (Note: the Neousys NRU-120S also covers 24 V via 8–35 V input, offers Fan/Fanless cooling, and has 4 PoE ports [Neousys_NRU_120S_datasheet.pdf p.1], but it is EOL and not for new designs [Neousys_NRU_120S_datasheet.pdf p.2].)

### Caveats before ordering
- **Camera interface:** The 4 camera inputs are GMSL [Vecow_EAC_2100_datasheet.pdf p.1]. The system has 4 Ethernet ports (up to 1 Gb/s), but only 2 support PoE (802.3at) [Vecow_EAC_2100_datasheet.pdf p.1], so it will not directly power 4 PoE cameras without an external switch or injectors.
- **Not stated in the datasheet:** IP rating (important for vehicle/dusty/wet installations), maximum power consumption (W), PoE power budget (W), and how long the product will be available are not stated. If you need those values confirmed, I can pass this to the NVIDIA Marketplace applications engineering team, who will reply by email.
- **AI performance:** Rated at 21 TOPS (base) [Vecow_EAC_2100_datasheet.pdf p.2], with no precision or sparsity stated—so it may not be directly comparable with other TOPS figures. Whether 21 TOPS is enough depends on your AI model and the 4 camera streams, which the datasheet cannot tell you.
- **Module note:** It is built on `Jetson Xavier NX` [Vecow_EAC_2100_datasheet.pdf p.1], which does not have a separate datasheet in this catalog.

Are your 4 cameras GMSL, or are they PoE/Ethernet cameras?

*Lookups: find_products(fanless=True, keyword='railway, rail, train', min_camera_inputs=4, supply_voltage_v=24); find_products(fanless=True, min_camera_inputs=4, supply_voltage_v=24); find_products(fanless=True, min_poe_ports=4, supply_voltage_v=24); get_product(name='Vecow EAC-2100'); get_product(name='Neousys NRU-120S'). Time: 33.4 s.*

## 5. A question the catalog cannot answer

> Is the IGX Orin 700 certified to IEC 60601 for medical equipment, and what does it cost?

The datasheet for the NVIDIA IGX Orin 700 does not state any certifications (including IEC 60601 for medical equipment) or a list price.

What the datasheet does state that comes closest:
- **Functional safety:** Yes [NVIDIA_IGX_Orin_700_datasheet.pdf p.1, summary line]
- **Lifecycle / availability:** 10-year lifecycle, available until 2033 [NVIDIA_IGX_Orin_700_datasheet.pdf p.1, summary line]

I can pass this to the NVIDIA Marketplace applications engineering team, who will reply by email. Would you like me to do that?

*Lookups: get_product(name='NVIDIA IGX Orin 700'). Time: 22.6 s.*
