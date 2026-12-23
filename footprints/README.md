# VCO97S8

Library ID: `FMCW Footprints:VCO97S8`. The project `fp-lib-table` maps
`FMCW Footprints` to `footprints/FMCW_Radar.pretty`, the single directory for
custom footprints. No global library entry is required.

Source: https://www.hcixtal.com/uploads/44524/files/VCO97S8.pdf, page 2.
Uses the manufacturer land-pattern drawing, with pin 1 at upper left.
This is a 180-degree rotation of the package top-view drawing.
Body: 7 x 9 mm. A simplified 3D viewer model is linked.

| Pads | Function | Center coordinates, mm | Size, mm |
|---|---|---|---|
| 1 | RFOUT | (-3.1, -3.0) | 1.6 x 1.6 |
| 2 | GND | (-3.1, 0) | 1.6 x 2.6 |
| 3 | GND | (-3.1, 3.0) | 1.6 x 1.6 |
| 4 | GND | (0, 4.05) | 2.0 x 1.5 |
| 5 | VT | (3.1, 3.0) | 1.6 x 1.6 |
| 6 | GND | (3.1, 0) | 1.6 x 2.6 |
| 7 | VCC | (3.1, -3.0) | 1.6 x 1.6 |
| 8 | GND | (0, -4.05) | 2.0 x 1.5 |

Coordinates use KiCad front-view axes: +X right, +Y down.
The 4.6 mm inner horizontal gap yields X centers +/-3.1 mm.
The 0.9 mm vertical gap yields corner Y centers +/-3.0 mm.
The 0.5 mm offset yields end-pad Y centers +/-4.05 mm.
Courtyard clearance is 0.25 mm beyond the body and lands.

The schematic uses the same land pattern for the Innotion YSGM233008,
verified against [its datasheet, page 4](https://www.lcsc.com/datasheet/C52043363.pdf).
All ground pads, including pad 4, are represented and connected.

## 3D models

`3dmodels/` contains simplified KiCad VRML models for component visualization,
not manufacturer CAD or STEP clearance data. The USB-C and CD542 mixer
footprints are from the [KiCad footprint library](https://gitlab.com/kicad/libraries/kicad-footprints),
licensed under [CC BY-SA 4.0 with the KiCad library exception](https://www.kicad.org/libraries/license/).
Only their model paths were changed.
The HRO USB-C STEP file is copied unmodified from KiCad's RoyalBlue54L Feather
demo under [CERN-OHL-P-2.0](3dmodels/CERN-OHL-P-2.0.txt).
Board outlines and the bare solder-pad header have no separate component body.

## Other project footprints

| Library ID | Source |
|---|---|
| `FMCW Footprints:Infineon_PG-TSNP-16-12` | [Infineon land pattern](https://www.infineon.com/package/PG-TSNP-16-12) and [BGAP2S20A datasheet](https://www.infineon.com/assets/row/public/documents/30/49/infineon-bgap2s20a-datasheet-en.pdf). Pad 17 is the exposed ground pad. |
| `FMCW Footprints:DC2337J5010AHF` | [Anaren mounting footprint and configuration 1](https://www.lcsc.com/datasheet/C509396.pdf). Add ground vias at pads 3 and 4 in layout. |
| `FMCW Footprints:BD2130J5050AHF` | [TTM/Anaren mounting footprint](https://cdn.ttm.com/repository/products/wireless-xinger/balun-transformers/BD2130J5050AHF/BD2130J5050AHF.pdf) for the 2.1–3.0 GHz 50:50 Ω 0805 balun. Same 6-pad J-package land pattern as `DC2337J5010AHF`: pads 0.41 × 0.33 mm, 0.66 mm column pitch, 0.99 mm row spacing. Pin 1 is bottom-left, marker at left; pads 2 (GND/DC) and 5 (GND) are the middle column where the ground vias go. Pin 6 is NC. |
| `FMCW Footprints:Mini-Circuits_DZ885` | [MCA1-42+ datasheet, page 1](https://www.lcsc.com/datasheet/C34205268.pdf). Route the ground pads and 50 Ω traces per the reference layout. |
| `FMCW Footprints:SKY67183-396LF` | [Skyworks Figure 35](https://www.lcsc.com/datasheet/C1870735.pdf). Pad 9 is ground; the two unnumbered shapes are paste openings. |

## Board outlines

| Footprint | Board size | Mounting |
|---|---|---|
| `FMCW Footprints:BoardOutline_30.5x30.5_M3` | 40 × 40 mm | Four holes on a 30.5 × 30.5 mm square |
| `FMCW Footprints:BoardOutline_2x3_30.5mm_M3` | 70.5 × 40 mm | Six holes on a 30.5 mm grid, two rows by three columns (61 × 30.5 mm across the outer hole centers) |
| `FMCW Footprints:BoardOutline_Dual_30.5x30.5_M3` | 80 × 40 mm | Eight holes: two 30.5 × 30.5 mm squares, 40 mm center-to-center (9.5 mm between the inner columns) |
| `FMCW Footprints:BoardOutline_4x2_30.5mm_M3` | 101 × 40 mm | Eight holes on a 30.5 mm grid, two rows by four columns (91.5 × 30.5 mm across the outer hole centers; three 30.5 × 30.5 mm sections) |

All have Ø3.2 mm non-plated M3 clearance holes, 3 × 3 mm corner chamfers, and a centered origin. The `4x2` outline also carries 0.3 mm F.SilkS + B.SilkS rings (1.75 mm radius, Ø3.5 mm) around each hole. Place **one** outline in PCB Editor: its `Edge.Cuts` lines are the actual board perimeter.
