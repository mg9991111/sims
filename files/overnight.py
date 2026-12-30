"""Overnight batch of 2026-12-12/13: solver benchmarks, more air fields, the pathogen runs. One job at a time.

py overnight.py            progress in logs/overnight.log; every step's own output in logs/overnight_steps.log
Each step is (name, estimated minutes, working folder, command). A step is skipped when the batch would run past
DEADLINE_H hours, and a failed step does not stop the rest.
"""
import os, sys, time, subprocess

HERE = os.path.dirname(os.path.abspath(__file__)); CFD = os.path.join(HERE, 'cfd')
DEADLINE_H = 8.6
PY = [sys.executable, '-u']
R = ['office', 'classroom', 'waiting']
steps = []
add = lambda name, est, cwd, *cmd: steps.append((name, est, cwd, list(cmd)))
# 0. exposure: the layout sweep in a smaller and a larger room (CPU, guv-calcs)
add('sweep 4 x 5 m room', 4, HERE, *PY, 'sweep.py', '--room', '4', '5')
add('sweep 12 x 15 m room', 6, HERE, *PY, 'sweep.py', '--room', '12', '15')
# 1. solver benchmarks on finer grids
add('lid-driven cavity, 128 cells', 20, CFD, *PY, 'gpu_flow.py', '--lid', '128')
add('heated cavity, 128 cells', 30, CFD, *PY, 'gpu_flow.py', '--cavity', '128')
# 2. floor-supply layout, 0.1 m
for r in R: add(f'air {r} floor supply 0.1 m', 16, CFD, *PY, 'gpu_room.py', r, 'disp', '1200', '600')
# 3. pathogen runs on the 0.1 m fields and on the stand-in
for r in R:
    add(f'effect {r} ceiling supply', 8, CFD, *PY, 'effect_batch.py', r, 'mix', '--seeds', '1,2,3')
    add(f'effect {r} ceiling supply, replay', 3, CFD, *PY, 'effect_batch.py', r, 'mix', '--seeds', '1', '--replay')
    add(f'effect {r} floor supply', 8, CFD, *PY, 'effect_batch.py', r, 'disp', '--seeds', '1,2,3')
    add(f'effect {r} stand-in air', 6, CFD, *PY, 'effect_batch.py', r, 'mix', '--seeds', '1,2,3', '--standin')
add('effect classroom, teacher infectious', 8, CFD, *PY, 'effect_batch.py', 'classroom', 'mix', '--seeds', '1,2,3', '--teacher')
# 4. is 20 min of spin-up enough? office with 90 min
add('air office ceiling supply, 90 min spin-up', 55, CFD, *PY, 'gpu_room.py', 'office', 'mix', '5400', '600', '--tag', '_long', '--noseq')
add('effect office, long spin-up air', 5, CFD, *PY, 'effect_batch.py', 'office', 'mix', '_long', '--seeds', '1,2')
# 5. grid refinement: 0.05 m cells
for r in R: add(f'air {r} ceiling supply 0.05 m', 50, CFD, *PY, 'gpu_room.py', r, 'mix', '1200', '600', '--dx', '0.05', '--tag', '_dx05', '--noseq')
for r in R: add(f'effect {r} ceiling supply 0.05 m air', 5, CFD, *PY, 'effect_batch.py', r, 'mix', '_dx05', '--seeds', '1,2')
# 6. optional if time is left
for r in ['waiting', 'office', 'classroom']:
    add(f'air {r} floor supply 0.05 m', 50, CFD, *PY, 'gpu_room.py', r, 'disp', '1200', '600', '--dx', '0.05', '--tag', '_dx05', '--noseq')
    add(f'effect {r} floor supply 0.05 m air', 5, CFD, *PY, 'effect_batch.py', r, 'disp', '_dx05', '--seeds', '1,2')

log = open(os.path.join(HERE, 'logs', 'overnight.log'), 'a'); out = open(os.path.join(HERE, 'logs', 'overnight_steps.log'), 'a')
def say(s):
    line = f"{time.strftime('%H:%M:%S')} {s}"; print(line, flush=True); log.write(line + '\n'); log.flush()
t0 = time.time(); say(f"=== overnight batch, {len(steps)} steps, estimated {sum(s[1] for s in steps) / 60:.1f} h, deadline {DEADLINE_H} h")
for name, est, cwd, cmd in steps:
    el = (time.time() - t0) / 3600
    if el + est / 60 > DEADLINE_H:
        say(f"SKIPPED (would pass the deadline): {name}"); continue
    say(f"start: {name} (estimate {est} min, {el:.2f} h in)")
    out.write(f"\n##### {time.strftime('%H:%M:%S')} {name}: {' '.join(cmd[2:])}\n"); out.flush()
    t1 = time.time()
    try:
        rc = subprocess.run(cmd, cwd=cwd, stdout=out, stderr=subprocess.STDOUT, timeout=3 * 3600).returncode
    except Exception as e:
        rc = f'{type(e).__name__}'
    say(f"  {'done' if rc == 0 else 'FAILED (' + str(rc) + ')'}: {name}, {(time.time() - t1) / 60:.1f} min")
say(f"=== batch finished, {(time.time() - t0) / 3600:.2f} h")
