"""소개 및 ERD 안내 화면 (F-16)."""

import pandas as pd
import streamlit as st

ERD_DOT = """
digraph ERD {
    rankdir=LR;
    node [shape=box, style="rounded,filled", fillcolor="#F8FAFC", color="#334155", fontname="Malgun Gothic", fontsize=11];
    edge [color="#475569", fontname="Malgun Gothic", fontsize=10];

    club [
        label="club (동아리)\\n──────────────\\nPK  club_id (INT)\\nUK  name (VARCHAR 50)\\n    category (VARCHAR 20)\\n    room (VARCHAR 30)\\n    founded_year (INT)\\n    description (VARCHAR 255)\\n    created_at (DATETIME)",
        fillcolor="#EFF6FF",
        color="#2563EB"
    ];

    member [
        label="member (회원)\\n──────────────\\nPK  member_id (INT)\\nFK  club_id → club.club_id\\nUK  student_no (VARCHAR 9)\\n    name / major / grade\\n    phone / role / joined_at"
    ];

    activity [
        label="activity (활동)\\n──────────────\\nPK  activity_id (INT)\\nFK  club_id → club.club_id\\n    title (VARCHAR 100)\\n    act_date (DATE)\\n    place / participants\\n    description (VARCHAR 255)"
    ];

    club -> member [label=" 1 : N (소속)\\n ON DELETE RESTRICT", arrowhead=crow];
    club -> activity [label=" 1 : N (주최)\\n ON DELETE RESTRICT", arrowhead=crow];
}
"""


def render() -> None:
    """시스템 소개, 사용 기술 스택, 1:N 테이블 구조(ERD)를 렌더링한다."""
    st.title("ℹ️ 동아리 관리 시스템 소개")
    st.caption("교내 동아리·회원·활동 데이터를 통합 관리하는 웹 데이터베이스 응용시스템입니다.")

    st.subheader("📌 시스템 개요")
    st.markdown(
        """
        - **목적**: 동아리연합회 담당자와 각 동아리 임원이 동아리 정보, 소속 회원, 활동 내역을 한곳에서 검색·등록·수정·삭제(CRUD)할 수 있도록 지원합니다.
        - **핵심 기능**:
          - **홈 대시보드**: 전체 동아리·회원·활동 건수, 분야별 동아리 분포, 최근 활동 5건 요약
          - **회원 관리**: 키워드 및 다중 조건 검색(`JOIN`), 형식 검증, 학번 중복 검사, 2단계 삭제 확인
          - **동아리 관리**: 회원·활동 집계 조회(`LEFT JOIN + GROUP BY`), 소속 데이터 보유 시 삭제 이중 차단
          - **활동 관리**: 동아리별·기간별 활동 조회, 활동 등록·수정·삭제
        """
    )

    st.divider()

    st.subheader("🛠️ 사용 기술")
    tech_df = pd.DataFrame(
        [
            {"구분": "AI 개발 도구", "기술": "Antigravity 2.0", "역할": "명세 기반 애플리케이션 설계·구현 지원"},
            {"구분": "데이터베이스", "기술": "TiDB Cloud (MySQL 호환)", "역할": "클라우드 관계형 DB 및 TLS 보안 연결"},
            {"구분": "웹 프레임워크", "기술": "Streamlit", "역할": "Python 기반 대화형 웹 UI 및 차트 구성"},
            {"구분": "DB 연동", "기술": "SQLAlchemy + PyMySQL + certifi", "역할": "파라미터 바인딩 SQL 실행 및 SSL 인증"},
            {"구분": "형상 관리·배포", "기술": "GitHub · Streamlit Community Cloud", "역할": "소스 코드 관리 및 공개 URL 배포"},
        ]
    )
    st.dataframe(tech_df, use_container_width=True, hide_index=True)

    st.divider()

    st.subheader("🗄️ 데이터베이스 구조 (ERD · 1:N 관계)")
    st.graphviz_chart(ERD_DOT)

    st.markdown(
        """
        - **`club (1) : (N) member`**: 한 동아리에 여러 회원이 소속되며(`member.club_id → club.club_id`), 학번(`student_no`)은 중복될 수 없습니다.
        - **`club (1) : (N) activity`**: 한 동아리가 여러 활동을 주최하며(`activity.club_id → club.club_id`), 참여 인원은 0 이상 정수로 관리됩니다.
        - **참조 무결성(`ON DELETE RESTRICT`)**: 소속 회원 또는 활동 기록이 남아 있는 동아리는 삭제할 수 없습니다.
        """
    )
