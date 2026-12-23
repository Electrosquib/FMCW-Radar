# STM32G474CB peripheral / pin reference — FMCW Radar

Derived (read-only) from `Hardware/FMCW Radar.kicad_sch` by exporting its netlist with
`kicad-cli sch export netlist` on 2026-12-21. Nothing in `Hardware/` was modified.
MCU is **U16 = STM32G474CBT6**, LQFP48. Clock source: **Y1 = 8 MHz crystal** on PF0/PF1 (HSE).

## 1. MCU pin map (only connected pins)

| Pin | Port  | Net          | Function / peripheral                               | Mode / AF | Notes |
|----:|-------|--------------|-----------------------------------------------------|-----------|-------|
| 1   | VBAT  | +3V3         | Backup supply                                       | power     | |
| 2   | PC13  | /VBUS_SENSE  | USB VBUS present detect (GPIO input)                | input     | R29 5.1k from USB-C VBUS, R31 8.2k to GND → 0.617×VBUS ≈ 3.1 V @ 5 V |
| 3   | PC14  | —            | unconnected                                         |           | |
| 4   | PC15  | /SD_DET      | microSD card detect (GPIO input)                    | input     | J9 pin 9; no resistor on net → enable internal pull-up |
| 5   | PF0   | —            | HSE crystal OSC_IN                                  | RCC       | Y1 8 MHz, C42/C43 20 pF |
| 6   | PF1   | —            | HSE crystal OSC_OUT                                 | RCC       | |
| 7   | PG10  | /NRST        | Reset                                               | SYS       | R23 10k pull-up, C59 100 nF, J5.10 |
| 8   | PA0   | —            | **ADC1_IN1** (also ADC2_IN1) — baseband `/BB` sense | analog    | /BB → R22 5.1k → PA0, R24 8.2k to GND (×0.616), C37 100 pF → GND |
| 9   | PA1   | /PA_EN       | PA pre-driver enable (U1 EN)                        | GPIO out  | R1 10k pull-down → off by default; high = U1 on |
| 10  | PA2   | /MCU_TX      | **USART2_TX**                                       | AF7       | → J7.7, J10.4 |
| 11  | PA3   | /MCU_RX      | **USART2_RX**                                       | AF7       | → J7.8, J10.3 |
| 12  | PA4   | /DAC1        | **DAC1_OUT1** → VCO tuning path                     | analog    | R2 1k → 3-stage RC (1k/1 nF, C14/C15/C16) → U6A buffer (×1.51) → U5 VT |
| 13  | PA5   | /DAC2        | **DAC1_OUT2** → baseband bias/offset path           | analog    | R8 470 → 3-stage RC (470/1 nF, C17/C18/C19) → U3B summing network (2.5 V ref) |
| 14  | PA6   | /SIO3        | **QUADSPI1_BK1_IO3** → U22 PSRAM                    | AF10      | APS6404L pin 7 (SIO3) |
| 15  | PA7   | /SIO2        | **QUADSPI1_BK1_IO2** → U22                          | AF10      | APS6404L pin 3 (SIO2) |
| 16  | PB0   | /SIO1        | **QUADSPI1_BK1_IO1** → U22                          | AF10      | APS6404L pin 2 (SO/SIO1) |
| 17  | PB1   | /SIO0        | **QUADSPI1_BK1_IO0** → U22                          | AF10      | APS6404L pin 5 (SI/SIO0) |
| 18  | PB2   | —            | unconnected                                         |           | |
| 19  | VSSA  | GND          |                                                     | power     | |
| 20  | VREF+ | +3V3         | Analog reference = 3V3                              | power     | no separate reference |
| 21  | VDDA  | +3V3         |                                                     | power     | |
| 22  | PB10  | /RAM_SCK     | **QUADSPI1_CLK** → U22                              | AF10      | APS6404L pin 6 (SCLK) |
| 23  | VSS   | GND          |                                                     | power     | |
| 24  | VDD   | +3V3         |                                                     | power     | |
| 25  | PB11  | /RAM_CE#     | **QUADSPI1_BK1_NCS** → U22 CE#                      | AF10      | R54 10k pull-up; (alt ADC1_IN14) |
| 26  | PB12  | /SD_CE#      | **SPI2_NSS** (or GPIO CS) → microSD DAT3/CD         | AF5 / out | R52 10k pull-up |
| 27  | PB13  | /SPI2_SCK    | **SPI2_SCK** → microSD CLK                          | AF5       | J9 pin 5 |
| 28  | PB14  | /SPI2_MISO   | **SPI2_MISO** → microSD DAT0                        | AF5       | R56 10k pull-up |
| 29  | PB15  | /SPI2_MOSI   | **SPI2_MOSI** → microSD CMD                         | AF5       | R55 10k pull-up |
| 30  | PA8   | /PREAMP_EN   | RF switch control (U7.6 + U9.6 VCTL)                | GPIO out  | R30 2k series, R32 10k pull-down → off/low by default |
| 31  | PA9   | /PA9         | **USART1_TX** (header)                              | AF7       | → J7.5, J10.6 |
| 32  | PA10  | /PA10        | **USART1_RX** (header)                              | AF7       | → J7.6, J10.5 |
| 33  | PA11  | /PA11        | **USB_DM**                                          | USB FS    | → U13.6 → J4 D− |
| 34  | PA12  | /PA12        | **USB_DP**                                          | USB FS    | → U13.4 → J4 D+ |
| 35  | VSS   | GND          |                                                     | power     | |
| 36  | VDD   | +3V3         |                                                     | power     | |
| 37  | PA13  | /SWDIO       | **SWDIO**                                           | SYS       | → J5.2 |
| 38  | PA14  | /SWCLK       | **SWCLK**                                           | SYS       | → J5.4 |
| 39  | PA15  | /DSA_LE      | DSA latch enable (U2 LE)                            | GPIO out  | ARW621A pin 5; (SPI3_NSS alt not used as NSS) |
| 40  | PB3   | /SPI3_SCK    | **SPI3_SCK** (DSA clock)                            | AF6       | → U2.4 (CLK) |
| 41  | PB4   | —            | unconnected                                         |           | |
| 42  | PB5   | /SPI3_MOSI   | **SPI3_MOSI** (DSA data)                            | AF6       | → U2.3 (DATA) |
| 43  | PB6   | /PB6         | Spare header pin (USART1_TX alt, TIM4_CH1)          | GPIO      | → J7.3, J10.8; UCPD1_CC1 alt |
| 44  | PB7   | /PB7         | Spare header pin (USART1_RX alt, I2C1_SDA alt)      | GPIO      | → J7.4, J10.7 |
| 45  | PB8   | /I2C_SCL     | **I2C1_SCL** → U20 TCA9546A SCL                     | AF4       | R35 4.7k pull-up. **PB8 = BOOT0** — see Notes |
| 46  | PB9   | /I2C_SDA     | **I2C1_SDA** → U20 TCA9546A SDA                     | AF4       | R36 4.7k pull-up |
| 47  | VSS   | GND          |                                                     | power     | |
| 48  | VDD   | +3V3         |                                                     | power     | |

## 2. Buses, devices and addresses

### I2C1 — PB8 SCL / PB9 SDA (AF4, 4.7 kΩ pull-ups R35/R36)

| 7-bit addr | 8-bit W/R | Device | Ref | Notes |
|---|---|---|---|---|
| `0x70` | `0xE0`/`0xE1` | **TCA9546APW** 4-channel I2C switch | U20 | A0/A1/A2 = GND → address 0x70. /RESET pulled to +3V3 via R41 10k → **not** GPIO controlled (always out of reset). Write 1 byte: bits 3..0 = enable CH3..CH0 (0x01 = CH0, 0x02 = CH1, 0x04 = CH2; 0x00 = all off). Upstream SCL/SDA = I2C1. |
| `0x2C` (on CH0) | `0x58`/`0x59` | **CAT5171TBI-50GT3** 50 kΩ, 256-pos digital pot | U11 | Downstream bus `/SCL1` / `/SDA1` (R37/R38 4.7k pull-ups). Controls U3A feedback (baseband gain). AD0 = GND → addr 0x2C (check note). |
| `0x2C` (on CH1) | `0x58`/`0x59` | **CAT5171** 50 kΩ digital pot | U14 | `/SCL2` / `/SDA2` (R39/R40). Controls U4A feedback (baseband gain). |
| `0x2C` (on CH2) | `0x58`/`0x59` | **CAT5171** 50 kΩ digital pot | U15 | `/SCL3` / `/SDA3` (R42/R43). Controls U4B input/feedback network (pot A = `/BB`, W/B → U4.6). |
| — | — | TCA9546A CH3 | — | SC3/SD3 pins 11/12 unconnected |

**CAT5171 programming** (from onsemi datasheet): 7-bit slave address = `010110` + AD0 = **0x2C** (all three have AD0 = GND; each is isolated behind its own mux channel). Write = addr+W, instruction byte `0x00` (bit 6 RS = midscale reset, bit 5 SD = shutdown, rest don't-care), data byte 0–255 (wiper, 0–255). Read = addr+R, 1 byte. Power-up wiper = midscale (`0x80`).

Mux sequence for a pot write: enable that channel on 0x70 (e.g. `0x01` for U11) → write 0x2C on I2C1 → optionally disable mux again.

### SPI2 — PB13 SCK / PB14 MISO / PB15 MOSI (AF5): microSD socket J9 (XKTF-015-N)

| Signal | Pin | MCU | Notes |
|---|---|---|---|
| CS (DAT3/CD) | J9.2 | PB12 (GPIO out, low = selected) | 10k pull-up R52 |
| SCK (CLK) | J9.5 | PB13 (SPI2_SCK) | |
| MISO (DAT0) | J9.7 | PB14 (SPI2_MISO) | 10k pull-up R56 |
| MOSI (CMD) | J9.3 | PB15 (SPI2_MOSI) | 10k pull-up R55 |
| Card detect | J9.9 | PC15 (/SD_DET) | switch to GND; enable MCU pull-up |
| DAT1 | J9.8 | — | 10k pull-up R57, otherwise unconnected |
| DAT2 | J9.1 | — | unconnected |

Only DAT0/CMD/CLK/DAT3 are wired → **SPI mode (1-bit) only**, no 4-bit SDIO. No level shifting (3.3 V card).

### SPI3 — PB3 SCK / PB5 MOSI (AF6): ARW621A digital step attenuator U2

| Signal | MCU | U2 pin | Notes |
|---|---|---|---|
| CLK | PB3 (SPI3_SCK, AF6) | 4 (CLK) | |
| DATA | PB5 (SPI3_MOSI, AF6) | 3 (DATA) | write-only (MISO not connected) |
| LE | PA15 (GPIO out) | 5 (LE) | latch pulse |
| P/S | +3V3 | 13 (P/S) | tied high → **serial** control mode (not parallel) |

ARW621A: 6-bit RF step attenuator, 0.5 dB steps, 0–31.5 dB, 1–6000 MHz, 50 Ω. Serial word is 6 bits (LSB first per the DS snippet), shifted in on DATA/CLK and latched with LE; treat LE polarity/timing as "verify against ARW621A_DS_V1" (schematic only fixes the wiring). RF1 (pin 2) → R5 150 Ω → mixer LO node; RF2 (pin 14) → U7 antenna.

### QUADSPI1 — BK1 (AF10): APS6404L-3SQRx-SN U22 (64 Mbit / 8 MB QSPI PSRAM, 3.3 V)

| Signal | MCU | U22 pin |
|---|---|---|
| CLK | PB10 (QUADSPI1_CLK) | 6 (SCLK) |
| NCS | PB11 (QUADSPI1_BK1_NCS) | 1 (CE#), 10k pull-up R54 |
| IO0 | PB1 (QUADSPI1_BK1_IO0) | 5 (SI/SIO0) |
| IO1 | PB0 (QUADSPI1_BK1_IO1) | 2 (SO/SIO1) |
| IO2 | PA7 (QUADSPI1_BK1_IO2) | 3 (SIO2) |
| IO3 | PA6 (QUADSPI1_BK1_IO3) | 7 (SIO3) |

QUADSPI memory-mapped window is `0x90000000`. Standard 4-byte addressing (8 MB device); single/dual/quad SPI instructions — firmware handles the instruction mode (PSRAM has no memory-mapped mode of its own).

### USART / USB / SWD / HSE (no bus address, for completeness)

| Interface | Pins | Notes |
|---|---|---|
| USART1 | PA9 TX, PA10 RX (AF7) | to headers J7/J10 |
| USART2 | PA2 TX, PA3 RX (AF7) | to headers J7/J10 |
| USB 2.0 FS device | PA11 DM, PA12 DP | J4 USB-C, ESD U13 USBLC6-2SC6, CC1/CC2 5.1 kΩ R25/R28 to GND (sink only) |
| SWD | PA13 SWDIO, PA14 SWCLK | J5 10-pin header (+3V3, NRST) |
| HSE | PF0 OSC_IN, PF1 OSC_OUT | 8 MHz crystal Y1 |

## 3. Control / sense GPIO summary

| GPIO | Dir | Net | Controls | Default state |
|---|---|---|---|---|
| PA1 | out | /PA_EN | U1 BGAP2S20A pre-driver EN (2.3–2.7 GHz, 5 V, ~121 mA on; VEN on ≥ 1.17 V) | low (R1 10k pull-down) |
| PA8 | out | /PREAMP_EN | U7 + U9 FM8625H SPDT RF switches VCTL (0.1–6 GHz, 1.62–3.3 V logic) | low (R32 10k pull-down) |
| PA15 | out | /DSA_LE | U2 ARW621A latch enable | — |
| PB12 | out | /SD_CE# | microSD chip select (active low) | high (R52 10k pull-up) |
| PC13 | in | /VBUS_SENSE | USB VBUS present (0.617×VBUS, ≈3.1 V @ 5 V) | — |
| PC15 | in | /SD_DET | microSD card detect | needs internal pull-up |
| PA0 | analog in | /BB | baseband sample, ADC1_IN1, ×0.616 divider + 100 pF | — |
| PA4 | analog out | /DAC1 | VCO tune (DAC1_OUT1 → RC → U6A → U5 VT) | — |
| PA5 | analog out | /DAC2 | baseband offset/bias (DAC1_OUT2 → RC → U3B network, 2.5 V ref) | — |

## 4. Analog chain (context for the firmware)

- RX path: J2 (RX U.FL) → switches U7/U9 → U10 SKY67183-396LF LNA → U8 PGA-102 gain block → mixer U12 ADE-30+ (LO from VCO U5 via C13/R5, through DSA U2 for level) → IF → U3/U4/U6 GS8626 dual op-amps + U11/U14/U15 CAT5171 digital pots → `/BB` → PA0 (ADC1_IN1).
- VCO U5 YSGM233008 (5 V, VT 0–5 V): tuned from **PA4 / DAC1_OUT1** through 3× RC (1 k / 1 nF) and U6A buffer/amp (gain 1 + R6/R7 = 1 + 5.1k/10k ≈ 1.51).
- **PA5 / DAC1_OUT2** through 3× RC (470 Ω / 1 nF) feeds U3B's inverting summing node (2.5 V reference) — baseband bias/offset trim.
- TX path: U1 BGAP2S20A (5 V, 2.3–2.7 GHz, ~34.8 dB gain) → J1 (TX U.FL); enabled by **PA1**.
- TX/RX switching U7/U9 FM8625H controlled together by **PA8** (`/PREAMP_EN`).

## 5. Connectors

- **J4** USB-C receptacle (USB 2.0 device, CC 5.1 kΩ Rd): VBUS → U13 → R29/R31 → PC13 sense; D+/D− → U13 → PA12/PA11.
- **J5** 10-pin SWD: 1 +3V3, 2 SWDIO, 3 GND, 4 SWCLK, 5 GND, 6 NC (SWO), 7 KEY, 8 NC, 9 GNDDetect, 10 NRST.
- **J7** JST-GH 10-pin: 1–2 VBUS (7–24 V in), 3 PB6, 4 PB7, 5 PA9, 6 PA10, 7 PA2/TX, 8 PA3/RX, 9–10 GND.
- **J10** solder header 10-pin (mirrored order): 1–2 GND, 3 PA3/RX, 4 PA2/TX, 5 PA10, 6 PA9, 7 PB7, 8 PB6, 9–10 VBUS.
- **J9** microSD socket (SPI2, see above).
- **J1** TX U.FL, **J2** RX U.FL, **J3** optional LNA bias trim (R18 0 Ω to U10 VBIAS), **J6** 5 V OUT, **J8** 7–24 V DC IN.

Power tree: VBUS (J8 7–24 V in / J7 / J10) → U19 LM2596-5 → +5V (RF amps U1/U5/U10, DAC/AFE) → U17 AP63200 → +3V3 (MCU, PSRAM, mux, switches) → U18 AP2112K-2.5 → +2V5 (op-amp reference). USB VBUS (J4) is separate from the board `VBUS` rail.

## 6. Notes / things to check before writing drivers

- **PB8 is BOOT0** and is pulled up to +3V3 through the I2C1 SCL pull-up R35 (4.7 k). At reset that means BOOT0 = 1 unless option bytes force flash boot (nSWBOOT0 = 0) or the pull-up is removed. Verify option bytes / boot behavior on the first bring-up — otherwise the chip enters the system bootloader instead of your firmware.
- **U10 SKY67183 EN (pin 5) is tied to GND** in the schematic → LNA permanently disabled (EN is active high, max 2.8 V). Check whether that is intentional (the `/PREAMP_EN` net only drives U7/U9, not U10).
- TCA9546A `/RESET` is tied high through R41 10k (no GPIO) and A0–A2 are grounded: fixed address 0x70, channel 3 unused.
- PB6/PB7 are plain header GPIOs; PB6 has no I2C on this MCU (I2C1 is on PB8/PB9), both have USART1 alternates.
- All three CAT5171s share address 0x2C, reachable only through their own mux channel (0, 1, 2).
- SD card is SPI-only (DAT1/DAT2 not wired) — use SPI mode, not 4-bit SDIO.
- PC14, PB2, PB4 are unconnected.
- `Hardware/` was not modified; this file lives in `Software/stm32g474cb-firmware/`.
