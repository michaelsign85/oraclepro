"""Rebuild the policy paths after the closed-bar fixes. No broker access."""
from concurrent.futures import ProcessPoolExecutor, as_completed
import sys
from gold_edge_study import DATA, run


OUT = DATA / 'ouro-ajustes-20261215'


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    # Neural model trained through November. Never apply to earlier history.
    cases = [('aug','neutral'), ('sep','neutral'), ('dec','cnn'),
             ('oct','neutral'), ('nov','neutral'), ('dec','neutral')]
    if sys.argv[1:] == ['--verify-xgb']:
        cases = [('dec','cnn-xgb'), ('dec','xgb'), ('oct','xgb'), ('nov','xgb')]
    elif sys.argv[1:] == ['--extra']:
        cases = [('extra','neutral'),('extra','xgb')]
    elif sys.argv[1:] == ['--continuous']:
        cases = [('continuous','xgb')]
    elif sys.argv[1:]:
        raise SystemExit("Use --extra, --continuous, --verify-xgb or no option")
    with ProcessPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(run, month, rule, cost, shadow_dir=OUT)
                for month, rule in cases
                for cost in ('base','stress')]
        for job in as_completed(jobs):
            print(*job.result(),flush=True)
