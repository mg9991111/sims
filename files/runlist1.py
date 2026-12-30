"""Run list after the reviews of r3, part 1 (2026-12-13): the tracer test on every air field, then the pathogen runs
again with the corrected particle step on the air fields we already have, same days as before, so the size of the
particle fault in the r3/r4 numbers can be read off directly.

py runlist1.py     progress in logs/runlist1.log; each step's output in logs/runlist1_steps.log. One job at a time.
"""
import os, sys, time, subprocess

HERE = os.path.dirname(os.path.abspath(__file__)); CFD = os.path.join(HERE, 'cfd')
PY = [sys.executable, '-u']; R = ['office', 'classroom', 'waiting']
steps = []
add = lambda name, *cmd: steps.append((name, list(cmd)))
# A. tracer test: old and corrected step on the six base fields; corrected step on the rest and on replayed air
for r in R:
    for v in ('mix', 'disp'):
        add(f'tracer {r} {v}, old and corrected', *PY, 'tracer_test.py', r, v)
for r, tag in (('office', '_fds'), ('waiting', '_fds'), ('waiting', '_dx05'), ('office', '_long')):
    add(f'tracer {r} mix{tag}, corrected', *PY, 'tracer_test.py', r, 'mix', tag, '--faces')
for r in R: add(f'tracer {r} mix replay, corrected', *PY, 'tracer_test.py', r, 'mix', '--replay', '--faces')
# B. pathogen runs with the corrected step, same three days as the r3 tables
for r in R:
    add(f'effect {r} ceiling supply, corrected step', *PY, 'effect_batch.py', r, 'mix', '--seeds', '1,2,3', '--faces')
    add(f'effect {r} ceiling supply replay, corrected step', *PY, 'effect_batch.py', r, 'mix', '--seeds', '1', '--replay', '--faces')
for r in ('office', 'waiting'): add(f'effect {r} FDS air, corrected step', *PY, 'effect_batch.py', r, 'mix', '_fds', '--seeds', '1,2,3', '--faces')
for r in R: add(f'effect {r} floor supply, corrected step', *PY, 'effect_batch.py', r, 'disp', '--seeds', '1,2,3', '--faces')

log = open(os.path.join(HERE, 'logs', 'runlist1.log'), 'a'); out = open(os.path.join(HERE, 'logs', 'runlist1_steps.log'), 'a')
def say(s):
    line = f"{time.strftime('%H:%M:%S')} {s}"; print(line, flush=True); log.write(line + '\n'); log.flush()
t0 = time.time(); say(f"=== run list part 1, {len(steps)} steps")
for name, cmd in steps:
    say(f"start: {name}"); out.write(f"\n##### {time.strftime('%H:%M:%S')} {name}: {' '.join(cmd[2:])}\n"); out.flush(); t1 = time.time()
    try: rc = subprocess.run(cmd, cwd=CFD, stdout=out, stderr=subprocess.STDOUT, timeout=2 * 3600).returncode
    except Exception as e: rc = type(e).__name__
    say(f"  {'done' if rc == 0 else 'FAILED (' + str(rc) + ')'}: {name}, {(time.time() - t1) / 60:.1f} min")
say(f"=== finished, {(time.time() - t0) / 3600:.2f} h")
