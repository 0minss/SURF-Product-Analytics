"""Amplitude Export API에서 KST 하루치 이벤트를 받아온다."""
from __future__ import annotations

import gzip
import io
import json
import os
import zipfile
from datetime import date, datetime, time, timedelta, timezone

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

URL = "https://amplitude.com/api/2/export"
KST = timezone(timedelta(hours=9))


def kst_day_blocks(day: date, hours: int = 6) -> list[tuple[str, str]]:
    """KST 하루를 UTC 구간으로 나눈다. Export API는 끝 시각도 포함하므로 1시간을 뺀다."""
    start = datetime.combine(day, time(), KST).astimezone(timezone.utc)
    blocks = []
    for offset in range(0, 24, hours):
        first = start + timedelta(hours=offset)
        last = start + timedelta(hours=min(offset + hours, 24) - 1)
        blocks.append((first.strftime("%Y%m%dT%H"), last.strftime("%Y%m%dT%H")))
    return blocks


def parse_export(payload: bytes) -> list[dict]:
    """ZIP 안의 gzip JSON Lines를 이벤트 목록으로 푼다."""
    rows = []
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        for name in archive.namelist():
            data = archive.read(name)
            if data[:2] == b"\x1f\x8b":
                data = gzip.decompress(data)
            rows.extend(json.loads(line) for line in data.decode("utf-8").splitlines() if line.strip())
    return rows


def _session() -> requests.Session:
    session = requests.Session()
    retry = Retry(total=5, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504], allowed_methods=["GET"])
    session.mount("https://", HTTPAdapter(max_retries=retry))
    return session


def fetch_days(start: date, end: date) -> pd.DataFrame:
    """인증 정보는 환경변수에서만 읽는다. 404는 해당 구간에 데이터가 없다는 뜻이다."""
    auth = (os.environ["AMPLITUDE_API_KEY"], os.environ["AMPLITUDE_SECRET_KEY"])
    session, rows = _session(), []
    for n in range((end - start).days + 1):
        for first, last in kst_day_blocks(start + timedelta(days=n)):
            response = session.get(URL, params={"start": first, "end": last}, auth=auth, timeout=120)
            if response.status_code == 404:
                continue
            response.raise_for_status()
            rows.extend(parse_export(response.content))
    return pd.json_normalize(rows)
