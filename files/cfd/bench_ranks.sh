#!/bin/bash
# How many MPI processes, and at what priority, run a room case fastest on this laptop (i9-12900H: 6 fast cores with two
# threads each and 8 slow cores, 20 threads)? Until 2026-12-14 every run used 6 processes at below-normal priority.
#   bash bench_ranks.sh [SRC_CASE]      default: the office k-epsilon time-stepping case
# Copies the case's start fields, runs 150 fixed time steps for each setting and prints seconds per step.
set -u
SRC="${1:-C:/Users/dreth/OpenFOAM_cases/abm_office_diff_ke_urans}"; B="C:/Users/dreth/OpenFOAM_cases/bench_ranks"
export WM_PROJECT_DIR="C:/Users/dreth/OpenFOAM/msys64/home/ofuser/OpenFOAM/OpenFOAM-v2606"
OFB="/c/Users/dreth/OpenFOAM/msys64/home/ofuser/OpenFOAM/OpenFOAM-v2606/platforms/win64MingwDPInt32Opt"
TP="/c/Users/dreth/OpenFOAM/msys64/home/ofuser/OpenFOAM/ThirdParty-v2606/platforms/win64MingwDPInt32Opt/lib"
export PATH="$OFB/bin:$OFB/lib:$OFB/lib/mpi:$OFB/lib/dummy:$TP:$PATH"
export FOAM_SIGFPE=1 WM_PROJECT=OpenFOAM WM_PROJECT_VERSION=v2606
MPI="/c/Program Files/Microsoft MPI/Bin/mpiexec.exe"
rm -rf "$B"; mkdir -p "$B"; cp -r "$SRC/0" "$SRC/constant" "$SRC/system" "$B/"; cd "$B" || exit 1
sed -i -e "s/endTime [0-9.]*;/endTime 10.5;/" -e "s/adjustTimeStep yes;/adjustTimeStep no;/" -e "s/deltaT 0.05;/deltaT 0.07;/" -e "s/writeInterval [0-9.]*; purgeWrite/writeInterval 1000; purgeWrite/" system/controlDict
sed -i -e "/means {/,/^}/d" system/controlDict; echo "}" >> system/controlDict
for spec in "6 1" "6 2" "8 2" "10 2" "12 2" "14 2" "12 1" "6 2 -affinity"; do
    set -- $spec; n=$1; pr=$2; aff="${3:-}"
    sed -i "s/numberOfSubdomains [0-9]*;/numberOfSubdomains $n;/" system/decomposeParDict
    rm -rf processor*; decomposePar.exe -force > log.decomposePar 2>&1 || { echo "decomposePar failed for $n"; continue; }
    t0=$(date +%s.%N); "$MPI" -n $n -priority $pr $aff buoyantPimpleFoam.exe -parallel > log.run 2>&1; t1=$(date +%s.%N)
    steps=$(grep -c "^Time = " log.run); ex=$(grep "ExecutionTime" log.run | tail -1 | awk '{print $3}')
    echo "$n processes, priority $pr $aff: $steps steps, solver time $ex s, $(awk -v a=$ex -v s=$steps 'BEGIN{printf "%.3f", a/s}') s per step (wall $(awk -v a=$t0 -v b=$t1 'BEGIN{printf "%.0f", b-a}') s)"
done
