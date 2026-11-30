"""홈 대시보드 화면."""

import streamlit as st

from db import (
    format_db_error,
    get_club_counts_by_category,
    get_dashboard_counts,
    get_recent_activities,
)


def render() -> None:
    """홈 대시보드(전체 지표, 분야별 차트, 최근 활동 5건)를 렌더링한다."""
    st.title("🏠 동아리 관리 대시보드")
    st.caption("교내 동아리, 소속 회원, 활동 현황을 한눈에 확인할 수 있습니다.")

    try:
        counts = get_dashboard_counts()
        category_df = get_club_counts_by_category()
        recent_df = get_recent_activities(limit=5)
    except Exception as err:
        st.error(format_db_error(err))
        return

    col1, col2, col3 = st.columns(3)
    col1.metric("전체 동아리 수", f"{counts['club_count']}개")
    col2.metric("전체 회원 수", f"{counts['member_count']}명")
    col3.metric("전체 활동 수", f"{counts['activity_count']}건")

    st.divider()

    st.subheader("📊 분야별 동아리 수")
    if category_df.empty:
        st.info("등록된 동아리가 없습니다.")
    else:
        st.bar_chart(category_df, x="분야", y="동아리 수")

    st.divider()

    st.subheader("🗓️ 최근 활동 5건")
    if recent_df.empty:
        st.info("등록된 활동 기록이 없습니다.")
    else:
        st.dataframe(recent_df, use_container_width=True, hide_index=True)
