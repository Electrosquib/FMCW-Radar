# FMCW radar analog SPICE report

**Revision note:** The decks/results below describe the older hardware. For the ADE-30+ mixer, resistor-biased IF input and STM32 PA0 response, use [if-to-adc.cir](if-to-adc.cir) and the [current schematic recheck](../SCHEMATIC_REVIEW.md). The old C34 fault is fixed; device names in the decks predate the [reference reassignment](../Refdes-map.csv).

[Open the visual report](Schematics%20and%20Signal%20Levels.pdf) for zoomable KiCad schematics, simulation plots, and a final page previewing the PCB mounting outlines. To regenerate it, run `python build_visual_report.py` from this directory with KiCad CLI, ngspice, Matplotlib, NumPy, and pypdf available.

**Fabrication blocker: the mixer IF has no signal connection to an amplifier input.** KiCad's exported netlist puts U11 pin 3, R37 and C34 on `/MIXER_IF`; the other end of C34 is on `+2V5`. U3A+ is driven by the filtered 2.5 V reference, and U3A− only sees its gain network. Any simulated beat at the ADC with the circuit wired this way comes through the reference rail, not a dedicated IF path.

## Results

All five decks ran in ngspice 42. The device models are behavioral; these results are a schematic check, not hardware sign-off.

| Deck | What was simulated | Result |
|---|---|---|
| [tune.cir](tune.cir) | DAC1 → three-section RC filter → U6A → U8 tuning input; DC, AC and 100 µs ramp | Low-frequency gain **1.510 V/V**; −3 dB at **30.85 kHz**. A 0.3→1.0 V DAC ramp lags by **6.01 µs** at midscale, or about **7.7 MHz** on this ramp. The linear VCO model maps **0.489 V DAC** to **2.450 GHz**; calibrate against the actual VCO. |
| [rf.cir](rf.cir) | U8 → U15 → U11 LO and U10 → J1; J2 → U12 matching → U11 RF | At 2.45 GHz, with an assumed +8 dBm VCO and 50 Ω ports: mixer LO **+7.43 dBm** (nominal requirement +7 dBm), PA input **−2.50 dBm**, TX into the dummy load **+12.88 dBm**, J2-to-mixer RF gain **+19.39 dB**. The **0.43 dB** nominal LO margin warrants measurement at the mixer pin. |
| [baseband.cir](baseband.cir), as wired | U11 difference-frequency equivalent → C34 → 2.5 V rail → U3/U4 → ADC | At 10 kHz, RF-beat-to-ADC gain is **+6.21 dB** with the assumed 0.15 Ω regulator output impedance (100 µV peak in gives **0.409 mVpp** out), and **−97.26 dB** with a nearly ideal rail. This sensitivity confirms the output rides on rail coupling; neither value predicts board gain. |
| [baseband.cir](baseband.cir), diagnostic | Series test injection at U3A+, all three digipots at code 240, mixer stimulus disconnected | **33.04 dB** gain at 10 kHz; 1 mV peak in gives **89.8 mVpp** centered at **1.65 V**. Model bandwidth **4.20 MHz** is not an anti-alias filter for typical low-rate sampling. The 5 pF ADC hold capacitor reaches half of a 12-bit LSB in **1.75 µs** from a 0 V precharge at midscale; verify with the actual ADC clock and channel sequence. |
| [power.cir](power.cir) | J3, AP2112 rails, PA switch and quick discharge, LNA bias | Modeled 5 V draw **107 mA PA off / 179 mA PA on**; PA rail reaches **4.98 V** with **2.55 ms rise / 81 µs fall** (10–90%). A forced 4.2 V input dip pulls the PA rail to **4.18 V** while the regulated rails stay above **3.29 V** and **2.49 V**. Assumes 0.10 Ω input source resistance and 20 mA idle MCU load. |
| [clock.cir](clock.cir) | Y1 and MCU HSE loading | Y1 sees **12.5 pF** with 5 pF assumed at each pin, versus **20 pF** specified. This is a load check, not an oscillator startup simulation. |

At the digipots' power-on code 128, the nominal model needs **2.49967 V** on DAC2 to center the ADC. A **0.54 mV** DAC2 change spans **200 mV** at the ADC (1.55–1.75 V), less than one ideal 12-bit DAC step on 3.3 V (**0.806 mV**). With DAC2 held at 0 V, the ADC sits near **3.07 V** because the baseband output clips. Reduce gain before trimming and verify headroom with a real offset and DAC model.

## Before fabrication

1. **Fix IF routing first.** Give C34 a dedicated amplifier input path with explicit AC coupling and DC bias; rerun the loaded mixer-to-ADC test and check anti-aliasing at the intended sample rate. The diagnostic injection is not a proposed schematic change.
2. **Reconcile the manufacturing files.** The decks follow [`FMCW Radar.kicad_sch`](../FMCW%20Radar.kicad_sch) and [`Coupler.kicad_sch`](../Coupler.kicad_sch) at `0be998a`: U10 is YG602020, fed via L2 and TPS22918 U13. The root BOM and README still describe the older Infineon stage. Confirm C35's voltage rating against TI's ≥20 V recommendation at 5 V.
3. **Validate the models on hardware.** Measure LO drive, RF match/gain and the VCO tuning curve with terminated fixtures; scope ADC acquisition, rail transients, and 8 MHz startup. The decks do not model mounted S-parameters, PCB parasitics, antenna propagation, mixer harmonics, noise, or worst-case PVT. U14 firmware and the digital I²C switch are outside scope; the CAT5171 code and ADC sample switch are parameters. DNP options and standalone alternate sheets are not fitted in these tests.

## Reproduce

From this checkout in PowerShell, with `ngspice` on `PATH`:

```powershell
Set-Location -LiteralPath 'C:\Users\Levi Farinas\Documents\GitHub\FMCW Radar\FMCW Radar\Electrical Simulations'
foreach ($deck in 'tune', 'rf', 'baseband', 'power', 'clock') {
    ngspice -n -b "$deck.cir"
    if ($LASTEXITCODE -ne 0) { throw "$deck.cir failed" }
}
```

The decks print measurements and have basic numerical checks. Adjust the `.param` values at the top of each deck; the two baseband regimes are selected in its `.control` block. [analog.lib](analog.lib) contains the shared GS8626, CAT5171 and AP2112 surrogates. The older TLV9062 filter simulation is unchanged.

Model references: [YSGM233008](https://www.lcsc.com/product-detail/C52043363.html), [YG602020](https://datasheet.lcsc.com/datasheet/pdf/3342cd768561cde8d0ce8af9eb72824f.pdf?productCode=C52043253), [TTM coupler](https://cdn.ttm.com/repository/products/wireless-xinger/10-20-30-dB-directional-couplers/DC2337J5010AHF/DC2337J5010AHF.pdf), [MCA1-42+](https://www.minicircuits.com/pdfs/MCA1-42+.pdf), [SKY67183](https://www.skyworksinc.com/-/media/409D78A8622A4A0FAADB0D8E555209B6.pdf), [GS8626](https://www.lcsc.com/product-detail/C5179660.html), [CAT5171](https://www.onsemi.com/pdf/datasheet/cat5171-d.pdf), [TPS22918](https://www.ti.com/lit/ds/symlink/tps22918.pdf), [STM32G474](https://www.st.com/resource/en/datasheet/stm32g474rb.pdf), [ST AN2867](https://www.st.com/resource/en/application_note/an2867-oscillator-design-guide-for-stm32-microcontrollers-stmicroelectronics.pdf).
