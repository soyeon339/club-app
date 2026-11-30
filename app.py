"""동아리 관리 시스템 Streamlit 진입점."""

import streamlit as st

from views import about, activities, clubs, home, members


def main() -> None:
    """페이지 설정, 사이드바 메뉴 구성 및 화면 라우팅을 수행한다."""
    st.set_page_config(
        page_title="동아리 관리 시스템",
        page_icon="🎓",
        layout="wide",
    )

    st.sidebar.title("🎓 동아리 관리 시스템")
    menu = st.sidebar.radio(
        "메뉴 선택",
        [
            "🏠 홈",
            "👥 회원 관리",
            "🏫 동아리 관리",
            "📅 활동 관리",
            "ℹ️ 소개",
        ],
    )

    if menu == "🏠 홈":
        home.render()
    elif menu == "👥 회원 관리":
        members.render()
    elif menu == "🏫 동아리 관리":
        clubs.render()
    elif menu == "📅 활동 관리":
        activities.render()
    elif menu == "ℹ️ 소개":
        about.render()


if __name__ == "__main__":
    main()
