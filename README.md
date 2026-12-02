# FMCW Radar

The KiCad 10 production schematic is `FMCW Radar.kicad_sch`, including `Coupler.kicad_sch`. It uses Gainsil GS8626-SR op amps ([LCSC C5179660](https://www.lcsc.com/product-detail/C5179660.html)).

## Validate

```powershell
kicad-cli sch erc --severity-all --exit-code-violations -o ERC.rpt "FMCW Radar.kicad_sch"
kicad-cli pcb drc --refill-zones --schematic-parity --severity-all --exit-code-violations -o PCB-DRC.rpt "FMCW Radar.kicad_pcb"
```

`FMCW Radar.kicad_pcb` is a routed, four-layer 70.5 × 40 mm board with six Ø3.2 mm mounting holes. The top-layer RF traces reference the `In1.Cu` ground plane. KiCad 10.0.3 PCB DRC reports **0 violations, 0 unconnected items, and 0 schematic parity issues**.

[ERC.rpt](ERC.rpt) is from an earlier schematic revision. The current schematic reports 0 ERC errors and 62 library warnings, including missing library entries for the embedded U10 and U13 symbols.

## Order parts

[BOM.csv](BOM.csv) and [LCSC-order.csv](LCSC-order.csv) are purchasing snapshots for an earlier design with the Infineon BGAP2S20A. The current schematic and PCB use the YG602020 at U10 and the TPS22918DBVR at U13. Regenerate the fitted BOM from the current schematic before uploading it to the [LCSC BOM Tool](https://www.lcsc.com/bom).

## Before fabrication

- Confirm the fabricator’s stackup and 50 Ω trace geometry. The layout uses nominal 0.20 mm top-layer RF traces and a 0.115 mm dielectric to the ground plane; the actual impedance depends on the fabricator’s material and process.
- Confirm the `PA_EN` and `PA_5V` behavior and verify RF performance on the prototype. Set firmware sweep limits to the authorized band.
- Firmware must configure PB8/PB9 for I²C, select one TCA9546A channel at a time (U7, U5, U9 on channels 0–2), program the CAT5171s at 7-bit address `0x2C`, and calibrate DAC2 for baseband offset. Verify 8 MHz crystal startup/load and ADC settling.
- The separate filter simulation and its TLV9062 model were left intact. They do not validate GS8626-SR behavior in the production schematic.
