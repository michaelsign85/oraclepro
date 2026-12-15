"""Rebuild the selected two regressors, verify the frozen trial and export for demo."""
import hashlib
from pathlib import Path
import numpy as np
import xgboost as xgb

from gold_shadow_models import dataset
from gold_edge_study import DATA


def samples(task, months, costs):
    data = [item for m in months for c in costs for item in dataset(m,'neutral',c)[1][task]]
    seq, state, y, _ = map(np.asarray, zip(*data))
    return np.column_stack((seq.reshape(len(seq),-1),state)), y


if __name__ == '__main__':
    from modules.gold_xgb import Trees
    baseline = Path(__file__).with_name('xgb-20261215')
    dest = DATA/'xgb-demo-20261215'
    dest.mkdir(exist_ok=True)
    for task in ('entry','exit'):
        X, y = samples(task, ['aug','sep'], ['stress'])
        reg = xgb.XGBRegressor(n_estimators=60,max_depth=2,min_child_weight=20,
                               learning_rate=.04,random_state=731,n_jobs=1)
        reg.fit(X,y)
        file = dest/f'{task}.json'
        reg.save_model(file)
        if file.read_bytes() != (baseline/file.name).read_bytes():
            raise RuntimeError('Rebuilt model differs from the reviewed trial')
        check, _ = samples(task,['oct','nov','dec'],['base','stress'])
        check = np.vstack([X,check])
        expected = reg.predict(check)
        trees = Trees(file,task)
        actual = np.asarray([trees.score(row) for row in check])
        np.testing.assert_array_equal(actual,expected)
        print(task,len(X),'training,',len(check),'verified',hashlib.sha256(file.read_bytes()).hexdigest())
