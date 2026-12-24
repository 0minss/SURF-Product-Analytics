"""SURF 이벤트 로그의 정규화, 중복 제거, 지표 계산."""
from __future__ import annotations

import pandas as pd

PRODUCTION_DOMAIN = "www.tavesurf.site"
# 기존 회원도 로그인 버튼을 누르므로 가입 화면부터 센다
SIGNUP_STEPS = ["view_signup_page", "input_signup_field", "submit_signup_form"]

# 표준 컬럼: Amplitude Export를 json_normalize했을 때 나올 수 있는 이름(앞쪽 우선)
COLUMNS = {
    "event_id": ["uuid"],
    "event_time": ["event_time"],
    "event": ["event_type"],
    "user_id": ["user_id"],
    "device_id": ["device_id"],
    "page_name": ["event_properties.page_name"],
    "page_path": ["event_properties.[Amplitude] Page Path"],
    "domain": ["event_properties.[Amplitude] Page Domain"],
    "dwell_ms": ["event_properties.dwell_time_ms"],
    "request_id": ["event_properties.request_id", "request_id"],
}

# Success는 백엔드가 처리를 끝낸 이벤트, Attempt는 화면에서 누른 이벤트
KPI_EVENTS = {
    "게시글 작성": (["post.create"], ["click_post_submit"]),
    "댓글 작성": (["comment.create"], ["click_comment_submit"]),
    "좋아요": (["post.like_add"], ["click_post_like", "like"]),
    "스크랩": (["scrap.add"], ["click_scrap_add", "scrap"]),
}

ACTIVE_FALLBACK = [
    "session_start", "dwell_time", "view_post_list", "view_post_detail",
    "view_activity", "view_personal_score", "view_profile", "view_scrap_list",
]


def normalize(raw: pd.DataFrame) -> pd.DataFrame:
    """Export 원본을 표준 컬럼으로 옮기고 UTC 시각을 KST로 바꾼다."""
    out = pd.DataFrame(index=raw.index)
    for name, candidates in COLUMNS.items():
        found = next((c for c in candidates if c in raw.columns), None)
        out[name] = raw[found] if found else None
    out["time_kst"] = pd.to_datetime(out.pop("event_time"), utc=True, format="mixed").dt.tz_convert("Asia/Seoul")
    out["date"] = out["time_kst"].dt.date
    out["dwell_ms"] = pd.to_numeric(out["dwell_ms"], errors="coerce")
    # 로그인 전에는 user_id가 없으므로 기기로 구분한다. 회원 수 집계에는 쓰지 않는다.
    out["actor"] = out["user_id"].fillna(out["device_id"])
    return out.reset_index(drop=True)


def _drop_repeated(df: pd.DataFrame, column: str, extra: list[str] | None = None) -> pd.DataFrame:
    """값이 있는 행끼리만 비교한다. 값이 없는 행은 중복으로 보지 않는다."""
    repeated = df[column].notna() & df.duplicated([column] + (extra or []))
    return df[~repeated]


def deduplicate(df: pd.DataFrame, window_seconds: int | None = None) -> pd.DataFrame:
    """1) Amplitude uuid  2) request_id + 이벤트명  3) 선택: 같은 행위자의 근접 반복."""
    out = _drop_repeated(df, "event_id")
    out = _drop_repeated(out, "request_id", ["event"])
    if window_seconds:
        bucket = out["time_kst"].dt.floor(f"{window_seconds}s")
        repeated = out["actor"].notna() & out.assign(_b=bucket).duplicated(["actor", "event", "page_name", "_b"])
        out = out[~repeated]
    return out.reset_index(drop=True)


def production_only(df: pd.DataFrame, domain: str = PRODUCTION_DOMAIN) -> pd.DataFrame:
    """localhost와 Vercel 미리보기 주소에서 발생한 개발 로그를 제외한다."""
    return df[df["domain"] == domain].reset_index(drop=True)


def active_events(df: pd.DataFrame) -> tuple[str, pd.DataFrame]:
    """활성 기준을 순서대로 적용하고, 실제로 쓴 기준의 이름을 함께 돌려준다."""
    views = df[df["event"].isin(["page_view", "Page View"])]
    home = views[views["page_name"].isin(["/", "/home", "home"])]
    if len(home):
        return "홈 page_view", home
    if len(views):
        return "전체 page_view", views
    return "세션·조회 이벤트", df[df["event"].isin(ACTIVE_FALLBACK)]


def daily_active(df: pd.DataFrame) -> tuple[str, pd.Series]:
    rule, active = active_events(df)
    return rule, active.groupby("date")["user_id"].nunique().rename("DAU")


def kpi_table(df: pd.DataFrame) -> pd.DataFrame:
    """Success가 한 건도 없으면 전환율을 0%가 아닌 '측정 불가'로 남긴다."""
    rows = []
    for name, (success, attempt) in KPI_EVENTS.items():
        done, tried = df[df["event"].isin(success)], df[df["event"].isin(attempt)]
        rate, status = None, "측정 불가: Success 로그 없음"
        if len(done):
            tried_ids = set(tried["request_id"].dropna())
            if tried_ids:
                rate = len(tried_ids & set(done["request_id"].dropna())) / len(tried_ids)
                status = "측정"
            else:
                status = "측정 불가: 연결할 request_id 없음"
        rows.append({"지표": name, "Attempt": len(tried), "Success": len(done), "전환율": rate, "상태": status})
    return pd.DataFrame(rows)


def ordered_funnel(df: pd.DataFrame, steps: list[str] = SIGNUP_STEPS, by: str = "device_id") -> pd.DataFrame:
    """앞 단계를 거친 뒤 다음 단계를 수행한 경우만 센다."""
    reached: dict | None = None
    rows = []
    for step in steps:
        now = {}
        for key, times in df[df["event"] == step].groupby(by)["time_kst"]:
            if reached is None:
                now[key] = times.min()
            elif key in reached:
                later = times[times >= reached[key]]
                if len(later):
                    now[key] = later.min()
        previous = len(now) if reached is None else len(reached)
        rows.append({"단계": step, "도달": len(now), "직전 대비": len(now) / previous if previous else None})
        reached = now
    return pd.DataFrame(rows)


def dwell_by_page(df: pd.DataFrame, cap_minutes: int = 30) -> pd.DataFrame:
    """이벤트가 직접 기록한 page_name으로 묶고 중앙값을 쓴다."""
    x = df[(df["event"] == "dwell_time") & (df["dwell_ms"] <= cap_minutes * 60_000)].copy()
    x["page"] = x["page_name"].astype("string").str.replace(r"\d+", ":id", regex=True)
    x["초"] = x["dwell_ms"] / 1000
    out = x.groupby("page").agg(기록=("초", "size"), 회원=("user_id", "nunique"), 체류_중앙값=("초", "median"))
    return out.sort_values("기록", ascending=False).reset_index()


def notice_summary(df: pd.DataFrame, board_id: int = 1, open_ms: int = 2000) -> dict:
    """notice_open이 없을 때 공지 게시판 체류 2초 이상을 열람으로 추정한다."""
    x = df[(df["event"] == "dwell_time")
           & df["page_name"].astype("string").str.match(rf"^/board/{board_id}(/|$)", na=False)]
    opened = x[x["dwell_ms"] >= open_ms]
    return {"기록": len(x), "열람 추정 비율": len(opened) / len(x) if len(x) else None,
            "도달 회원": int(opened["user_id"].nunique())}


def inactivity(df: pd.DataFrame) -> pd.DataFrame:
    """데이터의 마지막 시점을 기준으로 회원별 미접속 기간을 나눈다."""
    _, active = active_events(df)
    last = active.dropna(subset=["user_id"]).groupby("user_id")["time_kst"].max()
    labels = ["7일 미만", "7~13일", "14~29일", "30일 이상"]
    if last.empty:
        return pd.DataFrame({"구간": labels, "회원": 0})
    days = (df["time_kst"].max() - last).dt.days
    groups = pd.cut(days, [-1, 6, 13, 29, float("inf")], labels=labels)
    return groups.value_counts().reindex(labels).rename_axis("구간").reset_index(name="회원")


def quality_report(raw: pd.DataFrame) -> dict:
    """지표를 보기 전에 확인할 로그 상태."""
    df = normalize(raw)
    unique = deduplicate(df)
    prod = production_only(unique)
    dwell = prod[(prod["event"] == "dwell_time") & prod["page_path"].notna() & prod["page_name"].notna()]
    return {
        "원본 이벤트": len(df),
        "중복": len(df) - len(unique),
        "개발 환경 이벤트": len(unique) - len(prod),
        "분석 대상": len(prod),
        "user_id 누락률": float(prod["user_id"].isna().mean()) if len(prod) else None,
        "체류 이벤트의 경로 불일치율": float((dwell["page_path"] != dwell["page_name"]).mean()) if len(dwell) else None,
    }
