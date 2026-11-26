# VCO97S8

Library ID: `FMCW_Radar:VCO97S8`.

Source: https://www.hcixtal.com/uploads/44524/files/VCO97S8.pdf, page 2.
Uses the manufacturer land-pattern drawing, with pin 1 at upper left.
This is a 180-degree rotation of the package top-view drawing.
Body: 7 x 9 mm. No 3D model supplied.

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

Assign the library ID above to the schematic symbol in KiCad.
The existing VCO97S8 symbol lacks ground pin 4; add it and connect
it to GND before updating the PCB. The symbol was not modified.
