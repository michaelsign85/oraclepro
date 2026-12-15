"""Public BTCUSDT perpetual funding, used as lagged context only, never a spot charge."""
import csv
from hashlib import sha256
from io import BytesIO, TextIOWrapper
import math
from pathlib import Path
from zipfile import ZipFile

import pandas as pd
import requests

from . import public_data as spot

ORIGIN = 'https://data.binance.vision/data/futures/um/monthly/fundingRate/BTCUSDT/'
LAG = pd.Timedelta(hours=24)
MAX_AGE = pd.Timedelta(hours=12)


def decode(raw, month, expected):
    start = spot.month_start(month)
    lower, upper = spot.epoch(start)*1000, spot.epoch(spot.next_month(start))*1000
    if len(raw) > 200000 or sha256(raw).hexdigest() != expected:
        raise ValueError(f'Funding integrity error: {month}')
    values = {}
    with ZipFile(BytesIO(raw)) as z:
        members = z.infolist()
        if (len(members) != 1 or members[0].filename != f'BTCUSDT-fundingRate-{month}.csv'
                or members[0].file_size > 200000 or members[0].flag_bits & 1):
            raise ValueError('Unexpected funding archive')
        with z.open(members[0]) as binary, TextIOWrapper(binary,encoding='ascii') as text:
            rows = csv.reader(text)
            if next(rows, None) != ['calc_time','funding_interval_hours','last_funding_rate']:
                raise ValueError('Unknown funding schema')
            for stamp, hours, rate in rows:
                ts, duration, number = int(stamp), int(hours), float(rate)
                if ts in values or not lower <= ts < upper or not 0 < duration <= 24 or not math.isfinite(number):
                    raise ValueError(f'Invalid funding event: {month}')
                values[ts] = number * 8 / duration * 10000  # basis points per 8 hours
    if not values:
        raise ValueError('Empty funding archive')
    return sorted(values.items())


def fetch(session, name):
    with session.get(ORIGIN + name, stream=True, timeout=(5,20), allow_redirects=False) as response:
        if response.status_code != 200:
            raise ValueError(f'{name}: HTTP {response.status_code}')
        raw = bytearray()
        for part in response.iter_content(32768):
            raw.extend(part)
            if len(raw) > (512 if name.endswith('.CHECKSUM') else 200000):
                raise ValueError('Oversize funding response')
        return bytes(raw)


def load(cache, start, end, *, download=False):
    directory = Path(cache)
    if download:
        directory.mkdir(parents=True, exist_ok=True)
    manifest, events = [], []
    with requests.Session() as session:
        session.trust_env = False
        for month in spot.months(start, end):
            name = f'BTCUSDT-fundingRate-{month}.zip'
            archive = directory / name
            sidecar = directory / (name + '.CHECKSUM')
            cached = archive.is_file() and sidecar.is_file()
            if cached:
                if archive.stat().st_size > 200000 or sidecar.stat().st_size > 512:
                    raise ValueError('Oversize funding cache')
                raw, checksum = archive.read_bytes(), sidecar.read_bytes()
            elif download:
                checksum, raw = fetch(session,sidecar.name), fetch(session,name)
            else:
                raise ValueError(f'Missing public funding archive: {month}')
            fields = checksum.decode('ascii').split()
            if len(fields) != 2 or fields[1].lstrip('*') != name:
                raise ValueError('Funding checksum target mismatch')
            rows = decode(raw, month, fields[0].lower())
            if not cached:
                for path, body in ((archive,raw),(sidecar,checksum)):
                    temp = path.with_name(path.name+'.part')
                    temp.write_bytes(body)
                    temp.replace(path)
            manifest.append(dict(month=month, sha256=fields[0].lower(), events=len(rows)))
            events.extend(rows)
    result = pd.Series([v for _,v in events], index=pd.to_datetime([t for t,_ in events],unit='ms',utc=True))
    return result, manifest


def align(rates, entries):
    if not rates.index.is_monotonic_increasing or not rates.index.is_unique:
        raise ValueError('Funding events must be sorted and unique')
    # Observation is one hour before entry. calc_time is not an archive publication timestamp.
    known = entries - pd.Timedelta(hours=1) - LAG
    previous = rates.reindex(known, method='ffill', tolerance=MAX_AGE)
    prior = rates.reindex(known-pd.Timedelta(hours=24), method='ffill', tolerance=MAX_AGE)
    return pd.DataFrame({'funding':previous.to_numpy(), 'funding_change':previous.to_numpy()-prior.to_numpy()},index=entries)
