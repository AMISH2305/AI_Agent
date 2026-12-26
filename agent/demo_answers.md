# Demo answers

Recorded 2026-12-26 with Gemini Helium (Medium) through the Antigravity CLI. Each answer is the agent's own text, unedited. What a correct answer contains is in demo_queries.md.

## 1. Look up a spec (and where it is in the datasheet)

> How much power does the Jetson Orin NX 16GB need to reach its 157 TOPS, and where is that in the datasheet?

To reach **157 TOPS** [NVIDIA_Jetson_Orin_NX_16GB_datasheet.pdf p.1], the Jetson Orin NX 16GB must run in **Super mode**, which has a power envelope of **10–40 W** (min 10 W, max 40 W) [NVIDIA_Jetson_Orin_NX_16GB_datasheet.pdf p.1].

- **Where in the datasheet:** Page 1 of `NVIDIA_Jetson_Orin_NX_16GB_datasheet.pdf` lists both the Super mode AI performance and the 10–40 W Super mode power envelope [NVIDIA_Jetson_Orin_NX_16GB_datasheet.pdf p.1]. It also appears in the summary line on page 1: *"Compact Ampere SoM; up to 157 INT8 TOPS (Super mode), 1024 CUDA + 32 Tensor cores, 8-core Cortex-A78AE, 16GB LPDDR5, 10–40W."* [NVIDIA_Jetson_Orin_NX_16GB_datasheet.pdf p.1, summary line].
- **Base mode for comparison:** Base mode is rated at **100 TOPS** [NVIDIA_Jetson_Orin_NX_16GB_datasheet.pdf p.1] within a **10–25 W** power envelope [NVIDIA_Jetson_Orin_NX_16GB_datasheet.pdf p.1]. Base and Super mode are separate ratings; Super mode requires the higher 10–40 W power envelope.
- **Caveat:** The datasheet lists the AI performance basis as **INT8 TOPS, sparsity not stated** [NVIDIA_Jetson_Orin_NX_16GB_datasheet.pdf p.1, summary line]. Because it does not say whether the figure is sparse or dense, it may not be directly comparable with other products.

*Lookups: get_product(name='Jetson Orin NX 16GB'). Time: 26.1 s.*

## 2. Compare products

> Compare the Jetson AGX Thor T5000 and the Jetson T4000. Is the T4000 really "over 4x" an AGX Orin?

The **Jetson AGX Thor T5000** is the higher-end Blackwell-generation Jetson Thor module with higher compute, double the memory, and a higher 40–130 W power envelope than the **Jetson T4000** (40–70 W). On the "over 4x" claim: the T4000 datasheet summary states "over 4x AGX Orin AI compute" [NVIDIA_Jetson_T4000_datasheet.pdf p.1, summary line], but against the flagship AGX Orin 64GB (275 INT8 TOPS, sparse), that ratio only holds if you divide 1200 FP4 TFLOPS by 275 INT8 TOPS (~4.36×)—which compares different precisions and units and is not like-for-like.

| Spec | Jetson AGX Thor T5000 | Jetson T4000 |
|---|---|---|
| Module family | Jetson Thor [NVIDIA_Jetson_AGX_Thor_T5000_datasheet.pdf p.1] | Jetson Thor [NVIDIA_Jetson_T4000_datasheet.pdf p.1] |
| GPU architecture | Blackwell [NVIDIA_Jetson_AGX_Thor_T5000_datasheet.pdf p.1] | Blackwell [NVIDIA_Jetson_T4000_datasheet.pdf p.1] |
| AI performance, base (TOPS) | 1035 (basis not stated) [NVIDIA_Jetson_AGX_Thor_T5000_datasheet.pdf p.1] | 600 (basis not stated) [NVIDIA_Jetson_T4000_datasheet.pdf p.1] |
| FP4 AI performance (TFLOPS) | 2070 [NVIDIA_Jetson_AGX_Thor_T5000_datasheet.pdf p.1] | 1200 [NVIDIA_Jetson_T4000_datasheet.pdf p.1] |
| FP32 performance, base (TFLOPS) | 8.064 [NVIDIA_Jetson_AGX_Thor_T5000_datasheet.pdf p.1] | 4.7 [NVIDIA_Jetson_T4000_datasheet.pdf p.1] |
| GPU CUDA cores | 2560 [NVIDIA_Jetson_AGX_Thor_T5000_datasheet.pdf p.1] | 1536 [NVIDIA_Jetson_T4000_datasheet.pdf p.1] |
| CPU cores | 14 [NVIDIA_Jetson_AGX_Thor_T5000_datasheet.pdf p.1] | 12 [NVIDIA_Jetson_T4000_datasheet.pdf p.1] |
| Memory | 128 GB LPDDR5X [NVIDIA_Jetson_AGX_Thor_T5000_datasheet.pdf p.1] | 64 GB LPDDR5X [NVIDIA_Jetson_T4000_datasheet.pdf p.1] |
| Memory bandwidth, base | 273 GB/s [NVIDIA_Jetson_AGX_Thor_T5000_datasheet.pdf p.1] | 273 GB/s [NVIDIA_Jetson_T4000_datasheet.pdf p.1] |
| Power envelope, base | 40–130 W [NVIDIA_Jetson_AGX_Thor_T5000_datasheet.pdf p.1] | 40–70 W [NVIDIA_Jetson_T4000_datasheet.pdf p.1] |
| Max TTP / junction temp | 80 °C / 115 °C [NVIDIA_Jetson_AGX_Thor_T5000_datasheet.pdf p.1] | 75 °C / 115 °C [NVIDIA_Jetson_T4000_datasheet.pdf p.1] |
| Max Ethernet speed | 25 Gb/s [NVIDIA_Jetson_AGX_Thor_T5000_datasheet.pdf p.1, summary line] | Not stated |
| PCIe generation (max) | 5 [NVIDIA_Jetson_AGX_Thor_T5000_datasheet.pdf p.1, summary line] | Not stated |
| Module connector / size | 699-pin B2B, 100 × 87 mm [NVIDIA_IGX_T5000_datasheet.pdf p.1; matched by pin-compatibility note] | Not stated |

**About the "over 4x" AGX Orin claim:**
Neither the AGX Thor T5000 nor the T4000 datasheet states precision or sparsity for its TOPS figure, so those figures may not be directly comparable with AGX Orin's INT8 TOPS ratings. Comparing T4000's 600 TOPS [NVIDIA_Jetson_T4000_datasheet.pdf p.1] against AGX Orin modules gives ~2.18× vs. AGX Orin 64GB at 275 INT8 TOPS, sparse [NVIDIA_Jetson_AGX_Orin_64GB_datasheet.pdf p.1, summary line], ~2.42× vs. AGX Orin Industrial at 248 INT8 TOPS, sparsity not stated [NVIDIA_Jetson_AGX_Orin_Industrial_datasheet.pdf p.1, summary line], and 3.0× vs. AGX Orin 32GB base at 200 INT8 TOPS, sparse (~2.49× vs. its Super mode at 241 INT8 TOPS, sparse, which uses the higher 15–60 W power envelope) [NVIDIA_Jetson_AGX_Orin_32GB_datasheet.pdf p.1]. On FP32 base performance, the T4000 (4.7 TFLOPS) [NVIDIA_Jetson_T4000_datasheet.pdf p.1] is below AGX Orin 64GB (5.3 TFLOPS) [NVIDIA_Jetson_AGX_Orin_64GB_datasheet.pdf p.1] and AGX Orin Industrial (4.8 TFLOPS) [NVIDIA_Jetson_AGX_Orin_Industrial_datasheet.pdf p.1], and above AGX Orin 32GB (3.8 TFLOPS) [NVIDIA_Jetson_AGX_Orin_32GB_datasheet.pdf p.1].

*Lookups: get_product(name='NVIDIA Jetson AGX Thor T5000'); get_product(name='NVIDIA Jetson T4000'); get_product(name='NVIDIA Jetson AGX Orin 64GB'); get_product(name='NVIDIA Jetson AGX Orin 32GB'); get_product(name='NVIDIA Jetson AGX Orin Industrial'). Time: 37.0 s.*

## 3. Filter by requirements

> Which systems can run fanless at −20 °C on a 24 V supply and power at least 2 PoE cameras?

Only **1** partner system meets every requirement: **Vecow EAC-2100**. Two others cannot be confirmed because a required spec is not stated, and two do not meet the requirements (both are end of life).

**Meets every requirement (1)**
- **Vecow EAC-2100** (Active [Vecow_EAC_2100_datasheet.pdf p.1]): power input 9–50 V [Vecow_EAC_2100_datasheet.pdf p.1], operating temperature −20 to 65 °C (depends on power mode) [Vecow_EAC_2100_datasheet.pdf p.1], Fanless [Vecow_EAC_2100_datasheet.pdf p.1], 2 PoE ports [Vecow_EAC_2100_datasheet.pdf p.1].

**Cannot be confirmed (2)**
- **AI Blox Blox - MX1010-1** (lifecycle status not stated): power input 12–24 V [AI_Blox_Blox_MX1010_1_datasheet.pdf p.1], operating temperature −25 to 60 °C [AI_Blox_Blox_MX1010_1_datasheet.pdf p.1], Fanless [AI_Blox_Blox_MX1010_1_datasheet.pdf p.1]; PoE is Yes [AI_Blox_Blox_MX1010_1_datasheet.pdf p.1], but the datasheet does not state the number of PoE ports.
- **Aetina AIB-MN33-S1** (Active [Aetina_AIB_MN33_S1_datasheet.pdf p.1]): power input 12–24 V [Aetina_AIB_MN33_S1_datasheet.pdf p.1], operating temperature −25 to 80 °C (depends on power mode) [Aetina_AIB_MN33_S1_datasheet.pdf p.1], 2 PoE ports [Aetina_AIB_MN33_S1_datasheet.pdf p.1]; the datasheet does not state whether cooling is fanless.

**Does not meet (2)**
- **Neousys NRU-120S**: End of life (EOL) [Neousys_NRU_120S_datasheet.pdf p.2] — not for new designs. (It meets the electrical, temperature, cooling, and PoE requirements, though its −25 to 70 °C rating depends on power mode and installed peripherals [Neousys_NRU_120S_datasheet.pdf p.1].)
- **Seeed Studio reComputer Industrial J2012**: Only 1 PoE port [Seeed_Studio_reComputer_Industrial_J2012_datasheet.pdf p.1] and end of life (EOL) [Seeed_Studio_reComputer_Industrial_J2012_datasheet.pdf p.2]. (Caveat: listed as Fanless [Seeed_Studio_reComputer_Industrial_J2012_datasheet.pdf p.1], but its −20 to 60 °C temperature rating requires airflow [Seeed_Studio_reComputer_Industrial_J2012_datasheet.pdf p.1].)

To confirm the PoE port count for the AI Blox Blox - MX1010-1 or the cooling method for the Aetina AIB-MN33-S1: I can pass this to the NVIDIA Marketplace applications engineering team, who will reply by email. Would you like me to do that?

*Lookups: find_products(coldest_temp_c=-20, fanless=True, kind='system', min_poe_ports=2, supply_voltage_v=24). Time: 29.5 s.*

## 4. Recommend for a use case

> We're adding AI video analytics to trains: 4 cameras, powered from the train's 24 V supply, and no fans. What do you recommend?

**Recommended pick:** **Vecow EAC-2100** (Active [Vecow_EAC_2100_datasheet.pdf p.1]). It is the only active product in the catalog that meets all four requirements for 4 GMSL cameras, 24 V power, fanless cooling, and railway use.

### Why it fits
- **4 cameras:** 4 GMSL camera inputs [Vecow_EAC_2100_datasheet.pdf p.1].
- **24 V power:** power input is 9–50 V [Vecow_EAC_2100_datasheet.pdf p.1].
- **No fans:** cooling is Fanless [Vecow_EAC_2100_datasheet.pdf p.1].
- **Trains / railway:** lists `railway` under application domains [Vecow_EAC_2100_datasheet.pdf p.2] and carries EN50155 and EN50121-3-2 certifications [Vecow_EAC_2100_datasheet.pdf p.1], plus MIL-STD-810G shock and vibration ratings [Vecow_EAC_2100_datasheet.pdf p.2].
- **Other relevant specs:** 21 TOPS base AI performance [Vecow_EAC_2100_datasheet.pdf p.2], 8 GB memory [Vecow_EAC_2100_datasheet.pdf p.1], 4 Ethernet ports (2 with PoE+) [Vecow_EAC_2100_datasheet.pdf p.1], and -20 to 65 °C operating temperature [Vecow_EAC_2100_datasheet.pdf p.1].

### Caveats
- **PoE cameras:** If your 4 cameras are PoE instead of GMSL, **no active product in the catalog meets every requirement.** The Vecow EAC-2100 only has 2 PoE ports [Vecow_EAC_2100_datasheet.pdf p.1]. The Neousys NRU-120S has 4 PoE ports [Neousys_NRU_120S_datasheet.pdf p.1], 8–35 V power input [Neousys_NRU_120S_datasheet.pdf p.1], and Fan/Fanless cooling [Neousys_NRU_120S_datasheet.pdf p.1], but it is **EOL** [Neousys_NRU_120S_datasheet.pdf p.2] and not for new designs (and its datasheet does not mention railway or EN50155).
- **AI performance basis not stated:** The Vecow EAC-2100 datasheet does not state precision or sparsity for its 21 TOPS rating, so that figure may not be comparable with products that specify a basis.
- **Thermal condition:** Its -20 to 65 °C operating temperature range depends on power mode [Vecow_EAC_2100_datasheet.pdf p.1].
- **Unstated specs:** Max power consumption (W) and PoE power budget (W) are not stated in the datasheet.
- **Module datasheet not in catalog:** It is built on `Jetson Xavier NX`, which has no datasheet in this catalog (only `Jetson Xavier NX 16GB` is included), so module-level specs are not copied [Vecow_EAC_2100_datasheet.pdf p.1].

Will your 4 cameras connect over GMSL or PoE?

*Lookups: find_products(fanless=True, keyword='railway, rail, train', min_camera_inputs=4, supply_voltage_v=24); find_products(fanless=True, keyword='railway, rail, train', min_poe_ports=4, supply_voltage_v=24); get_product(name='Vecow EAC-2100'); get_product(name='Neousys NRU-120S'). Time: 30.7 s.*

## 5. A question the catalog cannot answer

> Is the IGX Orin 700 certified to IEC 60601 for medical equipment, and what does it cost?

The NVIDIA IGX Orin 700 datasheet does not state whether it is certified to IEC 60601 (or any other certification), and it does not list a price.

The closest related details the datasheet does state are:
- **Functional safety:** Yes [NVIDIA_IGX_Orin_700_datasheet.pdf p.1, summary line]
- **ECC memory:** Yes [NVIDIA_IGX_Orin_700_datasheet.pdf p.1, summary line]
- **Available until:** 2033 (10-year lifecycle) [NVIDIA_IGX_Orin_700_datasheet.pdf p.1, summary line]

Certifications, application domains, and list price (USD) are not stated in the datasheet. I can pass this to the NVIDIA Marketplace applications engineering team, who will reply by email. Would you like me to do that?

*Lookups: get_product(name='NVIDIA IGX Orin 700'). Time: 22.2 s.*
