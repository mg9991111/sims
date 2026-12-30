"""Turn a steady room case into a time-stepping one (buoyantPimpleFoam, same RNG k-epsilon model), started from the
steady case's last iteration, and time-average it.

py make_urans.py SRC_CASE DST_CASE [SETTLE_S] [AVERAGE_S]      defaults 300 s and 600 s
Why: with second-order schemes the steady solver keeps oscillating in these rooms (12-13: office with diffuser, probe
speeds varying 18% rms from iteration to iteration). The usual remedy is to step in time and average.
The mean fields UMean, TMean, nutMean and the velocity variance UPrime2Mean are written at the end; cfd/of_field.py
reads them when they exist. Time step: adjustable, Courant number at most 1, at most 0.5 s.
"""
import os, re, sys, shutil

src, dst = sys.argv[1].replace('\\', '/'), sys.argv[2].replace('\\', '/')
settle = float(sys.argv[3]) if len(sys.argv) > 3 else 300.0; avg = float(sys.argv[4]) if len(sys.argv) > 4 else 600.0
last = max((d for d in os.listdir(src) if re.fullmatch(r"\d+", d) and d != '0'), key=int)
if os.path.exists(dst): shutil.rmtree(dst)
os.makedirs(dst + '/0'); shutil.copytree(src + '/constant', dst + '/constant'); shutil.copytree(src + '/system', dst + '/system')
for f in os.listdir(f"{src}/{last}"):
    if f not in ('phi', 'uniform') and os.path.isfile(f"{src}/{last}/{f}"): shutil.copy(f"{src}/{last}/{f}", f"{dst}/0/{f}")


def edit(path, fn):
    s = open(f"{dst}/{path}").read(); s2 = fn(s); assert s2 != s, path
    open(f"{dst}/{path}", 'w', newline='\n').write(s2)


edit('system/fvSchemes', lambda s: re.sub(r"(ddtSchemes\s*\{\s*default\s+)steadyState;", r"\1Euler;", s))
tp = open(f"{dst}/constant/thermophysicalProperties").read()
if 'dpdt' not in tp: open(f"{dst}/constant/thermophysicalProperties", 'a', newline='\n').write("\ndpdt no;\n")
cd = open(f"{dst}/system/controlDict").read()
fn = cd[cd.index('functions'):]; head = cd[:cd.index('application')]
fn = fn.replace('writeControl timeStep; writeInterval 50;', 'writeControl runTime; writeInterval 2;')
fn = fn[:fn.rindex('}')] + f"""    means {{ type fieldAverage; libs (fieldFunctionObjects); writeControl writeTime; timeStart {settle:g};
            fields ( U {{ mean on; prime2Mean on; base time; }} T {{ mean on; prime2Mean off; base time; }} nut {{ mean on; prime2Mean off; base time; }} ); }}
}}
"""
open(f"{dst}/system/controlDict", 'w', newline='\n').write(head + f"""application buoyantPimpleFoam;
startFrom latestTime; startTime 0; stopAt endTime; endTime {settle + avg:g}; deltaT 0.05;
adjustTimeStep yes; maxCo 1; maxDeltaT 0.5;
writeControl adjustableRunTime; writeInterval {(settle + avg) / 3:g}; purgeWrite 0; writeFormat ascii; writePrecision 7;
writeCompression off; timeFormat general; timePrecision 8; runTimeModifiable true;
""" + fn)
fs = open(f"{dst}/system/fvSolution").read(); h = fs[:fs.index('solvers')]
open(f"{dst}/system/fvSolution", 'w', newline='\n').write(h + """solvers
{
    "rho.*" { solver PCG; preconditioner DIC; tolerance 0; relTol 0; }
    p_rgh { solver GAMG; smoother GaussSeidel; tolerance 1e-8; relTol 0.01; }
    p_rghFinal { $p_rgh; relTol 0; }
    "(U|h|k|epsilon)" { solver PBiCGStab; preconditioner DILU; tolerance 1e-7; relTol 0.1; }
    "(U|h|k|epsilon)Final" { $U; relTol 0; }
}
PIMPLE { momentumPredictor yes; nOuterCorrectors 1; nCorrectors 2; nNonOrthogonalCorrectors 0; }
relaxationFactors { equations { ".*" 1; } }
""")
print(f"time-stepping case written: {dst}, from {src} at iteration {last}; {settle:g} s to settle, then {avg:g} s averaged")
