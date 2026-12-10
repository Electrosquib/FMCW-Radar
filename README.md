# FMCW Radar schematic

`FMCW Radar.kicad_sch` is the current KiCad 10 main sheet, including the LC29H(EA) GNSS section at U13. The saved design is **not ready for fabrication or purchase**.

## Validate

```powershell
kicad-cli sch erc --severity-all --exit-code-violations -o ERC.rpt "FMCW Radar.kicad_sch"
```

[ERC.rpt](ERC.rpt) records **0 errors and 1 warning** (`SPI3_MISO` is unused). See the [current schematic review](SCHEMATIC_REVIEW.md) and [old-to-new reference map](Refdes-map.csv). All 180 references have resolvable footprints with matching numbered pads. U3/U4/U6 each retain their two amplifier units and their power unit. Input J8 now accepts 7–24 V DC and feeds both U17 (3.3 V) and U19 (5 V).

## Bill of materials

[BOM.csv](BOM.csv) is regenerated from the saved main sheet by running `python generate_bom.py` from this directory: 180 positions, 173 fitted, 172 to procure as flagged. J4, the fitted GNSS U.FL connector, is excluded from procurement; the minimum buy for the identical J1/J2 covers it.

[LCSC-quote.csv](LCSC-quote.csv) is the 2026-12-08 USD snapshot for one prototype; [LCSC-order.csv](LCSC-order.csv) is the corresponding upload. The **$53.91** subtotal is for 67 in-stock SKUs (168 procurement positions), after aggregating each SKU and applying minimum buys and multiples. Shipping, tax and unavailable items are excluded. The comparison prioritized total buy cost among checked compatible parts; unit prices at reel quantity were not used. Example: seven 1 nF C0G capacitors require a 10-piece buy at $0.0043/pc instead of 100 at $0.0068/pc. Preserve RF-critical parts where GHz equivalence is unproven. U12 and U17 were out of stock; U1 and U13 need another supplier.

## Historical review notes — pre-ESP32 revision, superseded

1. **GNSS supply and ground are isolated.** U13 VCC and V_BCKP use `+3.3V`, not the driven `+3V3`. U13 pin 24 and its supply bypass capacitors use `Earth`, not board `GND`. The other U13 ground pins use `GND`. Resolve the net mismatch before power-up; a power flag alone does not fix it.
2. **GNSS-to-MCU logic high is not guaranteed.** U13 TXD1 goes directly to STM32 PA3; ANT_ON similarly goes to PC13. Quectel specifies 2.1 V minimum output high, below STM32’s 2.31 V guaranteed input high at 3.3 V. R30/R31 already divide the opposite UART direction. Verify or translate the two direct inputs.
3. **GNSS antenna and timing need a design decision.** J8 is biased from VDD_RF through R28/L2; select a compatible active L1/L5 antenna and check voltage at its rated current. The current MMCX land pattern assumes a 1.0 mm PCB edge. U13’s 1PPS is not routed to the MCU; it cannot provide hardware timing in this revision.
4. **Verify the buck input and source selection.** The LM2596 5 V datasheet specifies regulation over 7–40 V, but J7 says 6.5–40 V. J3 is directly on the buck’s +5 V output net; establish whether it is an output or an alternate input before powering both connections.
5. **PCB is not synced.** KiCad DRC found 57 rule violations, 305 unconnected items, and 111 schematic parity issues. The board was not edited. Sync it only after the electrical review items are resolved, then rerun DRC.

References: [Quectel LC29H hardware design](https://download.mikroe.com/documents/datasheets/LC29HEA_datasheet.pdf), [STM32G474 datasheet](https://www.st.com/resource/en/datasheet/stm32g474cb.pdf), [TI LM2596 datasheet](https://www.ti.com/lit/ds/symlink/lm2596.pdf).
