# FMCW Radar schematic

The KiCad 10 production schematic is `FMCW Radar.kicad_sch`, including `Coupler.kicad_sch`. It uses Gainsil GS8626-SR op amps ([LCSC C5179660](https://www.lcsc.com/product-detail/C5179660.html)).

## Validate

```powershell
kicad-cli sch erc --severity-all --exit-code-violations -o ERC.rpt "FMCW Radar.kicad_sch"
```

[ERC.rpt](ERC.rpt) records **0 errors and 0 warnings**, with the existing project rules and exclusions unchanged. All 117 physical references (112 fitted, 5 DNP) have a footprint; the exported symbol pin numbers were checked against their footprint pad numbers.

## Order parts

1. Open [LCSC BOM Tool](https://www.lcsc.com/bom) and upload [LCSC-order.csv](LCSC-order.csv).
2. Map **LCSC Part Number** and **Quantity**, then click **Create BOM**. Verify exact matches.
3. Select the matched lines and click **Add to Cart**. No live cart was created and no order was placed.

[BOM.csv](BOM.csv) includes designators, manufacturer part numbers, links, board quantities, order minimums and multiples, unit prices at the order quantity, and line totals. The **$46.77 USD** parts subtotal was checked on **2026-11-30** for one board and 43 order lines, including required extra pieces from cut-tape minimums. It excludes shipping, tax, PCB fabrication, cables, and antennas. Recheck availability at checkout; LCSC displayed only one coupler (C509396) and two mixers (C34205268).

## Before fabrication

- The existing PCB is a draft and was not changed. It has no board outline and still has unrouted connections. Update it from the schematic, route it, and run PCB DRC before ordering boards.
- `PA_EN` defaults off. The stocked YG602020 is a lower-output substitute for the originally drawn PA; the old transmit-power estimate does not apply. Confirm RF output, LO drive, matching, harmonics, and tuning range on the prototype. Calibrate the sweep and set firmware limits to the band authorized for the intended use.
- Firmware must configure PB8/PB9 for I²C, select one TCA9546A channel at a time (U7, U5, U9 on channels 0–2), program the CAT5171s at 7-bit address `0x2C`, and calibrate DAC2 for baseband offset. Verify 8 MHz crystal startup/load and ADC settling.
- The separate filter simulation and its TLV9062 model were left intact. They do not validate GS8626-SR behavior in the production schematic.
