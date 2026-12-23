#!/usr/bin/env python3
"""Generate the OpenFOAM (v1912) conjugate-heat-transfer thermal case for the FMCW radar PCB.

Two regions: `board` (solid, 101 x 40 x 1.6 mm, anisotropic k) and `air` (fluid, buoyant).
Steady solver: chtMultiRegionSimpleFoam. Component dissipation is injected with
fvOptions scalarSemiImplicitSource on cellZones covering each part's pad footprint on the
top board layer.

Usage: python make_case.py            -> writes ./case/
"""
import json
import math
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
CASE = HERE / "case"
GEOM = HERE.parent / "rf_geom.json"

# board corner in KiCad mm -> local origin at board bottom-left
BX0, BY0, BX1, BY1 = 108.0, 56.75, 209.0, 96.75
T_BOARD = 0.0016
AX0, AY0, AX1, AY1 = -0.020, -0.020, 0.101 + 0.020, 0.040 + 0.020   # air box (m, local)
AZ0, AZ1 = -0.026, 0.044

NX = [6, 40, 6]      # x cells: margin, board, margin
NY = [6, 16, 6]
NZ = [8, 2, 16]      # below board, board, above board
GX = [0.35, 1.0, 2.85]
GY = [0.35, 1.0, 2.85]
GZ = [0.35, 1.0, 2.85]
CX = (0.101) / NX[1]      # board x cell size
CY = (0.040) / NY[1]
CZ = T_BOARD / NZ[1]
VCELL = CX * CY * CZ

RHO_S, CP_S = 1900.0, 1000.0
T_AMB = 293.15
# component dissipation (W) - see README.md for the basis of each number
POWER = {
    "U5": 0.40, "U8": 0.30, "U1": 0.13, "U10": 0.06,          # +5 V RF chain (0.89 W = 179 mA @ 5 V, PA on)
    "U19": 0.25,                                               # LM2596 5 V buck loss
    "U17": 0.10,                                               # AP63200 3V3 buck loss
    "U18": 0.03,                                               # AP2112 2.5 V LDO
    "U16": 0.12, "U22": 0.02, "U2": 0.03,                      # STM32, RAM, DSA
}
SOURCE_FIELD = os.environ.get("SRC_FIELD", "h")   # the solid energy equation is solved for enthalpy h
SOURCE_DIV = float(os.environ.get("SRC_DIV", RHO_S * CP_S))
K_ANI = (13.0, 13.0, 0.27)     # W/mK  x,y in-plane (Cu layers) / z through FR4


def hdr(cls, obj, loc=None):
    return ("FoamFile\n{\n    version     2.0;\n    format      ascii;\n    class       %s;\n"
            "%s    object      %s;\n}\n" % (cls, ('    location    "%s";\n' % loc) if loc else "", obj))


def w(rel, text):
    p = CASE / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def blocks_and_verts():
    X = [AX0, 0.0, 0.101, AX1]
    Y = [AY0, 0.0, 0.040, AY1]
    Z = [AZ0, -T_BOARD, 0.0, AZ1]
    verts = []
    for k in range(4):
        for j in range(4):
            for i in range(4):
                verts.append((X[i], Y[j], Z[k]))

    def v(i, j, k):
        return i + 4 * (j + 4 * k)

    blocks = []
    for k in range(3):
        for j in range(3):
            for i in range(3):
                hexv = (v(i, j, k), v(i + 1, j, k), v(i + 1, j + 1, k), v(i, j + 1, k),
                        v(i, j, k + 1), v(i + 1, j, k + 1), v(i + 1, j + 1, k + 1), v(i, j + 1, k + 1))
                blocks.append((hexv, (NX[i], NY[j], NZ[k]), (GX[i], GY[j], GZ[k])))
    return verts, blocks


def compile_dict():
    return hdr("dictionary", "controlDict", "system") + """
application     chtMultiRegionSimpleFoam;
startFrom       startTime;
startTime       0;
stopAt          endTime;
endTime         %d;
deltaT          1;
writeControl    timeStep;
writeInterval   10;
purgeWrite      0;
writeFormat     ascii;
writePrecision  7;
writeCompression off;
timeFormat      general;
timePrecision   6;
runTimeModifiable yes;
""" % int(os.environ.get("END_TIME", "400"))


def blockmesh_dict():
    verts, blocks = blocks_and_verts()
    s = hdr("dictionary", "blockMeshDict", "system") + "\nscale 1;\n\nvertices\n(\n"
    for x, y, z in verts:
        s += f"    ({x:.6f} {y:.6f} {z:.6f})\n"
    s += ");\n\nblocks\n(\n"
    for hexv, d, g in blocks:
        s += "    hex (" + " ".join(str(h) for h in hexv) + f") ({d[0]} {d[1]} {d[2]}) simpleGrading ({g[0]} {g[1]} {g[2]})\n"
    s += ");\n\nedges\n(\n);\n\nboundary\n(\n"
    s += "    ground\n    {\n        type wall;\n        faces\n        (\n"
    for k in (0,):
        for j in range(3):
            for i in range(3):
                s += f"            ({i + 4*j + 16*k} {i + 4*(j+1) + 16*k} {i+1 + 4*(j+1) + 16*k} {i+1 + 4*j + 16*k})\n"
    s += "        );\n    }\n    open\n    {\n        type patch;\n        faces\n        (\n"
    for i in range(3):      # top z = max
        for j in range(3):
            k = 3
            s += f"            ({i + 4*j + 16*k} {i+1 + 4*j + 16*k} {i+1 + 4*(j+1) + 16*k} {i + 4*(j+1) + 16*k})\n"
    for j in range(3):      # x = min side
        for k in range(3):
            s += f"            ({4*j + 16*k} {4*j + 16*(k+1)} {4*(j+1) + 16*(k+1)} {4*(j+1) + 16*k})\n"
    for j in range(3):      # x = max side
        for k in range(3):
            i = 3
            s += f"            ({i + 4*j + 16*k} {i + 4*(j+1) + 16*k} {i + 4*(j+1) + 16*(k+1)} {i + 4*j + 16*(k+1)})\n"
    for i in range(3):      # y = min side
        for k in range(3):
            s += f"            ({i + 16*k} {i+1 + 16*k} {i+1 + 16*(k+1)} {i + 16*(k+1)})\n"
    for i in range(3):      # y = max side
        for k in range(3):
            j = 3
            s += f"            ({i + 4*j + 16*k} {i + 4*j + 16*(k+1)} {i+1 + 4*j + 16*(k+1)} {i+1 + 4*j + 16*k})\n"
    s += "        );\n    }\n);\n\nmergePatchPairs\n(\n);\n"
    return s


def toposet_global():
    return hdr("dictionary", "topoSetDict", "system") + """
actions
(
    { name boardSet; type cellSet; action new; source boxToCell;
      box (0.0001 0.0001 -0.00159) (0.1009 0.0399 -0.0001); }
    { name board; type cellZoneSet; action new; source setToCellZone; set boardSet; }
    { name airSet; type cellSet; action new; source boxToCell;
      box (-0.020 -0.020 -0.026) (0.121 0.060 -0.0017); }
    { name airSet; type cellSet; action add; source boxToCell;
      box (-0.020 -0.020 0.0001) (0.121 0.060 0.044); }
    { name airSet; type cellSet; action add; source boxToCell;
      box (-0.020 -0.020 -0.0017) (-0.0001 0.060 0.0001); }
    { name airSet; type cellSet; action add; source boxToCell;
      box (0.1011 -0.020 -0.0017) (0.121 0.060 0.0001); }
    { name airSet; type cellSet; action add; source boxToCell;
      box (0.0 -0.020 -0.0017) (0.101 -0.0001 0.0001); }
    { name airSet; type cellSet; action add; source boxToCell;
      box (0.0 0.0401 -0.0017) (0.101 0.060 0.0001); }
    { name air; type cellZoneSet; action new; source setToCellZone; set airSet; }
);
"""


def region_props():
    return hdr("dictionary", "regionProperties", "constant") + """
regions
(
    fluid       (air)
    solid       (board)
);
"""


def g_file():
    return hdr("uniformDimensionedVectorField", "g", "constant") + """
dimensions      [0 1 -2 0 0 0 0];
value           (0 0 -9.81);
"""


def air_thermo():
    return hdr("dictionary", "thermophysicalProperties", "constant/air") + """
thermoType
{
    type            heRhoThermo;
    mixture         pureMixture;
    transport       const;
    thermo          hConst;
    equationOfState perfectGas;
    specie          specie;
    energy          sensibleEnthalpy;
}
mixture
{
    specie        { molWeight 28.97; }
    thermodynamics { Cp 1005; Hf 0; }
    transport      { mu 1.8e-05; Pr 0.7; }
}
"""


def board_thermo():
    kx, ky, kz = K_ANI
    return hdr("dictionary", "thermophysicalProperties", "constant/board") + f"""
thermoType
{{
    type            heSolidThermo;
    mixture         pureMixture;
    transport       constAnIso;
    thermo          hConst;
    equationOfState rhoConst;
    specie          specie;
    energy          sensibleEnthalpy;
}}
coordinateSystem
{{
    origin  (0 0 0);
    rotation
    {{
        type  axes;
        e1    (1 0 0);
        e2    (0 1 0);
    }}
}}
mixture
{{
    specie        {{ molWeight 50; }}
    transport     {{ kappa ({kx} {ky} {kz}); }}
    thermodynamics {{ Hf 0; Cp {CP_S}; }}
    equationOfState {{ rho {RHO_S}; }}
}}
"""


def fvschemes():
    return hdr("dictionary", "fvSchemes", "system") + """
ddtSchemes      { default steadyState; }
gradSchemes     { default Gauss linear; }
divSchemes
{
    default none;
    div(phi,U)      bounded Gauss upwind;
    div(phi,K)      bounded Gauss upwind;
    div(phi,h)      bounded Gauss upwind;
    div(phi,k)      bounded Gauss upwind;
    div(phi,epsilon) bounded Gauss upwind;
    div(((rho*nuEff)*dev2(T(grad(U))))) Gauss linear;
}
laplacianSchemes { default Gauss linear corrected; }
interpolationSchemes { default linear; }
snGradSchemes   { default corrected; }
wallDist        { method meshWave; }
"""


def air_fvsolution():
    return hdr("dictionary", "fvSolution", "system/air") + """
solvers
{
    p_rgh
    {
        solver          GAMG;
        smoother        GaussSeidel;
        tolerance       1e-7;
        relTol          0.01;
    }
    "(U|h|k|epsilon)"
    {
        solver          PBiCGStab;
        preconditioner  DILU;
        tolerance       1e-7;
        relTol          0.1;
    }
}
SIMPLE
{
    nNonOrthogonalCorrectors 0;
    pRefCell 0;
    pRefValue 100000;
    residualControl { p_rgh 1e-5; U 1e-5; h 1e-5; }
}
relaxationFactors
{
    fields     { rho 0.05; p_rgh 0.3; }
    equations  { U 0.7; h 0.9; }
}
"""


def board_fvsolution():
    return hdr("dictionary", "fvSolution", "system/board") + """
solvers
{
    "(T|h)"
    {
        solver          PCG;
        preconditioner  DIC;
        tolerance       1e-9;
        relTol          0.01;
    }
}
SIMPLE     { nNonOrthogonalCorrects 0; nNonOrthogonalCorrectors 0; }
relaxationFactors { equations { "(T|h)" 0.99; } }
"""


def field0_air():
    f = {}
    f["T"] = hdr("volScalarField", "T", "0/air") + f"""
dimensions      [0 0 0 1 0 0 0];
internalField   uniform {T_AMB};
boundaryField
{{
    ground  {{ type zeroGradient; }}
    open    {{ type fixedValue; value uniform {T_AMB}; }}
    air_to_board
    {{
        type            compressible::turbulentTemperatureCoupledBaffleMixed;
        Tnbr            T;
        kappaMethod     fluidThermo;
        value           uniform {T_AMB};
    }}
}}
"""
    f["U"] = hdr("volVectorField", "U", "0/air") + """
dimensions      [0 1 -1 0 0 0 0];
internalField   uniform (0 0 0);
boundaryField
{
    ground       { type noSlip; }
    open         { type noSlip; }
    air_to_board { type noSlip; }
}
"""
    f["p_rgh"] = hdr("volScalarField", "p_rgh", "0/air") + """
dimensions      [1 -1 -2 0 0 0 0];
internalField   uniform 100000;
boundaryField
{
    ground       { type fixedFluxPressure; value uniform 100000; }
    open         { type fixedFluxPressure; value uniform 100000; }
    air_to_board { type fixedFluxPressure; value uniform 100000; }
}
"""
    f["p"] = hdr("volScalarField", "p", "0/air") + """
dimensions      [1 -1 -2 0 0 0 0];
internalField   uniform 100000;
boundaryField   { ".*" { type calculated; value uniform 100000; } }
"""
    f["alphat"] = hdr("volScalarField", "alphat", "0/air") + """
dimensions      [1 -1 -1 0 0 0 0];
internalField   uniform 0;
boundaryField
{
    ground       { type fixedValue; value uniform 0; }
    air_to_board { type fixedValue; value uniform 0; }
    open         { type calculated; value uniform 0; }
}
"""
    return f


def field0_board():
    return {"T": hdr("volScalarField", "T", "0/board") + f"""
dimensions      [0 0 0 1 0 0 0];
internalField   uniform {T_AMB};
boundaryField
{{
    board_to_air
    {{
        type            compressible::turbulentTemperatureCoupledBaffleMixed;
        Tnbr            T;
        kappaMethod     solidThermo;
        value           uniform {T_AMB};
    }}
    ".*" {{ type zeroGradient; }}
}}
"""}


def field0_min():
    """minimal time-0 fields so splitMeshRegions can map them"""
    return {
        "T": hdr("volScalarField", "T") + f"dimensions [0 0 0 1 0 0 0];\ninternalField uniform {T_AMB};\nboundaryField {{ \".*\" {{ type calculated; value $internalField; }} }}\n",
        "U": hdr("volVectorField", "U") + "dimensions [0 1 -1 0 0 0 0];\ninternalField uniform (0 0 0);\nboundaryField { \".*\" { type calculated; value $internalField; } }\n",
        "p": hdr("volScalarField", "p") + "dimensions [1 -1 -2 0 0 0 0];\ninternalField uniform 100000;\nboundaryField { \".*\" { type calculated; value $internalField; } }\n",
        "p_rgh": hdr("volScalarField", "p_rgh") + "dimensions [1 -1 -2 0 0 0 0];\ninternalField uniform 100000;\nboundaryField { \".*\" { type calculated; value $internalField; } }\n",
        "alphat": hdr("volScalarField", "alphat") + "dimensions [1 -1 -1 0 0 0 0];\ninternalField uniform 0;\nboundaryField { \".*\" { type calculated; value $internalField; } }\n",
    }


def comp_boxes():
    geom = json.load(open(GEOM))
    out = []
    for fp in geom["footprints"]:
        ref = fp["ref"]
        if ref not in POWER:
            continue
        xs, ys = [], []
        for p in fp["pads"]:
            if p["size"]:
                xs += [p["at"][0] - p["size"][0] / 2, p["at"][0] + p["size"][0] / 2]
                ys += [p["at"][1] - p["size"][1] / 2, p["at"][1] + p["size"][1] / 2]
        x0, x1 = (min(xs) - BX0) / 1000.0, (max(xs) - BX0) / 1000.0
        y0, y1 = (min(ys) - BY0) / 1000.0, (max(ys) - BY0) / 1000.0
        # clip to board cell centres
        nx = sum(1 for i in range(NX[1]) if x0 < (i + 0.5) * CX < x1)
        ny = sum(1 for j in range(NY[1]) if y0 < (j + 0.5) * CY < y1)
        nx, ny = max(nx, 1), max(ny, 1)
        out.append((ref, x0, x1, y0, y1, nx * ny))
    return out


def board_toposet(comps):
    s = hdr("dictionary", "topoSetDict", "system/board") + "\nactions\n(\n"
    for ref, x0, x1, y0, y1, n in comps:
        s += (f"    {{ name src_{ref}; type cellZoneSet; action new; source setToCellZone; set src_{ref}Set; }}\n"
              f"    {{ name src_{ref}Set; type cellSet; action new; source boxToCell;\n"
              f"      box ({x0:.5f} {y0:.5f} -0.00085) ({x1:.5f} {y1:.5f} -1e-06); }}\n")
    # fix ordering: cellSet must exist before setToCellZone -> re-emit properly
    s = hdr("dictionary", "topoSetDict", "system/board") + "\nactions\n(\n"
    for ref, x0, x1, y0, y1, n in comps:
        s += (f"    {{ name src_{ref}Set; type cellSet; action new; source boxToCell;\n"
              f"      box ({x0:.5f} {y0:.5f} -0.00085) ({x1:.5f} {y1:.5f} -1e-06); }}\n")
    for ref, x0, x1, y0, y1, n in comps:
        s += f"    {{ name src_{ref}; type cellZoneSet; action new; source setToCellZone; set src_{ref}Set; }}\n"
    return s + ");\n"


def fvoptions(comps):
    s = hdr("dictionary", "fvOptions", "constant/board") + "\n"
    tot = 0.0
    for ref, x0, x1, y0, y1, n in comps:
        P = POWER[ref]
        vol = n * VCELL
        su = P / (vol * SOURCE_DIV)          # per-cell-volumetric source for the energy equation
        tot += P
        s += f"""
src_{ref}
{{
    type            scalarSemiImplicitSource;
    active          true;
    selectionMode   cellZone;
    cellZone        src_{ref};
    volumeMode      absolute;
    injectionRateSuSp
    {{
        {SOURCE_FIELD}   ( {su:.6g} 0 );
    }}
}}
"""
    print(f"sources: {len(comps)} zones, total {tot:.2f} W, field {SOURCE_FIELD}, cells {[c[5] for c in comps]}")
    return s


def main():
    comps = comp_boxes()
    w("system/controlDict", compile_dict())
    w("system/blockMeshDict", blockmesh_dict())
    w("system/topoSetDict", toposet_global())
    w("system/fvSchemes", fvschemes())
    w("system/fvSchemes.air", fvschemes())
    w("system/fvSchemes.board", fvschemes())
    w("system/air/fvSchemes", fvschemes())
    w("system/board/fvSchemes", fvschemes())
    w("system/air/fvSolution", air_fvsolution())
    w("system/board/fvSolution", board_fvsolution())
    w("system/fvSolution", air_fvsolution())
    w("constant/regionProperties", region_props())
    w("constant/g", g_file())
    w("constant/air/thermophysicalProperties", air_thermo())
    w("constant/air/turbulenceProperties", hdr("dictionary", "turbulenceProperties", "constant/air") + "simulationType laminar;\n")
    w("constant/board/thermophysicalProperties", board_thermo())
    for k, v in field0_air().items():
        w(f"0.air/{k}", v)
    for k, v in field0_board().items():
        w(f"0.board/{k}", v)
    for k, v in field0_min().items():
        w(f"0/{k}", v)
    w("system/board/topoSetDict", board_toposet(comps))
    w("constant/board_fvOptions", fvoptions(comps))
    print("case written to", CASE)
    print("board cell size (mm):", round(CX * 1e3, 3), round(CY * 1e3, 3), round(CZ * 1e3, 3), "Vcell", VCELL)


if __name__ == "__main__":
    main()
