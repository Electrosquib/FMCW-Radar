# FMCW Radar schematic

`FMCW Radar.kicad_sch` is the current KiCad 10 main sheet, including the LC29H(EA) GNSS section at U13. The saved design is **not ready for fabrication or purchase**.

## Validate

```powershell
kicad-cli sch erc --severity-all --exit-code-violations -o ERC.rpt "FMCW Radar.kicad_sch"
```

[ERC.rpt](ERC.rpt) records **2 errors and 0 warnings**, with the project rules unchanged. All 147 board references (140 fitted, 7 DNP) have a resolvable footprint and matching symbol pin/footprint pad numbers. The before/after netlists match; only footprint fields changed on the sheet.

## Price and stock snapshot — 2026-12-06

[BOM.csv](BOM.csv) reflects the saved main sheet and includes DNP and external-source items. [LCSC-order.csv](LCSC-order.csv) contains 57 in-stock LCSC lines with minimum quantities and order multiples applied for one prototype. The quoted subtotal is **$50.65 USD**, excluding external parts, shipping, and taxes. It prioritizes low checkout cost and low minimums among compatible parts checked; it is not a market-wide lowest-price guarantee. Recheck stock, especially U11 (2 units at check), before placing an order.

No matching LCSC listing was verified for the bare GNSS module (U13, Quectel LC29HEAMD), U2, U21, or the exact 1.0 mm edge-mount MMCX jack (J8). They are not in the upload CSV. The BOM selects the 2.5 V AP2112K for U5; its schematic purchasing field still points to the 3.3 V SKU. It also specifies a 60 V SMA catch diode for D1 rather than the 40 V part in the schematic link. No cart or order was created.

## Second schematic review

1. **GNSS supply and ground are isolated.** U13 VCC and V_BCKP use `+3.3V`, not the driven `+3V3`. U13 pin 24 and its supply bypass capacitors use `Earth`, not board `GND`. The other U13 ground pins use `GND`. Resolve the net mismatch before power-up; a power flag alone does not fix it.
2. **GNSS-to-MCU logic high is not guaranteed.** U13 TXD1 goes directly to STM32 PA3; ANT_ON similarly goes to PC13. Quectel specifies 2.1 V minimum output high, below STM32’s 2.31 V guaranteed input high at 3.3 V. R30/R31 already divide the opposite UART direction. Verify or translate the two direct inputs.
3. **GNSS antenna and timing need a design decision.** J8 is biased from VDD_RF through R28/L2; select a compatible active L1/L5 antenna and check voltage at its rated current. The current MMCX land pattern assumes a 1.0 mm PCB edge. U13’s 1PPS is not routed to the MCU; it cannot provide hardware timing in this revision.
4. **Verify the buck input and source selection.** The LM2596 5 V datasheet specifies regulation over 7–40 V, but J7 says 6.5–40 V. J3 is directly on the buck’s +5 V output net; establish whether it is an output or an alternate input before powering both connections.
5. **PCB is not synced.** KiCad DRC found 57 rule violations, 305 unconnected items, and 111 schematic parity issues. The board was not edited. Sync it only after the electrical review items are resolved, then rerun DRC.

References: [Quectel LC29H hardware design](https://download.mikroe.com/documents/datasheets/LC29HEA_datasheet.pdf), [STM32G474 datasheet](https://www.st.com/resource/en/datasheet/stm32g474cb.pdf), [TI LM2596 datasheet](https://www.ti.com/lit/ds/symlink/lm2596.pdf).
