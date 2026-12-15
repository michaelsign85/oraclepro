"""Public spot candles only. No account, API keys, exchange SDK or order endpoint."""
from datetime import date, datetime, timezone
import csv
from hashlib import sha256
from io import BytesIO, TextIOWrapper
import json
import math
from pathlib import Path
import re
from zipfile import ZipFile

import pandas as pd

ORIGIN = 'https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1h/'
MAX_BYTES = 2_000_000
COLUMNS = ['time', 'open', 'high', 'low', 'close', 'volume']


def month_start(text):
    if not re.fullmatch(r'20\d\d-(0[1-9]|1[0-2])', text):
        raise ValueError('Expected YYYY-MM')
    return date.fromisoformat(text + '-01')


def next_month(day):
    return date(day.year + (day.month == 12), day.month % 12 + 1, 1)


def months(start, end):
    cursor, stop = month_start(start), month_start(end)
    if stop <= cursor or stop > datetime.now(timezone.utc).date().replace(day=1):
        raise ValueError('Require complete UTC months, end exclusive')
    while cursor < stop:
        yield cursor.strftime('%Y-%m')
        cursor = next_month(cursor)


def epoch(day):
    return int(datetime(day.year, day.month, 1, tzinfo=timezone.utc).timestamp())


def decode(raw, month, checksum, *, with_flow=False):
    if len(raw) > MAX_BYTES or sha256(raw).hexdigest() != checksum:
        raise ValueError(f'Checksum or size mismatch: {month}')
    first = month_start(month)
    start, stop = epoch(first), epoch(next_month(first))
    unit = 1_000_000 if first.year >= 2025 else 1_000
    rows = []
    previous = None
    with ZipFile(BytesIO(raw)) as archive:
        files = archive.infolist()
        if (len(files) != 1 or files[0].filename != f'BTCUSDT-1h-{month}.csv'
                or files[0].file_size > MAX_BYTES or files[0].flag_bits & 1):
            raise ValueError('Unexpected archive')
        with archive.open(files[0]) as member, TextIOWrapper(member, encoding='ascii', newline='') as text:
            for record in csv.reader(text):
                if len(record) != 12:
                    raise ValueError('Unexpected candle schema')
                ts = int(record[0]); t = ts // unit
                close_ts = int(record[6])
                if (ts % (3600 * unit) or not start <= t < stop or not ts < close_ts < ts + 3600*unit
                        or (previous is not None and t <= previous)):
                    raise ValueError(f'Invalid candle time in {month}')
                previous = t
                if close_ts != ts + 3600*unit - 1:
                    continue  # shortened candle: treat as a data gap, never a complete hour
                o, h, low, c, v = map(float, record[1:6])
                if (not all(math.isfinite(n) for n in (o,h,low,c,v)) or v < 0
                        or not 0 < low <= min(o,c) <= max(o,c) <= h):
                    raise ValueError(f'Invalid OHLCV at {t}')
                extra = ()
                if with_flow:
                    buys, count = float(record[9]), int(record[8])
                    if not 0 <= buys <= v or count < 0:
                        raise ValueError(f'Invalid taker data at {t}')
                    extra = (buys, count)
                rows.append((t, o, h, low, c, v, *extra))
    if not rows or len(rows) < (stop-start)//3600 * .98:
        raise ValueError(f'Insufficient coverage: {month}')
    return rows


def fetch(session, name, cap):
    with session.get(ORIGIN + name, timeout=(6, 25), allow_redirects=False, stream=True) as response:
        if response.status_code != 200:
            raise ValueError(f'{name}: HTTP {response.status_code}')
        parts = bytearray()
        for chunk in response.iter_content(65536):
            parts.extend(chunk)
            if len(parts) > cap:
                raise ValueError('Unexpected response size')
        return bytes(parts)


def load(directory, start, end, *, download=False, with_flow=False):
    """Fetch each complete month once. Refuse to silently replace corrupted local data."""
    directory = Path(directory)
    session = None
    if download:
        import requests
        session = requests.Session()
        session.trust_env = False
        directory.mkdir(parents=True, exist_ok=True)
    rows, manifest = [], []
    try:
        for month in months(start, end):
            name = f'BTCUSDT-1h-{month}.zip'
            archive = directory / name
            sidecar = directory / (name + '.CHECKSUM')
            cached = archive.is_file() and sidecar.is_file()
            if cached:
                if archive.stat().st_size > MAX_BYTES or sidecar.stat().st_size > 512:
                    raise ValueError(f'Oversize cache entry: {month}')
                raw, digest = archive.read_bytes(), sidecar.read_bytes()
            else:
                if not session:
                    raise ValueError(f'Missing {month}. Run the public download first.')
                digest = fetch(session, name + '.CHECKSUM', 512)
                raw = fetch(session, name, MAX_BYTES)
            fields = digest.decode('ascii').split()
            if len(fields) != 2 or fields[1].lstrip('*') != name:
                raise ValueError(f'Wrong checksum target: {month}')
            batch = decode(raw, month, fields[0].lower(), with_flow=with_flow)
            if not cached:
                for path, content in ((archive, raw), (sidecar, digest)):
                    tmp = path.with_name(path.name + '.part')
                    tmp.write_bytes(content)
                    tmp.replace(path)
            rows.extend(batch)
            manifest.append(dict(month=month, sha256=fields[0].lower(), bars=len(batch)))
    finally:
        if session:
            session.close()
    index = pd.date_range(start+'-01', end+'-01', freq='h', inclusive='left', tz='UTC')
    columns = COLUMNS + ['taker_buy', 'trade_count'] if with_flow else COLUMNS
    frame = pd.DataFrame(rows, columns=columns).set_index('time')
    frame.index = pd.to_datetime(frame.index, unit='s', utc=True)
    # Keep holes explicit. No forward-filling a missing market price.
    return frame.reindex(index), manifest


def fingerprint(manifest):
    return sha256(json.dumps(manifest, sort_keys=True).encode()).hexdigest()
