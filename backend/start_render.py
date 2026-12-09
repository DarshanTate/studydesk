"""Run a single API and worker; exit if either process dies."""
import os, subprocess, sys, signal, time
children = []
stopping = False
def stop(*_):
    global stopping
    stopping = True
    for p in children:
        if p.poll() is None: p.terminate()
for sig in (signal.SIGTERM, signal.SIGINT): signal.signal(sig, stop)
try:
    migration = subprocess.Popen([sys.executable, '-m', 'alembic', 'upgrade', 'head'])
    children.append(migration)
    if migration.wait() or stopping: sys.exit(1)
    children.clear()
    children.append(subprocess.Popen(['arq', 'app.workers.worker.WorkerSettings']))
    children.append(subprocess.Popen([sys.executable, '-m', 'uvicorn', 'app.main:app', '--host', '0.0.0.0', '--port', os.getenv('PORT','10000'), '--workers', '1']))
    while not stopping:
        if any(p.poll() is not None for p in children): sys.exit(1)
        time.sleep(1)
finally:
    stop()
    for p in children:
        try: p.wait(timeout=8)
        except subprocess.TimeoutExpired: p.kill(); p.wait()
