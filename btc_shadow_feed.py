"""Read only BTCUSD observations from the existing loopback bridge."""
import json, time, urllib.request

def query(method, *args):
    if method not in ('symbol_info_tick','symbol_info','copy_rates_from_pos'):
        raise ValueError(method)
    body=json.dumps(dict(method=method,args=['BTCUSD',*args])).encode()
    with urllib.request.urlopen('http://127.0.0.1:18743/mt5', body, timeout=6) as r:
        return json.load(r)['result']

def collect():
    spec=query('symbol_info')
    keys='point digits trade_tick_size trade_contract_size trade_stops_level trade_freeze_level volume_min volume_max volume_step swap_long swap_short swap_mode swap_rollover3days currency_profit'.split()
    return dict(spec={k:spec[k] for k in keys},h=query('copy_rates_from_pos',16385,0,800),
                m=query('copy_rates_from_pos',15,0,160),tick=query('symbol_info_tick'),now=int(time.time()))

if __name__=='__main__':
    print(json.dumps(collect(),allow_nan=False))
