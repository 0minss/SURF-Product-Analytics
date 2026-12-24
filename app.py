"""SURF 관리자 대시보드. 실행: streamlit run app.py"""
import os
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

import surf_analytics as sa
from export import fetch_days

BLUE = "#2f5bff"
STEP_NAMES = {"view_signup_page": "가입 화면 진입", "input_signup_field": "정보 입력", "submit_signup_form": "가입 제출"}
PAGE_NAMES = {
    "/": "홈", "/board/:id": "게시판", "/board/:id/post/:id": "게시글", "/board/:id/post/create": "글쓰기",
    "/board/:id/post/:id/edit": "글 수정", "/member/search": "회원 검색", "/member/:id": "회원 프로필",
    "/calendar": "캘린더", "/mypage": "마이페이지", "/notification": "알림", "/settings": "설정",
}

st.set_page_config(page_title="SURF 관리자 대시보드", layout="wide")
st.title("SURF 관리자 대시보드")

yesterday = date.today() - timedelta(days=1)
picked = st.sidebar.date_input("분석 기간(KST)", (yesterday - timedelta(days=27), yesterday))
window = st.sidebar.slider("근접 반복 제거(초, 0은 사용 안 함)", 0, 10, 0)
board = st.sidebar.number_input("공지 게시판 번호", 1, 9999, 1)
if len(picked) != 2:
    st.stop()


@st.cache_data(ttl=3600, show_spinner="이벤트를 불러오는 중")
def load(start, end, folder):
    """SURF_EVENTS_DIR에 저장한 Export(parquet)가 있으면 사용하고, 없으면 API로 받는다."""
    if not folder:
        return fetch_days(start, end)
    raw = pd.concat([pd.read_parquet(f) for f in sorted(Path(folder).glob("amplitude_2*.parquet"))], ignore_index=True)
    days = pd.to_datetime(raw["event_time"], utc=True).dt.tz_convert("Asia/Seoul").dt.date
    return raw[(days >= start) & (days <= end)]


local = os.getenv("SURF_EVENTS_DIR", "")
if not local and not (os.getenv("AMPLITUDE_API_KEY") and os.getenv("AMPLITUDE_SECRET_KEY")):
    st.info("AMPLITUDE_API_KEY와 AMPLITUDE_SECRET_KEY를 환경변수로 등록해 주세요.")
    st.stop()

raw = load(*picked, local)
if raw.empty:
    st.warning("선택한 기간에 이벤트가 없습니다.")
    st.stop()
df = sa.production_only(sa.deduplicate(sa.normalize(raw), window or None))
if df.empty:
    st.warning("운영 도메인에서 발생한 이벤트가 없습니다.")
    st.stop()

traffic, kpi, funnel, churn, content, notice, debug = st.tabs(
    ["Traffic", "KPI", "Funnel", "Churn", "Content", "Notice", "Debug"])

with traffic:
    daily = df.groupby("date").agg(이벤트=("event", "size"), 회원=("user_id", "nunique")).reset_index()
    rule, _ = sa.active_events(df)
    a, b, c = st.columns(3)
    a.metric("분석 이벤트", f"{len(df):,}")
    b.metric("접속 기기", f"{df['device_id'].nunique():,}")
    c.metric("이용 화면", f"{sa.dwell_by_page(df)['page'].nunique():,}")
    fig = px.area(daily, x="date", y="이벤트", markers=True, title="일별 이벤트", color_discrete_sequence=[BLUE])
    st.plotly_chart(fig.update_layout(xaxis_title=None))
    st.caption(f"활성 기준: {rule}")
with kpi:
    st.dataframe(sa.kpi_table(df), hide_index=True)
with funnel:
    steps = sa.ordered_funnel(df).replace({"단계": STEP_NAMES})
    if steps["도달"].iloc[0]:
        a, b = st.columns(2)
        a.metric("가입 화면 진입", f"{steps['도달'].iloc[0]}대")
        b.metric("진입 → 제출 전환율", f"{steps['도달'].iloc[-1] / steps['도달'].iloc[0]:.0%}")
    fig = px.funnel(steps, x="도달", y="단계", title="가입 퍼널", color_discrete_sequence=[BLUE])
    st.plotly_chart(fig.update_traces(textinfo="value+percent initial").update_layout(yaxis_title=None))
    st.caption("로그인 전 단계이므로 기기 수를 센다.")
with churn:
    st.plotly_chart(px.bar(sa.inactivity(df), x="구간", y="회원", color_discrete_sequence=[BLUE]))
with content:
    pages = sa.dwell_by_page(df)
    pages["화면"] = pages["page"].map(PAGE_NAMES)
    top = pages.dropna(subset=["화면"]).sort_values("체류_중앙값")
    fig = px.bar(top, x="체류_중앙값", y="화면", orientation="h", text_auto=".1f",
                 title="화면별 체류 시간 중앙값(초)", color_discrete_sequence=[BLUE])
    st.plotly_chart(fig.update_traces(textposition="outside", textangle=0).update_layout(xaxis_title=None, yaxis_title=None))
with notice:
    st.json(sa.notice_summary(df, int(board)))
with debug:
    st.json(sa.quality_report(raw))
    st.dataframe(df["event"].value_counts().reset_index(), hide_index=True)
