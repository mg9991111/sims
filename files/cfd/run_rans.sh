#!/bin/bash
# Mesh, decompose and run one steady room case with the native Windows OpenFOAM v2606 build, from Git Bash.
#   bash run_rans.sh CASE_DIR [N]      one turbulence model throughout (set in constant/turbulenceProperties), N iterations
# Six MS-MPI processes at below-normal priority. Logs stay in the case folder. (run_case.sh is the two-stage 12-12 script.)
set -u
CASE="$1"; N="${2:-4000}"
export WM_PROJECT_DIR="C:/Users/dreth/OpenFOAM/msys64/home/ofuser/OpenFOAM/OpenFOAM-v2606"
OFB="/c/Users/dreth/OpenFOAM/msys64/home/ofuser/OpenFOAM/OpenFOAM-v2606/platforms/win64MingwDPInt32Opt"
TP="/c/Users/dreth/OpenFOAM/msys64/home/ofuser/OpenFOAM/ThirdParty-v2606/platforms/win64MingwDPInt32Opt/lib"
export PATH="$OFB/bin:$OFB/lib:$OFB/lib/mpi:$OFB/lib/dummy:$TP:$PATH"
export FOAM_SIGFPE=1 WM_PROJECT=OpenFOAM WM_PROJECT_VERSION=v2606
MPI="/c/Program Files/Microsoft MPI/Bin/mpiexec.exe"
cd "$CASE" || exit 1
blockMesh.exe > log.blockMesh 2>&1 || { echo "blockMesh failed"; tail -5 log.blockMesh; exit 1; }
topoSet.exe > log.topoSet 2>&1 || { echo "topoSet failed"; tail -5 log.topoSet; exit 1; }
createPatch.exe -overwrite > log.createPatch 2>&1 || { echo "createPatch failed"; tail -5 log.createPatch; exit 1; }
decomposePar.exe -force > log.decomposePar 2>&1 || { echo "decomposePar failed"; tail -5 log.decomposePar; exit 1; }
sed -i "s/endTime [0-9]*;/endTime $N;/" system/controlDict
NP=$(ls -d processor* | wc -l)      # as many processes as the case was decomposed into (make_room_case.py, default 12)
"$MPI" -n $NP -priority 1 buoyantSimpleFoam.exe -parallel > log.run 2>&1
grep -E "^Time = |ExecutionTime|FOAM FATAL|SIMPLE solution converged" log.run | tail -3
reconstructPar.exe -latestTime > log.reconstructPar 2>&1
ls -d [0-9]* | sort -n | tail -1
