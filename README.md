# FMCW Radar schematic

`FMCW Radar.kicad_sch` is the current KiCad 10 main sheet, including the LC29H(EA) GNSS section at U13. The saved design is **not ready for fabrication or purchase**.

## Fabrication and design rules

JLCPCB 4-layer, 1.6 mm, `JLC04161H-7628` stackup (1 oz outer / 0.5 oz inner): L1 signal, **L2 solid GND**, L3 power, L4 signal.

- Board-wide limits, net classes and track/via presets live in `FMCW Radar.kicad_pro` (Board Setup).
- JLCPCB-specific rules live in `FMCW Radar.kicad_dru`.
- Track presets: 0.15 mm escape, 0.20 mm signal, 0.35 mm RF, 0.50 mm power.
- Net class `RF` routes at 0.35 mm, about 49 ohm microstrip over the L2 ground plane.

## Validate

```powershell
kicad-cli sch erc --severity-all --exit-code-violations -o ERC.rpt "FMCW Radar.kicad_sch"
```

[ERC.rpt](ERC.rpt) is the December 8 report. See the [current schematic review](SCHEMATIC_REVIEW.md) and [old-to-new reference map](Refdes-map.csv). Input J8 accepts 7–24 V DC and feeds both U17 (AP63200WU-7, nominal 3.3 V) and U19 (5 V).

## Bill of materials

[BOM.csv](BOM.csv) is regenerated from the saved main sheet by running `python generate_bom.py` from this directory: 191 positions, 184 fitted, 183 to procure as flagged. J4, the fitted GNSS U.FL connector, is excluded from procurement; the minimum buy for the identical J1/J2 covers it.

[LCSC-quote.csv](LCSC-quote.csv) and [LCSC-order.csv](LCSC-order.csv) are the December 8 pricing and order snapshots. They predate the STM32 bypass capacitors, the low-profile capacitor changes, and the AP63200 buck. Use [BOM.csv](BOM.csv) for current part numbers and quantities.

## Historical review notes — pre-ESP32 revision, superseded

1. **GNSS supply and ground are isolated.** U13 VCC and V_BCKP use `+3.3V`, not the driven `+3V3`. U13 pin 24 and its supply bypass capacitors use `Earth`, not board `GND`. The other U13 ground pins use `GND`. Resolve the net mismatch before power-up; a power flag alone does not fix it.
2. **GNSS-to-MCU logic high is not guaranteed.** U13 TXD1 goes directly to STM32 PA3; ANT_ON similarly goes to PC13. Quectel specifies 2.1 V minimum output high, below STM32’s 2.31 V guaranteed input high at 3.3 V. R30/R31 already divide the opposite UART direction. Verify or translate the two direct inputs.
3. **GNSS antenna and timing need a design decision.** J8 is biased from VDD_RF through R28/L2; select a compatible active L1/L5 antenna and check voltage at its rated current. The current MMCX land pattern assumes a 1.0 mm PCB edge. U13’s 1PPS is not routed to the MCU; it cannot provide hardware timing in this revision.
4. **Verify the buck input and source selection.** The LM2596 5 V datasheet specifies regulation over 7–40 V, but J7 says 6.5–40 V. J3 is directly on the buck’s +5 V output net; establish whether it is an output or an alternate input before powering both connections.
5. **PCB is not synced.** KiCad DRC found 57 rule violations, 305 unconnected items, and 111 schematic parity issues. The board was not edited. Sync it only after the electrical review items are resolved, then rerun DRC.

References: [Quectel LC29H hardware design](https://download.mikroe.com/documents/datasheets/LC29HEA_datasheet.pdf), [STM32G474 datasheet](https://www.st.com/resource/en/datasheet/stm32g474cb.pdf), [TI LM2596 datasheet](https://www.ti.com/lit/ds/symlink/lm2596.pdf).
