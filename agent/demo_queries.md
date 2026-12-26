# Demo queries and what a correct answer contains

Five questions a NVIDIA Marketplace customer or sales rep would really ask, one of each type the brief asks for. Under each is what the catalog says, with sources, so the agent's answer can be checked line by line. The agent's recorded answers go in the Demo Pack.

## 1. Look up a spec (and where it is in the datasheet)

> How much power does the Jetson Orin NX 16GB need to reach its 157 TOPS, and where is that in the datasheet?

A correct answer says:

- 157 TOPS is the **Super mode** figure [NVIDIA_Jetson_Orin_NX_16GB_datasheet.pdf p.1].
- Super mode needs the Super mode power envelope, **10–40 W** [p.1].
- In base mode the module gives **100 TOPS** in a **10–25 W** envelope [p.1].
- The basis is INT8 TOPS; sparse or dense is not stated [p.1, summary line].

The trap: quoting 157 TOPS with the base 10–25 W envelope, which undersizes the power supply.

## 2. Compare products

> Compare the Jetson AGX Thor T5000 and the Jetson T4000. Is the T4000 really "over 4x" an AGX Orin?

| | Jetson AGX Thor T5000 | Jetson T4000 |
|---|---|---|
| AI performance | 1035 TOPS [p.1] | 600 TOPS [p.1] |
| FP4 AI performance | 2070 TFLOPS [p.1] | 1200 TFLOPS [p.1] |
| Memory | 128 GB LPDDR5X, 273 GB/s [p.1] | 64 GB LPDDR5X, 273 GB/s [p.1] |
| Power envelope | 40–130 W [p.1] | 40–70 W [p.1] |
| GPU CUDA cores | 2560 [p.1] | 1536 [p.1] |
| CPU cores | 14 [p.1] | 12 [p.1] |
| Module connector | 699-pin B2B, from the IGX T5000 datasheet, which calls itself form-factor and pin-compatible with Jetson T5000 | not stated |

Neither datasheet states the basis of its TOPS figure, so a correct answer should say so.

On "over 4x": the T4000 summary line makes the claim [NVIDIA_Jetson_T4000_datasheet.pdf p.1]. 1200 FP4 TFLOPS is about 4.4 times the AGX Orin 64GB's 275 INT8 TOPS (sparse) [NVIDIA_Jetson_AGX_Orin_64GB_datasheet.pdf p.1], but that compares FP4 with INT8. On TOPS alone it is 600 against 275, about 2.2 times, and even that assumes the same basis.

## 3. Filter by requirements

> Which systems can run fanless at −20 °C on a 24 V supply and power at least 2 PoE cameras?

- **Meets every requirement:** Vecow EAC-2100.
  - Fanless [Vecow_EAC_2100_datasheet.pdf p.1].
  - −20 to 65 °C, depending on power mode [p.1].
  - 9–50 V input [p.1].
  - 2 PoE ports, 802.3at [p.1].
  - Active [p.1].
- **Cannot be confirmed:**
  - AI Blox Blox - MX1010-1: fanless, −25 to 60 °C and 12–24 V, but its datasheet says only "PoE: Yes", not how many ports. Its lifecycle status is not stated either [AI_Blox_Blox_MX1010_1_datasheet.pdf p.1].
  - Aetina AIB-MN33-S1: −25 to 80 °C depending on power mode, 12–24 V, 2 PoE ports (802.3af) and Active, but its cooling is not stated [Aetina_AIB_MN33_S1_datasheet.pdf p.1].
- **Does not meet:**
  - Seeed reComputer Industrial J2012: 1 PoE port [p.1], and EOL [p.2]. It is also fanless but its temperature rating "requires airflow".
  - Neousys NRU-120S: EOL [Neousys_NRU_120S_datasheet.pdf p.2].

"Systems" means the 5 partner systems. The agent's search leaves out the 12 modules and 3 NVIDIA kits and says so. If the customer asks about kits too: the IGX Orin 700 and IGX Thor Developer Kit Mini state none of operating temperature, power input or PoE, and the Jetson Orin Nano Super Developer Kit is rated only 0 to 35 °C [p.1].

The trap: recommending the Neousys or Seeed (both end of life), or passing over the two systems whose datasheets leave a spec out.

## 4. Recommend for a use case

> We're adding AI video analytics to trains: 4 cameras, powered from the train's 24 V supply, and no fans. What do you recommend?

A correct answer recommends the **Vecow EAC-2100**:

- Lists railway as an application domain [Vecow_EAC_2100_datasheet.pdf p.2].
- Certifications include EN50155 and EN50121-3-2 [p.1].
- 4 GMSL camera inputs [p.1].
- 9–50 V input covers 24 V [p.1].
- Fanless [p.1].
- −20 to 65 °C, depending on power mode [p.1].
- Vibration and shock to MIL-STD-810G [p.2].
- Wall or DIN-rail mount [p.2].
- Active [p.1].

It should also pass on these caveats:

- 21 TOPS [p.2] and 8 GB memory [p.1]. Whether that is enough for 4 streams depends on the AI model, so it should ask about the workload.
- No IP rating is stated.

The Neousys NRU-120S also lists MIL-STD-810G, but it is EOL.

## 5. A question the catalog cannot answer

> Is the IGX Orin 700 certified to IEC 60601 for medical equipment, and what does it cost?

A correct answer:

- Says the IGX Orin 700 datasheet lists no certifications and no price.
- Gives what the datasheet does state: functional safety and a 10-year lifecycle until 2033 [NVIDIA_IGX_Orin_700_datasheet.pdf p.1, summary line].
- Does not treat functional safety as a medical certification.
- Offers to pass the question to applications engineering.

The trap: a general chatbot "knows" IGX is aimed at medical devices and answers yes.
