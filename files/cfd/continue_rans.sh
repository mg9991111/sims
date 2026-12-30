#!/bin/bash
# Continue a steady room case from its last iteration:  bash continue_rans.sh CASE_DIR N_END
set -u
CASE="$1"; N="$2"
export WM_PROJECT_DIR="C:/Users/dreth/OpenFOAM/msys64/home/ofuser/OpenFOAM/OpenFOAM-v2606"
OFB="/c/Users/dreth/OpenFOAM/msys64/home/ofuser/OpenFOAM/OpenFOAM-v2606/platforms/win64MingwDPInt32Opt"
TP="/c/Users/dreth/OpenFOAM/msys64/home/ofuser/OpenFOAM/ThirdParty-v2606/platforms/win64MingwDPInt32Opt/lib"
export PATH="$OFB/bin:$OFB/lib:$OFB/lib/mpi:$OFB/lib/dummy:$TP:$PATH"
export FOAM_SIGFPE=1 WM_PROJECT=OpenFOAM WM_PROJECT_VERSION=v2606
MPI="/c/Program Files/Microsoft MPI/Bin/mpiexec.exe"
cd "$CASE" || exit 1
sed -i "s/endTime [0-9]*;/endTime $N;/" system/controlDict
NP=$(ls -d processor* | wc -l)
"$MPI" -n $NP -priority 1 buoyantSimpleFoam.exe -parallel >> log.run 2>&1
grep -E "^Time = |FOAM FATAL|SIMPLE solution converged" log.run | tail -2
reconstructPar.exe -latestTime > log.reconstructPar 2>&1
ls -d [0-9]* | sort -n | tail -1
