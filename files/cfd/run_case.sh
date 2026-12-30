#!/bin/bash
# Mesh, decompose and run one room case with the native Windows OpenFOAM v2606 build, from Git Bash.
#   bash run_case.sh CASE_DIR [N1 N2]
# N1 iterations with kEpsilon, then on to N2 with buoyantKEpsilon (kEpsilon alone over-mixed the October classroom).
# Six MS-MPI processes at below-normal priority. Logs stay in the case folder.
set -u
CASE="$1"; N1="${2:-3000}"; N2="${3:-6000}"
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
sed -i "s/endTime [0-9]*;/endTime $N1;/" system/controlDict
"$MPI" -n 6 -priority 1 buoyantSimpleFoam.exe -parallel > log.run1 2>&1
grep -E "^Time = |ExecutionTime|FOAM FATAL" log.run1 | tail -2
sed -i 's/model kEpsilon;/model buoyantKEpsilon;/' constant/turbulenceProperties
sed -i "s/endTime $N1;/endTime $N2;/" system/controlDict
"$MPI" -n 6 -priority 1 buoyantSimpleFoam.exe -parallel > log.run2 2>&1
grep -E "^Time = |ExecutionTime|FOAM FATAL" log.run2 | tail -2
reconstructPar.exe -latestTime > log.reconstructPar 2>&1
ls -d [0-9]* | sort -n | tail -1
