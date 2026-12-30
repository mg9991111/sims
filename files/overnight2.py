"""Overnight batch, second start (2026-12-13 01:35), after the viscous-term fix in cfd/gpu_flow.py.

Every air field is made again with the corrected solver; the fields from before the fix are in cache/old_visc_bug.
py overnight2.py           progress in logs/overnight2.log; every step's own output in logs/overnight2_steps.log
Steps run one at a time, most important first. A step is skipped when the batch would run past DEADLINE_H hours,
and a failed step does not stop the rest.
"""
import os, sys, time, subprocess

HERE = os.path.dirname(os.path.abspath(__file__)); CFD = os.path.join(HERE, 'cfd')
DEADLINE_H = 7.6
PY = [sys.executable, '-u']
R = ['office', 'classroom', 'waiting']
steps = []
add = lambda name, est, cwd, *cmd: steps.append((name, est, cwd, list(cmd)))
# 1. solver benchmarks with the corrected viscous term
add('lid-driven cavity, 64 cells', 6, CFD, *PY, 'gpu_flow.py', '--lid', '64')
add('heated cavity, 64 cells', 8, CFD, *PY, 'gpu_flow.py', '--cavity', '64')
add('lid-driven cavity, 128 cells', 22, CFD, *PY, 'gpu_flow.py', '--lid', '128')
add('heated cavity, 128 cells', 28, CFD, *PY, 'gpu_flow.py', '--cavity', '128')
# 2. ceiling-supply air, 0.1 m, and the pathogen runs on it
for r in R: add(f'air {r} ceiling supply 0.1 m', 16, CFD, *PY, 'gpu_room.py', r, 'mix', '1200', '600')
for r in R:
    add(f'effect {r} ceiling supply', 8, CFD, *PY, 'effect_batch.py', r, 'mix', '--seeds', '1,2,3')
    add(f'effect {r} ceiling supply, replay', 3, CFD, *PY, 'effect_batch.py', r, 'mix', '--seeds', '1', '--replay')
# 3. floor-supply air and its pathogen runs
for r in R: add(f'air {r} floor supply 0.1 m', 16, CFD, *PY, 'gpu_room.py', r, 'disp', '1200', '600')
for r in R: add(f'effect {r} floor supply', 8, CFD, *PY, 'effect_batch.py', r, 'disp', '--seeds', '1,2,3')
# 4. the stand-in air as a control, and the teacher as the infectious person
for r in R: add(f'effect {r} stand-in air', 6, CFD, *PY, 'effect_batch.py', r, 'mix', '--seeds', '1,2,3', '--standin')
add('effect classroom, teacher infectious', 8, CFD, *PY, 'effect_batch.py', 'classroom', 'mix', '--seeds', '1,2,3', '--teacher')
# 5. independent code: NIST FDS on the same rooms (CPU), then the same particle runs on its air
for r in ['waiting', 'office']:
    add(f'FDS air {r} ceiling supply', 45, CFD, *PY, 'fds_case.py', r, 'mix', '--run')
    add(f'effect {r} on FDS air', 6, CFD, *PY, 'effect_batch.py', r, 'mix', '_fds', '--seeds', '1,2,3')
# 6. grid refinement and spin-up length
add('air waiting ceiling supply 0.05 m', 45, CFD, *PY, 'gpu_room.py', 'waiting', 'mix', '1200', '600', '--dx', '0.05', '--tag', '_dx05', '--noseq')
add('effect waiting 0.05 m air', 5, CFD, *PY, 'effect_batch.py', 'waiting', 'mix', '_dx05', '--seeds', '1,2,3')
add('air office ceiling supply, 90 min spin-up', 55, CFD, *PY, 'gpu_room.py', 'office', 'mix', '5400', '600', '--tag', '_long', '--noseq')
add('effect office, long spin-up air', 5, CFD, *PY, 'effect_batch.py', 'office', 'mix', '_long', '--seeds', '1,2,3')
add('air office ceiling supply 0.05 m', 50, CFD, *PY, 'gpu_room.py', 'office', 'mix', '1200', '600', '--dx', '0.05', '--tag', '_dx05', '--noseq')
add('effect office 0.05 m air', 5, CFD, *PY, 'effect_batch.py', 'office', 'mix', '_dx05', '--seeds', '1,2,3')
add('FDS air classroom ceiling supply', 60, CFD, *PY, 'fds_case.py', 'classroom', 'mix', '--run')
add('effect classroom on FDS air', 8, CFD, *PY, 'effect_batch.py', 'classroom', 'mix', '_fds', '--seeds', '1,2,3')
add('air classroom ceiling supply 0.05 m', 70, CFD, *PY, 'gpu_room.py', 'classroom', 'mix', '1200', '600', '--dx', '0.05', '--tag', '_dx05', '--noseq')
add('effect classroom 0.05 m air', 6, CFD, *PY, 'effect_batch.py', 'classroom', 'mix', '_dx05', '--seeds', '1,2,3')

log = open(os.path.join(HERE, 'logs', 'overnight2.log'), 'a'); out = open(os.path.join(HERE, 'logs', 'overnight2_steps.log'), 'a')
def say(s):
    line = f"{time.strftime('%H:%M:%S')} {s}"; print(line, flush=True); log.write(line + '\n'); log.flush()
t0 = time.time(); say(f"=== overnight batch 2, {len(steps)} steps, estimated {sum(s[1] for s in steps) / 60:.1f} h, deadline {DEADLINE_H} h")
for name, est, cwd, cmd in steps:
    el = (time.time() - t0) / 3600
    if el + est / 60 > DEADLINE_H:
        say(f"SKIPPED (would pass the deadline): {name}"); continue
    say(f"start: {name} (estimate {est} min, {el:.2f} h in)")
    out.write(f"\n##### {time.strftime('%H:%M:%S')} {name}: {' '.join(cmd[2:])}\n"); out.flush()
    t1 = time.time()
    try:
        rc = subprocess.run(cmd, cwd=cwd, stdout=out, stderr=subprocess.STDOUT, timeout=2.5 * 3600).returncode
    except Exception as e:
        rc = f'{type(e).__name__}'
    say(f"  {'done' if rc == 0 else 'FAILED (' + str(rc) + ')'}: {name}, {(time.time() - t0 - (t1 - t0)) / 60:.1f} min")
say(f"=== batch finished, {(time.time() - t0) / 3600:.2f} h")
