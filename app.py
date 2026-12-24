"""SURF 관리자 대시보드. 실행: streamlit run app.py"""
import os
from datetime import date, timedelta

import plotly.express as px
import streamlit as st

import surf_analytics as sa
from export import fetch_days
from sample_data import make_sample

st.set_page_config(page_title="SURF 관리자 대시보드", layout="wide")
st.title("SURF 관리자 대시보드")

has_keys = bool(os.getenv("AMPLITUDE_API_KEY") and os.getenv("AMPLITUDE_SECRET_KEY"))
source = st.sidebar.radio("데이터", ["가상 로그"] + (["Amplitude"] if has_keys else []))
window = st.sidebar.slider("근접 반복 제거(초, 0은 사용 안 함)", 0, 10, 0)
board = st.sidebar.number_input("공지 게시판 번호", 1, 9999, 1)

if source == "Amplitude":
    yesterday = date.today() - timedelta(days=1)
    picked = st.sidebar.date_input("기간(KST)", (yesterday - timedelta(days=6), yesterday))
    if len(picked) != 2:
        st.stop()

    @st.cache_data(ttl=3600, show_spinner="Amplitude에서 불러오는 중")
    def load(start, end):
        return fetch_days(start, end)

    raw = load(*picked)
    if raw.empty:
        st.warning("선택한 기간에 이벤트가 없습니다.")
        st.stop()
else:
    st.info("가상 로그로 만든 화면입니다. SURF의 실제 이용 지표가 아닙니다.")
    raw = make_sample()

df = sa.production_only(sa.deduplicate(sa.normalize(raw), window or None))
if df.empty:
    st.warning("운영 도메인에서 발생한 이벤트가 없습니다.")
    st.stop()

traffic, kpi, funnel, churn, content, notice, debug = st.tabs(
    ["Traffic", "KPI", "Funnel", "Churn", "Content", "Notice", "Debug"])

with traffic:
    rule, dau = sa.daily_active(df)
    st.caption(f"활성 기준: {rule}")
    a, b = st.columns(2)
    a.metric("최근일 DAU", int(dau.iloc[-1]) if len(dau) else 0)
    b.metric("기간 내 회원", df["user_id"].nunique())
    st.plotly_chart(px.line(dau.reset_index(), x="date", y="DAU", markers=True))
with kpi:
    st.dataframe(sa.kpi_table(df), hide_index=True)
with funnel:
    steps = sa.ordered_funnel(df)
    st.plotly_chart(px.funnel(steps, x="도달", y="단계"))
    st.caption("로그인 전 단계이므로 기기 수를 센다.")
with churn:
    st.plotly_chart(px.bar(sa.inactivity(df), x="구간", y="회원"))
with content:
    st.dataframe(sa.dwell_by_page(df), hide_index=True)
with notice:
    st.json(sa.notice_summary(df, int(board)))
with debug:
    st.json(sa.quality_report(raw))
    st.dataframe(df["event"].value_counts().reset_index(), hide_index=True)
