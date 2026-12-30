#!/bin/bash
# Run a time-stepping room case written by make_urans.py:  bash run_urans.sh CASE_DIR
# Six MS-MPI processes at below-normal priority; log.run in the case folder.
set -u
CASE="$1"
export WM_PROJECT_DIR="C:/Users/dreth/OpenFOAM/msys64/home/ofuser/OpenFOAM/OpenFOAM-v2606"
OFB="/c/Users/dreth/OpenFOAM/msys64/home/ofuser/OpenFOAM/OpenFOAM-v2606/platforms/win64MingwDPInt32Opt"
TP="/c/Users/dreth/OpenFOAM/msys64/home/ofuser/OpenFOAM/ThirdParty-v2606/platforms/win64MingwDPInt32Opt/lib"
export PATH="$OFB/bin:$OFB/lib:$OFB/lib/mpi:$OFB/lib/dummy:$TP:$PATH"
export FOAM_SIGFPE=1 WM_PROJECT=OpenFOAM WM_PROJECT_VERSION=v2606
MPI="/c/Program Files/Microsoft MPI/Bin/mpiexec.exe"
cd "$CASE" || exit 1
sed -i "s/numberOfSubdomains [0-9]*;/numberOfSubdomains ${NPROC:-12};/" system/decomposeParDict     # 12 is fastest here (bench_ranks.sh, 12-14)
rm -rf processor*
decomposePar.exe -force > log.decomposePar 2>&1 || { echo "decomposePar failed"; tail -5 log.decomposePar; exit 1; }
NP=$(ls -d processor* | wc -l)
"$MPI" -n $NP -priority 1 buoyantPimpleFoam.exe -parallel > log.run 2>&1
grep -E "^Time = |FOAM FATAL|^End" log.run | tail -2
reconstructPar.exe -latestTime > log.reconstructPar 2>&1
ls -d [0-9]* | sort -n | tail -1
