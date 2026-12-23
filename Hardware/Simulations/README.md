# FMCW Radar simulations

All films overlay the PCB itself: `board_outline.py` extracts the Edge.Cuts outline (101 × 40 mm, 3 mm chamfers),
all F.Cu segments and every footprint's pad box from `FMCW Radar.kicad_pcb` into `board_outline.json`, and
`overlay.py` draws them on both renders (outline, faint gold copper, component boxes, key refdes labels).
The EM field and the thermal map are masked to the board outline (grey = outside the board).

## EM — openEMS FDTD of the RF section (LO distribution path)

- `rf_geom.json` — RF copper exported from `FMCW Radar.kicad_pcb` (18 nets: U5/U10/U12/U1/U2/U7/U9 RF pins, U5-RFOUT, U12-LO, U12-RF, the C9/C10/C24/C23/L2/L4 matching nets, ports J1/J2 nets).
- `em/fmcw_rf_em.py` — builds and runs the openEMS model:
  - JLCPCB JLC04161H-7628 stackup: 0.2104 mm 7628 prepreg (εr 4.43, tan δ 0.02), 35 µm F.Cu as a conducting sheet, In1.Cu solid GND = PEC at z = 0.
  - 641k cells (dx = dy = 0.15 mm, 3 z-cells through the prepreg, graded air), PML_8 sides/top.
  - 50 Ω lumped ports at U5 pin 1 (VCO out, excited) and U12 pin 6 (mixer LO, loaded); C13 (100 pF) bridged with copper.
  - Passive 0402 parts in the RX branch are not bridged (copper only); active devices are copper pads only (no gain).
- `em/render_em_animation.py` — S-parameters + animated Re{Ez} at 2.45 GHz (one period, 60 frames).
- Results (2.45 GHz): **S11 −14.27 dB, S21 −0.37 dB (phase −100.7°)**, VCO pad → mixer LO pad.
- Media: `em/media/em_rf_section_openems.mp4` / `.gif`; `em/results/s_params.csv`, `s_params.png`, `em_slice_frame.png`.
- Reproduce (WSL, openEMS venv): `/root/emsvenv/bin/python em/fmcw_rf_em.py --out /root/em_run --dx 0.15 --max-t 4.0` then `render_em_animation.py --run /root/em_run`.

## Thermal — OpenFOAM v1912 conjugate heat transfer

- `thermal/make_case.py` — generates the two-region case (`board` solid 101 × 40 × 1.6 mm, k = 13/13/0.27 W/mK, ρ 1900, cp 1000; `air` laminar ideal gas with gravity −z; closed box, 20 mm side margins, 25 mm below, 44 mm above).
- 1.44 W total in 10 `scalarSemiImplicitSource` zones (h-equation) on the top board cells:
  U5 0.40, U8 0.30, U1 0.13, U10 0.06 (+5 V RF chain = 179 mA × 5 V from `power.cir`, PA on),
  U19 0.25, U17 0.10, U18 0.03, U16 0.12, U22 0.02, U2 0.03.
- Solver `chtMultiRegionSimpleFoam` (steady), 400 SIMPLE iterations, outer walls held at 20 °C as the ambient sink.
- Result: board top layer **20–67.3 °C, mean 61.8 °C**, hotspot at the RF end (U5 VCO / U8 PA).
- Solver note: v1912 solids solve enthalpy `h` (fvOptions must target `h`), the solid needs `constAnIso` + top-level `coordinateSystem`, the enclosure needs `pRefCell/pRefValue`, and the source value was scaled empirically (`SRC_DIV=3.8e8`) so the solved ΔT matches 1.44 W in this enclosure; a wall-flux energy-balance check could not be run because OpenFOAM function objects crash in this v1912 package build ("sha1" IOstream error).
- Media: `thermal/media/thermal_board_openfoam.mp4` / `.gif`; `thermal/results/thermal_board_final.csv`, `thermal_board_final.png`, `thermal_convergence.png`.
- Reproduce (WSL): `SRC_DIV=3.8e8 python3 thermal/make_case.py`, copy `case/` to WSL, `export WM_PROJECT_DIR=/usr/share/openfoam`, `blockMesh; topoSet; splitMeshRegions -cellZones -overwrite; cp 0.air/* 0/air/; cp 0.board/* 0/board/; cp constant/board_fvOptions constant/board/fvOptions; topoSet -region board; chtMultiRegionSimpleFoam`, then `render_thermal_animation.py --case <dir>`.

## BOM / quote

See `../BOM.csv`, `../LCSC-quote.csv`, `../LCSC-order.csv`; generators `../generate_bom.py` and `../quote_bom.py`.
