"""Offline only. Learn to abstain and to exit on the same frozen trade paths.

Entry target = final net / initial risk. Exit target = (exit now - hold) / risk.
Never feed the realized exit, future range or subsequent stops to either model.
"""
import json

from gold_shadow_data import OUT
from gold_edge_study import WINDOWS, np, read_bars, read_bundle


def features(bars, at, period, sign, distance, cost, age=0, pnl=0):
    # Bar timestamps mark the open. Select only rows whose end is <= decision time.
    end = bars.index.searchsorted(at-period, side='right')
    window = bars.iloc[max(0,end-13):end]
    if len(window) != 13 or window.index[-1] != at-period:
        raise ValueError('Missing history at decision')
    price = window.close.to_numpy()
    span = (window.high-window.low).to_numpy()[1:]
    angle = 2*np.pi*(at % 86400)/86400
    seq = np.column_stack((sign*np.diff(price)/distance, span/distance,
                           sign*(price[1:]-window.open.to_numpy()[1:])/distance))
    state = [sign, np.sin(angle), np.cos(angle), np.log(distance), cost/distance, age/600, pnl]
    return seq, np.asarray(state)


def policy(m5, m1):
    """Re-evaluate the selected hypothesis along a fresh path with changed cooldowns."""
    import xgboost as xgb
    def load(task):
        model = xgb.Booster({'nthread':1})
        model.load_model(OUT/task/'xgboost.json')
        model.set_param({'nthread':1})
        def positive(*args):
            seq, state = features(*args)
            matrix = np.concatenate([seq.ravel(),state])[None,:]
            return model.inplace_predict(matrix)[0] > 0
        return positive
    entry, exit_ = load('entry'), load('exit')
    def allow(at, side, distance, spread):
        return entry(m5,at,300,1 if side == 'BUY' else -1,distance,spread)
    def cut(row, at, net):
        units = row['volume'] * 100
        distance = abs(row['entry'] - row['initial_sl'])
        return exit_(m1,at,60,row['sign'],distance,row['spread_at_entry']/units,
                     at-row['entry_at'],net/(distance*units))
    return allow, cut


def dataset(month, rule, cost):
    rows = json.loads((OUT/f'{month}-{rule}-{cost}.json').read_text())['trades']
    raw = read_bundle(WINDOWS[month][0])['markets']['XAUUSD']['bars']
    m1, m5 = read_bars(raw['M1']), read_bars(raw['M5'])
    entry, exit_ = [], []
    for i, row in enumerate(rows):
        units = row['volume'] * 100  # XAUUSD contract in this study
        distance = abs(row['entry']-row['initial_sl'])
        risk = distance*units
        net = row['net']
        spread = row['spread_at_entry']/units
        direction = row['sign']
        entry.append((*features(m5,row['entry_at'],300,direction,distance,spread), net/risk, i))
        obs = row.get('shadow')
        if obs is not None:
            age = obs['at']-row['entry_at']
            assert 180 <= age < 600 and obs['net'] < 0 and obs['at'] <= row['exit_at']
            sample = features(m1,obs['at'],60,direction,distance,spread,age,obs['net']/risk)
            exit_.append((*sample,(obs['net']-net)/risk,i))
    return rows, {'entry':entry,'exit':exit_}


def fit(samples, task):
    import lightgbm as lgb
    import xgboost as xgb
    import tensorflow as tf
    sequence, context, y, _ = map(np.asarray,zip(*samples))
    assert np.isfinite(y).all()
    output = OUT / task
    output.mkdir(exist_ok=True)
    # Normalize only with the training sample.
    mean = context.mean(axis=0)
    scale = np.maximum(context.std(axis=0),1e-6)
    np.savez(output/'normalization.npz',mean=mean,scale=scale)
    x = np.column_stack((sequence.reshape(len(sequence),-1),context))
    trees = {
        'LightGBM': lgb.LGBMRegressor(n_estimators=60,num_leaves=5,min_child_samples=20,
                                       learning_rate=.04,random_state=731,n_jobs=1,verbosity=-1),
        'XGBoost': xgb.XGBRegressor(n_estimators=60,max_depth=2,min_child_weight=20,
                                   learning_rate=.04,random_state=731,n_jobs=1),
    }
    for tree in trees.values():
        tree.fit(x,y)
    trees['LightGBM'].booster_.save_model(str(output/'lightgbm.txt'))
    trees['XGBoost'].save_model(output/'xgboost.json')
    tf.keras.utils.set_random_seed(731)
    seq_in = tf.keras.Input(sequence.shape[1:])
    meta_in = tf.keras.Input(context.shape[1:])
    h = tf.keras.layers.Conv1D(8,3,activation='relu')(seq_in)
    h = tf.keras.layers.GlobalAveragePooling1D()(h)
    h = tf.keras.layers.Concatenate()([h,meta_in])
    h = tf.keras.layers.Dense(8,activation='relu')(h)
    cnn = tf.keras.Model([seq_in,meta_in],tf.keras.layers.Dense(1)(h))
    cnn.compile(optimizer=tf.keras.optimizers.Adam(.003),loss='mse')
    rng = np.random.default_rng(731)
    for _ in range(20):
        shuffled = rng.permutation(len(y))
        for pos in range(0,len(y),32):
            idx = shuffled[pos:pos+32]
            cnn.train_on_batch([sequence[idx],(context[idx]-mean)/scale],y[idx])
    cnn.save(output/'cnn.keras')

    def predict(records):
        seq, state, _, indices = map(np.asarray,zip(*records))
        matrix = np.column_stack((seq.reshape(len(seq),-1),state))
        result = {'LightGBM': trees['LightGBM'].booster_.predict(matrix,num_threads=1),
                  'XGBoost': trees['XGBoost'].predict(matrix),
                  'CNN': cnn([seq,(state-mean)/scale], training=False).numpy().reshape(-1)}
        for scores in result.values():
            assert np.isfinite(scores).all()
        return {name:dict(zip(indices,scores)) for name,scores in result.items()}
    return predict


def compare(rows, forecasts):
    result = {}
    for name in forecasts['entry']:
        for arm in ('entry','exit','both'):
            values = []
            closed = 0
            for i,row in enumerate(rows):
                if arm != 'exit' and forecasts['entry'][name][i] <= 0:
                    continue
                if arm != 'entry' and forecasts['exit'][name].get(i,0) > 0:
                    values.append(row['shadow']['net'])
                    closed += 1
                else:
                    values.append(row['net'])
            result[f'{name}-{arm}'] = dict(count=len(values),early=closed,net=round(sum(values),2))
    return result


if __name__ == '__main__':
    training = [dataset(m,'neutral','stress')[1] for m in ('aug','sep')]
    models = {}
    for task in ('entry','exit'):
        rows = training[0][task]+training[1][task]
        print('training',task,len(rows),flush=True)
        models[task] = fit(rows,task)
    report = {}
    for month, rule in [('oct','neutral'),('nov','neutral'),('dec','neutral'),('dec','cnn')]:
        for cost in ('base','stress'):
            rows, samples = dataset(month,rule,cost)
            predictions = {task: predict(samples[task]) for task,predict in models.items()}
            result = compare(rows,predictions)
            result['reference'] = dict(count=len(rows),net=round(sum(r['net'] for r in rows),2))
            report[f'{month}-{rule}-{cost}'] = result
    (OUT/'shadow-results.json').write_text(json.dumps(report,indent=2,allow_nan=False))
