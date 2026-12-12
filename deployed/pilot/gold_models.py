"""Seleção explícita dos candidatos de ouro e Forex na conta demo."""

import json
import re
from pathlib import Path
from oracle_runtime import FOREX_SYMBOLS


REPORT_SYMBOLS = {'gold': 'XAUUSD', 'forex': 'FOREX'}


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8')) if path.is_file() else {}


def candidate_path(state, job):
    if not isinstance(job, str) or not re.fullmatch(r'[a-f0-9]{12}', job):
        return None
    path = Path(state) / 'training' / f'candidate-{job}.keras'
    return path if path.is_file() else None


def latest_candidate(state, market='gold'):
    directory = Path(state) / 'training'
    symbol = REPORT_SYMBOLS[market]
    report = read_json(directory / f'latest-{symbol}.json') or read_json(directory / 'status.json')
    if market == 'forex' and set(report.get('pairs') or {}) != set(FOREX_SYMBOLS):
        return None
    if (report.get('state') == 'complete' and report.get('symbol') == symbol
            and candidate_path(state, report.get('job'))):
        return report
    return None


def selected_job(state, market='gold'):
    return read_json(Path(state) / f'{market}-model.json').get('job')


def selected_candidate(state, market='gold'):
    job = selected_job(state, market)
    if job is None:
        return None
    path = candidate_path(state, job)
    if path is None:
        raise ValueError(f'Candidato de {REPORT_SYMBOLS[market]} indisponível. Selecione o modelo original no painel.')
    return job, path


def write_json(path, value):
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(value, allow_nan=False), encoding='utf-8')
    temporary.replace(path)


def select_model(state, job, market='gold'):
    write_json(Path(state) / f'{market}-model.json', {'job': job})
