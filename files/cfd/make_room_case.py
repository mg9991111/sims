"""Write an OpenFOAM v2606 buoyantSimpleFoam case for one of the three study rooms.

py make_room_case.py ROOM VENT [CASE_DIR]      ROOM: office | classroom | waiting      VENT: mix | disp
Generalised from park2025_illuminate_rerun/make_case.py (the October classroom case).

Room, seats and air-change rate come from scenarios.py (office 6 x 10 x 2.7 m, 2 ACH; classroom 9 x 7 x 2.7, 3 ACH;
waiting room 5 x 8 x 2.7, 2 ACH). Mesh 0.1 m cubes.
People: a 0.4 x 0.4 m column of cells per person releasing 39.6 W (the convective 40% of 99 W; the other 60% goes
to the room surfaces as a uniform flux). Seated column 1.2 m tall, standing 1.75 m. Office: 8 seated. Classroom: 24
seated and the teacher standing at the middle of the teaching zone. Waiting room: receptionist seated at the desk
and four visitors seated (seats 1, 3, 5 on the west wall and 2 on the east wall: ASSUMED typical occupancy).
Ventilation (ASSUMED, two variants):
  mix   supply through a 0.6 x 0.6 m ceiling opening blowing straight down at a quarter of the room's length,
        return through a 0.6 x 0.6 m ceiling opening at three quarters
  disp  supply through a 0.3 m high strip at floor level along the far short wall, return at the ceiling centre
Supply air 18 C. The envelope loss is set so the room settles near 24.4 C (see LOSS below).
"""
import os, sys, shutil
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scenarios import SCENARIOS

ROOM, VENT = sys.argv[1], sys.argv[2]
CASE = sys.argv[3] if len(sys.argv) > 3 else f"C:/Users/dreth/OpenFOAM_cases/abm_{ROOM}_{VENT}"
TUT = r"C:/Users/dreth/OpenFOAM/msys64/home/ofuser/OpenFOAM/OpenFOAM-v2606/tutorials/heatTransfer/buoyantSimpleFoam/comfortHotRoom"
S = SCENARIOS[{'office': 'office_4L_T60', 'classroom': 'classroom_4L_T60', 'waiting': 'waiting_2L_T60'}[ROOM]]
LX, LY, LZ, DX = S['LX'], S['LY'], S['LZ'], 0.1
nx, ny, nz = round(LX / DX), round(LY / DX), round(LZ / DX)
NPROC = int(os.environ.get('NPROC', 12))        # 12-14 timing test (bench_ranks.sh): 12 processes are 19% faster per step than 6; 14 are slower
seated = [(s['x'], s['y']) for s in S['seats']]; standing = []
if ROOM == 'classroom':
    x0, x1, y0, y1 = S['teacher_zone']; standing = [((x0 + x1) / 2, (y0 + y1) / 2)]
if ROOM == 'waiting':
    seated = [seated[i] for i in (0, 2, 4, 7)] + [(S['desk']['x'], S['desk']['y'])]
N = len(seated) + len(standing)
QCONV = 99 * 0.40
VOL = LX * LY * LZ; Q = S['vent_ach'] * VOL / 3600.0                       # m3/s
AREA = 2 * (LX * LY + LX * LZ + LY * LZ)
LOSS = max(0.0, N * 99 - 1.18 * Q * 1005 * (297.5 - 291.15))               # W through the envelope
QSURF = (N * 99 * 0.60 - LOSS) / AREA
e = 1e-3
if VENT in ('mix', 'diff'):
    A_in = 0.36; cx, cy = round(LX / 2, 1), round(LY / 4, 1)
    inlet_box = f"({cx - 0.3} {cy - 0.3} {LZ - e})({cx + 0.3} {cy + 0.3} {LZ + e})"; U_in = f"(0 0 {-Q / A_in:.5f})"
    ox, oy = round(LX / 2, 1), round(3 * LY / 4, 1)
else:
    A_in = LX * 0.3
    inlet_box = f"(0 {LY - e} 0)({LX} {LY + e} 0.3)"; U_in = f"(0 {-Q / A_in:.5f} 0)"
    ox, oy = round(LX / 2, 1), round(LY / 2, 1)
outlet_box = f"({ox - 0.3} {oy - 0.3} {LZ - e})({ox + 0.3} {oy + 0.3} {LZ + e})"


def hdr(cls, obj, loc=""):
    l = f'location "{loc}"; ' if loc else ""
    return f"FoamFile\n{{\n    version 2.0; format ascii; class {cls}; {l}object {obj};\n}}\n"


def W(p, s):
    with open(f"{CASE}/{p}", "w", newline="\n") as fh:
        fh.write(s)


if os.path.exists(CASE):
    shutil.rmtree(CASE)
for d in ("0", "constant", "system"):
    os.makedirs(f"{CASE}/{d}")
for f in ("constant/thermophysicalProperties", "constant/g", "system/fvSchemes"):
    shutil.copy(f"{TUT}/{f}", f"{CASE}/{f}")
tp = open(f"{CASE}/constant/thermophysicalProperties").read()
for a, b in [("rho0            1;", "rho0            1.18;"), ("T0              300;", "T0              298;"),
             ("beta            3e-03;", "beta            3.36e-03;"), ("Cp              1040;", "Cp              1005;"),
             ("mu              1e-05;", "mu              1.85e-05;")]:
    assert a in tp, a
    tp = tp.replace(a, b)
W("constant/thermophysicalProperties", tp)
if os.environ.get('SCHEME', 'linearUpwind') == 'linearUpwind':       # second order for velocity and enthalpy (12-13); SCHEME=upwind = the tutorial's first order
    fs = open(f"{CASE}/system/fvSchemes").read()
    for a, b in [("div(phi,U)      bounded Gauss upwind;", "div(phi,U)      bounded Gauss linearUpwind grad(U);"),
                 ("div(phi,h)      bounded Gauss upwind;", "div(phi,h)      bounded Gauss linearUpwind grad(h);")]:
        assert a in fs, a
        fs = fs.replace(a, b)
    W("system/fvSchemes", fs)
W("constant/turbulenceProperties", hdr("dictionary", "turbulenceProperties") +
  # 2026-12-13: RNG k-epsilon is the default from now on (Misha: use OpenFOAM, as the field does; RNG k-epsilon is
  # the usual indoor-air model). TURB=kEpsilon gives the 12-12 first-stage set-up.
  "simulationType RAS;\nRAS { model %s; turbulence on; printCoeffs on; }\n" % os.environ.get('TURB', 'RNGkEpsilon'))
W("system/blockMeshDict", hdr("dictionary", "blockMeshDict") + f"""scale 1;
vertices ((0 0 0) ({LX} 0 0) ({LX} {LY} 0) (0 {LY} 0) (0 0 {LZ}) ({LX} 0 {LZ}) ({LX} {LY} {LZ}) (0 {LY} {LZ}));
blocks (hex (0 1 2 3 4 5 6 7) ({nx} {ny} {nz}) simpleGrading (1 1 1));
defaultPatch {{ name walls; type wall; }}
boundary ();
""")
col = lambda pts, h: " ".join(f"({x - 0.2:.3f} {y - 0.2:.3f} 0)({x + 0.2:.3f} {y + 0.2:.3f} {h})" for x, y in pts)
acts = f"""    {{ name inlet;  type faceSet; action new; source boxToFace; box {inlet_box}; }}
    {{ name outlet; type faceSet; action new; source boxToFace; box {outlet_box}; }}
    {{ name seatedSet; type cellSet; action new; source boxToCell; boxes ({col(seated, 1.2)}); }}
    {{ name seated; type cellZoneSet; action new; source setToCellZone; set seatedSet; }}
"""
opts = f"seatedHeat {{ type scalarSemiImplicitSource; active true; selectionMode cellZone; cellZone seated; volumeMode absolute; sources {{ h ({len(seated) * QCONV} 0); }} }}\n"
if standing:
    acts += f"""    {{ name standingSet; type cellSet; action new; source boxToCell; boxes ({col(standing, 1.75)}); }}
    {{ name standing; type cellZoneSet; action new; source setToCellZone; set standingSet; }}
"""
    opts += f"standingHeat {{ type scalarSemiImplicitSource; active true; selectionMode cellZone; cellZone standing; volumeMode absolute; sources {{ h ({len(standing) * QCONV} 0); }} }}\n"
if VENT == 'diff':
    # Four-way ceiling diffuser by the momentum method (Srebric and Chen 2002): the 0.6 m opening carries the real air
    # flow, and momentum sources in the cells under its four edges give each quarter of the flow the momentum of a
    # horizontal discharge at DIFF_V m/s. 3 m/s is a normal neck velocity for a 600 mm diffuser at these flows
    # (Titus TMSA 24 x 24, 6 in neck: 78 cfm at 400 fpm to 314 cfm at 1600 fpm; our rooms need 127 to 300 cfm).
    VD = float(os.environ.get('DIFF_V', 3.0)); F = 1.18 * Q / 4 * VD; z0 = LZ - DX
    for nm, (bx0, by0, bx1, by1), (fx, fy) in (('N', (cx - 0.2, cy + 0.1, cx + 0.2, cy + 0.3), (0, F)), ('S', (cx - 0.2, cy - 0.3, cx + 0.2, cy - 0.1), (0, -F)),
                                               ('E', (cx + 0.1, cy - 0.2, cx + 0.3, cy + 0.2), (F, 0)), ('W', (cx - 0.3, cy - 0.2, cx - 0.1, cy + 0.2), (-F, 0))):
        acts += f"""    {{ name diff{nm}Set; type cellSet; action new; source boxToCell; box ({bx0:.3f} {by0:.3f} {z0:.3f})({bx1:.3f} {by1:.3f} {LZ}); }}
    {{ name diff{nm}; type cellZoneSet; action new; source setToCellZone; set diff{nm}Set; }}
"""
        opts += f"diff{nm}Push {{ type vectorSemiImplicitSource; active true; selectionMode cellZone; cellZone diff{nm}; volumeMode absolute; sources {{ U (({fx:.5f} {fy:.5f} 0) 0); }} }}\n"
W("system/topoSetDict", hdr("dictionary", "topoSetDict") + f"actions\n(\n{acts});\n")
W("system/createPatchDict", hdr("dictionary", "createPatchDict") + """pointSync false; writeCyclicMatch false;
patches
(
    { name inlet;  patchInfo { type patch; } constructFrom set; set inlet; }
    { name outlet; patchInfo { type patch; } constructFrom set; set outlet; }
);
""")
W("system/decomposeParDict", hdr("dictionary", "decomposeParDict") + f"numberOfSubdomains {NPROC};\nmethod scotch;\n")
W("system/fvOptions", hdr("dictionary", "fvOptions") + opts + "limitT { type limitTemperature; active yes; selectionMode all; min 280; max 315; }\n")
pts = [(LX / 2, LY / 2), (LX / 4, LY / 4), (3 * LX / 4, 3 * LY / 4), seated[0]]
plist = " ".join(f"({x:.2f} {y:.2f} {z:.2f})" for z in [0.1, 0.5, 1.0, 1.5, 2.0, 2.5] for x, y in pts)
W("system/controlDict", hdr("dictionary", "controlDict") + f"""application buoyantSimpleFoam;
startFrom latestTime; startTime 0; stopAt endTime; endTime {os.environ.get('NITER', 3000)}; deltaT 1;
writeControl timeStep; writeInterval 500; purgeWrite 2; writeFormat ascii; writePrecision 7;
writeCompression off; timeFormat general; timePrecision 6; runTimeModifiable true;
functions
{{
    probes {{ type probes; libs (sampling); writeControl timeStep; writeInterval 50; fields (U T); probeLocations ({plist}); }}
    roomAvg {{ type volFieldValue; libs (fieldFunctionObjects); writeControl timeStep; writeInterval 50; writeFields false; regionType all; operation volAverage; fields (T k); }}
}}
""")
W("system/fvSolution", hdr("dictionary", "fvSolution") + """solvers
{
    p_rgh { solver GAMG; smoother GaussSeidel; tolerance 1e-8; relTol 0.01; }
    "(U|h|k|epsilon)" { solver PBiCGStab; preconditioner DILU; tolerance 1e-7; relTol 0.1; }
}
SIMPLE { momentumPredictor false; nNonOrthogonalCorrectors 0;
         residualControl { p_rgh 1e-5; U 1e-5; h 1e-6; "(k|epsilon)" 1e-5; } }
relaxationFactors { fields { p_rgh 0.7; } equations { U 0.3; h HRELAX; "(k|epsilon)" 0.5; } }
""".replace('HRELAX', os.environ.get('HRELAX', '0.3')))


def field(cls, name, dims, internal, walls, inlet, outlet):
    W(f"0/{name}", hdr(cls, name, "0") + f"dimensions {dims};\ninternalField {internal};\nboundaryField\n{{\n"
      f"    walls {{ {walls} }}\n    inlet {{ {inlet} }}\n    outlet {{ {outlet} }}\n}}\n")


field("volVectorField", "U", "[0 1 -1 0 0 0 0]", "uniform (0 0 0)", "type noSlip;",
      f"type fixedValue; value uniform {U_in};", "type pressureInletOutletVelocity; value uniform (0 0 0);")
field("volScalarField", "T", "[0 0 0 1 0 0 0]", "uniform 297.5",
      f"type externalWallHeatFluxTemperature; mode flux; q uniform {QSURF:.4f}; kappaMethod fluidThermo; value uniform 297.5;",
      "type fixedValue; value uniform 291.15;", "type inletOutlet; inletValue uniform 298; value uniform 298;")
field("volScalarField", "p_rgh", "[1 -1 -2 0 0 0 0]", "uniform 0", "type fixedFluxPressure; value uniform 0;",
      "type fixedFluxPressure; value uniform 0;", "type prghPressure; p uniform 0; value uniform 0;")
field("volScalarField", "p", "[1 -1 -2 0 0 0 0]", "uniform 0", "type calculated; value uniform 0;",
      "type calculated; value uniform 0;", "type calculated; value uniform 0;")
field("volScalarField", "k", "[0 2 -2 0 0 0 0]", "uniform 1e-4", "type kqRWallFunction; value uniform 1e-4;",
      "type turbulentIntensityKineticEnergyInlet; intensity 0.05; value uniform 1e-4;",
      "type inletOutlet; inletValue uniform 1e-4; value uniform 1e-4;")
field("volScalarField", "epsilon", "[0 2 -3 0 0 0 0]", "uniform 1e-5", "type epsilonWallFunction; value uniform 1e-5;",
      "type turbulentMixingLengthDissipationRateInlet; mixingLength 0.02; value uniform 1e-5;",
      "type inletOutlet; inletValue uniform 1e-5; value uniform 1e-5;")
field("volScalarField", "nut", "[0 2 -1 0 0 0 0]", "uniform 0", "type nutkWallFunction; value uniform 0;",
      "type calculated; value uniform 0;", "type calculated; value uniform 0;")
field("volScalarField", "alphat", "[1 -1 -1 0 0 0 0]", "uniform 0",
      "type compressible::alphatJayatillekeWallFunction; Prt 0.85; value uniform 0;",
      "type calculated; value uniform 0;", "type calculated; value uniform 0;")
print(f"case written: {CASE}  mesh {nx}x{ny}x{nz} = {nx * ny * nz} cells; {N} people ({len(seated)} seated, {len(standing)} standing); "
      f"{S['vent_ach']} ACH = {Q * 1000:.0f} L/s, supply {U_in} m/s over {A_in:.2f} m2; envelope loss {LOSS:.0f} W, surface flux {QSURF:.3f} W/m2")
