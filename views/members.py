"""회원 관리 화면 (F-01 ~ F-08)."""

from datetime import date
import re

import pandas as pd
import streamlit as st

from db import (
    delete_member,
    exists_student_no,
    format_db_error,
    insert_member,
    list_clubs_simple,
    search_members,
    update_member,
)

GRADES = [1, 2, 3, 4]
ROLES = ["회장", "부회장", "총무", "회원"]
STUDENT_NO_PATTERN = re.compile(r"^\d{9}$")
PHONE_PATTERN = re.compile(r"^010-\d{4}-\d{4}$")


def _clean_text(value: str | None) -> str:
    """문자열 앞뒤 공백을 제거해 반환한다."""
    return (value or "").strip()


def _format_member_label(row: pd.Series) -> str:
    """수정·삭제 선택 목록용 회원 라벨 문자열을 만든다."""
    return f"{row['name']} ({row['student_no']}) - {row['club_name']}"


def _to_date(value) -> date:
    """날짜 값을 datetime.date 객체로 변환한다."""
    if isinstance(value, date):
        return value
    return pd.to_datetime(value).date()


def _render_member_detail(row: pd.Series) -> None:
    """선택한 회원의 전체 상세 정보를 카드 형태로 표시한다."""
    phone_text = "-" if pd.isna(row["phone"]) or not str(row["phone"]).strip() else str(row["phone"])
    with st.container(border=True):
        st.markdown(f"**📋 회원 상세 정보 — {row['name']} ({row['student_no']})**")
        c1, c2, c3 = st.columns(3)
        c1.write(f"**회원ID:** {int(row['member_id'])}")
        c1.write(f"**이름:** {row['name']}")
        c1.write(f"**학번:** {row['student_no']}")

        c2.write(f"**소속 동아리:** {row['club_name']}")
        c2.write(f"**전공:** {row['major']}")
        c2.write(f"**학년:** {int(row['grade'])}학년")

        c3.write(f"**직책:** {row['role']}")
        c3.write(f"**연락처:** {phone_text}")
        c3.write(f"**가입일:** {row['joined_at']}")


def _validate_member_inputs(
    club_id: int | None,
    student_no: str,
    name: str,
    major: str,
    grade: int,
    phone: str,
    role: str,
    joined_at: date | None,
    exclude_member_id: int | None = None,
) -> list[str]:
    """회원 등록·수정 입력값과 학번 중복을 검증해 오류 메시지 목록을 반환한다."""
    errors: list[str] = []

    if club_id is None:
        errors.append("소속 동아리를 선택해 주세요.")

    if not student_no:
        errors.append("학번을 입력해 주세요.")
    elif not STUDENT_NO_PATTERN.fullmatch(student_no):
        errors.append("학번은 9자리 숫자여야 합니다. (예: 202412345)")

    if not name:
        errors.append("이름을 입력해 주세요.")
    elif len(name) > 30:
        errors.append("이름은 30자 이내로 입력해 주세요.")

    if not major:
        errors.append("전공을 입력해 주세요.")
    elif len(major) > 50:
        errors.append("전공은 50자 이내로 입력해 주세요.")

    if grade not in GRADES:
        errors.append("학년은 1~4학년 중에서 선택해 주세요.")

    if phone and not PHONE_PATTERN.fullmatch(phone):
        errors.append("연락처는 010-0000-0000 형식으로 입력해 주세요.")

    if role not in ROLES:
        errors.append("올바른 직책을 선택해 주세요.")

    if joined_at is None:
        errors.append("가입일을 입력해 주세요.")
    elif joined_at > date.today():
        errors.append("가입일은 오늘 이후 날짜를 선택할 수 없습니다.")

    if student_no and STUDENT_NO_PATTERN.fullmatch(student_no):
        if exists_student_no(student_no, exclude_member_id=exclude_member_id):
            errors.append("이미 등록된 학번입니다.")

    return errors


def _render_search_tab(clubs_df: pd.DataFrame) -> None:
    """회원 조회·검색 및 상세 보기 탭을 렌더링한다."""
    st.subheader("회원 목록 조회")

    col1, col2, col3, col4 = st.columns([2, 1.5, 1, 1])
    with col1:
        keyword = st.text_input(
            "키워드 (이름·학번·전공)",
            placeholder="이름, 학번 또는 전공 입력",
            key="member_search_keyword",
        )
    with col2:
        club_options: list[int | None] = [None] + [int(cid) for cid in clubs_df["club_id"].tolist()]
        club_name_map = {int(r["club_id"]): r["name"] for _, r in clubs_df.iterrows()}
        selected_club_id = st.selectbox(
            "소속 동아리",
            options=club_options,
            format_func=lambda cid: "전체" if cid is None else club_name_map.get(cid, str(cid)),
            key="member_search_club",
        )
    with col3:
        grade_options: list[int | None] = [None] + GRADES
        selected_grade = st.selectbox(
            "학년",
            options=grade_options,
            format_func=lambda g: "전체" if g is None else f"{g}학년",
            key="member_search_grade",
        )
    with col4:
        role_options: list[str | None] = [None] + ROLES
        selected_role = st.selectbox(
            "직책",
            options=role_options,
            format_func=lambda r: "전체" if r is None else r,
            key="member_search_role",
        )

    try:
        members_df = search_members(
            keyword=keyword,
            club_id=selected_club_id,
            grade=selected_grade,
            role=selected_role,
        )
    except Exception as err:
        st.error(format_db_error(err))
        return

    st.markdown(f"**검색 결과 총 {len(members_df)}건**")
    if members_df.empty:
        st.info("조건에 해당하는 회원이 없습니다.")
        return

    display_df = members_df[
        ["member_id", "name", "student_no", "major", "grade", "role", "club_name", "joined_at"]
    ].rename(
        columns={
            "member_id": "회원ID",
            "name": "이름",
            "student_no": "학번",
            "major": "전공",
            "grade": "학년",
            "role": "직책",
            "club_name": "소속 동아리",
            "joined_at": "가입일",
        }
    )

    selection_event = st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True,
        on_select="rerun",
        selection_mode="single-row",
        key="member_list_table",
    )

    selected_rows = selection_event.selection.rows if selection_event and selection_event.selection else []
    if selected_rows:
        _render_member_detail(members_df.iloc[selected_rows[0]])
        return

    member_ids = [int(mid) for mid in members_df["member_id"].tolist()]
    label_map = {int(r["member_id"]): _format_member_label(r) for _, r in members_df.iterrows()}
    chosen_id = st.selectbox(
        "상세 보기 회원 선택 (또는 위 표에서 행을 클릭하세요)",
        options=[None] + member_ids,
        format_func=lambda mid: "선택 안 함" if mid is None else label_map[mid],
        key="member_detail_selectbox",
    )
    if chosen_id is not None:
        matched = members_df[members_df["member_id"] == chosen_id]
        if not matched.empty:
            _render_member_detail(matched.iloc[0])


def _render_create_tab(clubs_df: pd.DataFrame) -> None:
    """회원 등록 탭을 렌더링한다."""
    st.subheader("새 회원 등록")
    if clubs_df.empty:
        st.warning("등록된 동아리가 없습니다. 먼저 동아리를 등록해 주세요.")
        return

    club_ids = [int(cid) for cid in clubs_df["club_id"].tolist()]
    club_name_map = {int(r["club_id"]): r["name"] for _, r in clubs_df.iterrows()}

    with st.form("member_create_form", clear_on_submit=False):
        c1, c2 = st.columns(2)
        with c1:
            club_id = st.selectbox(
                "소속 동아리 *",
                options=club_ids,
                format_func=lambda cid: club_name_map[cid],
            )
            student_no = st.text_input("학번 (9자리 숫자) *", max_chars=9, placeholder="예: 202412345")
            name = st.text_input("이름 *", max_chars=30, placeholder="예: 홍길동")
            major = st.text_input("전공 *", max_chars=50, placeholder="예: 컴퓨터공학")
        with c2:
            grade = st.selectbox("학년 *", options=GRADES, format_func=lambda g: f"{g}학년")
            phone = st.text_input("연락처 (선택)", max_chars=13, placeholder="예: 010-1234-5678")
            role = st.selectbox("직책 *", options=ROLES, index=ROLES.index("회원"))
            joined_at = st.date_input("가입일 *", value=date.today())

        submitted = st.form_submit_button("등록하기", type="primary")

    if not submitted:
        return

    clean_student_no = _clean_text(student_no)
    clean_name = _clean_text(name)
    clean_major = _clean_text(major)
    clean_phone = _clean_text(phone)

    try:
        errors = _validate_member_inputs(
            club_id=club_id,
            student_no=clean_student_no,
            name=clean_name,
            major=clean_major,
            grade=grade,
            phone=clean_phone,
            role=role,
            joined_at=joined_at,
        )
    except Exception as err:
        st.error(format_db_error(err))
        return

    if errors:
        for msg in errors:
            st.error(msg)
        return

    try:
        insert_member(
            club_id=club_id,
            student_no=clean_student_no,
            name=clean_name,
            major=clean_major,
            grade=grade,
            phone=clean_phone or None,
            role=role,
            joined_at=joined_at,
        )
    except Exception as err:
        st.error(format_db_error(err))
        return

    st.session_state["member_flash_success"] = f"'{clean_name}' 회원이 등록되었습니다."
    st.rerun()


def _render_edit_tab(clubs_df: pd.DataFrame, all_members_df: pd.DataFrame) -> None:
    """회원 수정 탭을 렌더링한다."""
    st.subheader("회원 정보 수정")
    if all_members_df.empty:
        st.info("수정할 회원이 없습니다.")
        return
    if clubs_df.empty:
        st.warning("등록된 동아리가 없습니다.")
        return

    member_ids = [int(mid) for mid in all_members_df["member_id"].tolist()]
    label_map = {int(r["member_id"]): _format_member_label(r) for _, r in all_members_df.iterrows()}

    selected_id = st.selectbox(
        "수정할 회원 선택",
        options=member_ids,
        format_func=lambda mid: label_map[mid],
        key="member_edit_target",
    )

    row = all_members_df[all_members_df["member_id"] == selected_id].iloc[0]
    club_ids = [int(cid) for cid in clubs_df["club_id"].tolist()]
    club_name_map = {int(r["club_id"]): r["name"] for _, r in clubs_df.iterrows()}

    default_club_idx = club_ids.index(int(row["club_id"])) if int(row["club_id"]) in club_ids else 0
    default_grade_idx = GRADES.index(int(row["grade"])) if int(row["grade"]) in GRADES else 0
    default_role_idx = ROLES.index(row["role"]) if row["role"] in ROLES else ROLES.index("회원")
    default_phone = "" if pd.isna(row["phone"]) or row["phone"] is None else str(row["phone"])
    default_joined = _to_date(row["joined_at"])

    with st.form(f"member_edit_form_{selected_id}"):
        c1, c2 = st.columns(2)
        with c1:
            club_id = st.selectbox(
                "소속 동아리 *",
                options=club_ids,
                index=default_club_idx,
                format_func=lambda cid: club_name_map[cid],
                key=f"edit_club_{selected_id}",
            )
            student_no = st.text_input(
                "학번 (9자리 숫자) *",
                value=str(row["student_no"]),
                max_chars=9,
                key=f"edit_student_no_{selected_id}",
            )
            name = st.text_input(
                "이름 *",
                value=str(row["name"]),
                max_chars=30,
                key=f"edit_name_{selected_id}",
            )
            major = st.text_input(
                "전공 *",
                value=str(row["major"]),
                max_chars=50,
                key=f"edit_major_{selected_id}",
            )
        with c2:
            grade = st.selectbox(
                "학년 *",
                options=GRADES,
                index=default_grade_idx,
                format_func=lambda g: f"{g}학년",
                key=f"edit_grade_{selected_id}",
            )
            phone = st.text_input(
                "연락처 (선택)",
                value=default_phone,
                max_chars=13,
                placeholder="010-0000-0000",
                key=f"edit_phone_{selected_id}",
            )
            role = st.selectbox(
                "직책 *",
                options=ROLES,
                index=default_role_idx,
                key=f"edit_role_{selected_id}",
            )
            joined_at = st.date_input(
                "가입일 *",
                value=default_joined,
                key=f"edit_joined_{selected_id}",
            )

        submitted = st.form_submit_button("수정하기", type="primary")

    if not submitted:
        return

    clean_student_no = _clean_text(student_no)
    clean_name = _clean_text(name)
    clean_major = _clean_text(major)
    clean_phone = _clean_text(phone)

    try:
        errors = _validate_member_inputs(
            club_id=club_id,
            student_no=clean_student_no,
            name=clean_name,
            major=clean_major,
            grade=grade,
            phone=clean_phone,
            role=role,
            joined_at=joined_at,
            exclude_member_id=selected_id,
        )
    except Exception as err:
        st.error(format_db_error(err))
        return

    if errors:
        for msg in errors:
            st.error(msg)
        return

    try:
        update_member(
            member_id=selected_id,
            club_id=club_id,
            student_no=clean_student_no,
            name=clean_name,
            major=clean_major,
            grade=grade,
            phone=clean_phone or None,
            role=role,
            joined_at=joined_at,
        )
    except Exception as err:
        st.error(format_db_error(err))
        return

    st.session_state["member_flash_success"] = f"'{clean_name}' 회원 정보가 수정되었습니다."
    st.rerun()


def _render_delete_tab(all_members_df: pd.DataFrame) -> None:
    """회원 삭제 탭을 렌더링한다."""
    st.subheader("회원 삭제")
    if all_members_df.empty:
        st.info("삭제할 회원이 없습니다.")
        return

    member_ids = [int(mid) for mid in all_members_df["member_id"].tolist()]
    label_map = {int(r["member_id"]): _format_member_label(r) for _, r in all_members_df.iterrows()}

    selected_id = st.selectbox(
        "삭제할 회원 선택",
        options=member_ids,
        format_func=lambda mid: label_map[mid],
        key="member_delete_target",
    )

    row = all_members_df[all_members_df["member_id"] == selected_id].iloc[0]
    _render_member_detail(row)

    confirm_key = "member_delete_confirm_id"
    if st.session_state.get(confirm_key) != selected_id:
        if st.button("회원 삭제", type="secondary", key=f"member_delete_ask_{selected_id}"):
            st.session_state[confirm_key] = selected_id
            st.rerun()
        return

    st.warning("⚠️ 선택한 회원을 삭제하시겠습니까? 삭제 후에는 되돌릴 수 없습니다.")
    c1, c2, _ = st.columns([1, 1, 4])
    with c1:
        if st.button("취소", key=f"member_delete_cancel_{selected_id}"):
            st.session_state.pop(confirm_key, None)
            st.rerun()
    with c2:
        if st.button("삭제하기", type="primary", key=f"member_delete_confirm_{selected_id}"):
            try:
                delete_member(selected_id)
            except Exception as err:
                st.error(format_db_error(err))
                return
            st.session_state.pop(confirm_key, None)
            st.session_state["member_flash_success"] = f"'{row['name']}' 회원이 삭제되었습니다."
            st.rerun()


def render() -> None:
    """회원 관리 화면(조회·등록·수정·삭제)을 렌더링한다."""
    st.title("👥 회원 관리")
    st.caption("동아리 소속 회원을 검색하고 등록·수정·삭제할 수 있습니다.")

    flash_msg = st.session_state.pop("member_flash_success", None)
    if flash_msg:
        st.success(flash_msg)

    try:
        clubs_df = list_clubs_simple()
        all_members_df = search_members()
    except Exception as err:
        st.error(format_db_error(err))
        return

    tab_search, tab_create, tab_edit, tab_delete = st.tabs(["조회", "등록", "수정", "삭제"])

    with tab_search:
        _render_search_tab(clubs_df)
    with tab_create:
        _render_create_tab(clubs_df)
    with tab_edit:
        _render_edit_tab(clubs_df, all_members_df)
    with tab_delete:
        _render_delete_tab(all_members_df)
