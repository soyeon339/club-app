"""동아리 관리 화면 (F-09 ~ F-12)."""

from datetime import date

import pandas as pd
import streamlit as st

from db import (
    delete_club,
    exists_club_name,
    format_db_error,
    get_club_dependency_counts,
    insert_club,
    is_fk_restrict_error,
    search_clubs,
    update_club,
)

CATEGORIES = ["학술", "체육", "문화예술", "봉사", "취미"]
MIN_FOUNDED_YEAR = 1950


def _clean_text(value: str | None) -> str:
    """문자열 앞뒤 공백을 제거해 반환한다."""
    return (value or "").strip()


def _format_club_label(row: pd.Series) -> str:
    """수정·삭제 선택 목록용 동아리 라벨 문자열을 만든다."""
    return f"{row['name']} ({row['category']})"


def _format_optional_str(value) -> str:
    """NULL 또는 빈 문자열을 '-'로 변환해 반환한다."""
    if pd.isna(value) or value is None or not str(value).strip():
        return "-"
    return str(value)


def _format_year(value) -> str:
    """창립연도를 정수 문자열 또는 '-'로 변환해 반환한다."""
    if pd.isna(value) or value is None:
        return "-"
    return str(int(value))


def _validate_club_inputs(
    name: str,
    category: str,
    room: str,
    founded_year: int | None,
    description: str,
    exclude_club_id: int | None = None,
) -> list[str]:
    """동아리 등록·수정 입력값과 동아리명 중복을 검증해 오류 목록을 반환한다."""
    errors: list[str] = []
    current_year = date.today().year

    if not name:
        errors.append("동아리명을 입력해 주세요.")
    elif len(name) > 50:
        errors.append("동아리명은 50자 이내로 입력해 주세요.")
    elif exists_club_name(name, exclude_club_id=exclude_club_id):
        errors.append("이미 등록된 동아리명입니다.")

    if category not in CATEGORIES:
        errors.append("올바른 분야를 선택해 주세요.")

    if len(room) > 30:
        errors.append("동아리방 위치는 30자 이내로 입력해 주세요.")

    if founded_year is not None:
        if founded_year < MIN_FOUNDED_YEAR or founded_year > current_year:
            errors.append(f"창립연도는 {MIN_FOUNDED_YEAR}~{current_year}년 사이로 입력해 주세요.")

    if len(description) > 255:
        errors.append("소개는 255자 이내로 입력해 주세요.")

    return errors


def _render_search_tab() -> None:
    """동아리 목록 조회·검색 탭을 렌더링한다."""
    st.subheader("동아리 목록 조회")

    col1, col2 = st.columns([2, 1])
    with col1:
        keyword = st.text_input(
            "동아리명 키워드",
            placeholder="동아리명 입력",
            key="club_search_keyword",
        )
    with col2:
        selected_category = st.selectbox(
            "분야",
            options=[None] + CATEGORIES,
            format_func=lambda c: "전체" if c is None else c,
            key="club_search_category",
        )

    try:
        clubs_df = search_clubs(keyword=keyword, category=selected_category)
    except Exception as err:
        st.error(format_db_error(err))
        return

    st.markdown(f"**검색 결과 총 {len(clubs_df)}건**")
    if clubs_df.empty:
        st.info("조건에 해당하는 동아리가 없습니다.")
        return

    display_df = clubs_df.copy()
    display_df["room_disp"] = display_df["room"].apply(_format_optional_str)
    display_df["year_disp"] = display_df["founded_year"].apply(_format_year)
    display_df["desc_disp"] = display_df["description"].apply(_format_optional_str)

    display_df = display_df[
        [
            "club_id",
            "name",
            "category",
            "room_disp",
            "year_disp",
            "member_count",
            "activity_count",
            "desc_disp",
        ]
    ].rename(
        columns={
            "club_id": "동아리ID",
            "name": "동아리명",
            "category": "분야",
            "room_disp": "동아리방",
            "year_disp": "창립연도",
            "member_count": "회원 수",
            "activity_count": "활동 수",
            "desc_disp": "소개",
        }
    )

    st.dataframe(display_df, use_container_width=True, hide_index=True)


def _render_create_tab() -> None:
    """동아리 등록 탭을 렌더링한다."""
    st.subheader("새 동아리 등록")
    current_year = date.today().year

    with st.form("club_create_form", clear_on_submit=False):
        c1, c2 = st.columns(2)
        with c1:
            name = st.text_input("동아리명 *", max_chars=50, placeholder="예: AI연구회")
            category = st.selectbox("분야 *", options=CATEGORIES)
        with c2:
            room = st.text_input("동아리방 (선택)", max_chars=30, placeholder="예: 학생회관 205호")
            founded_year = st.number_input(
                f"창립연도 (선택, {MIN_FOUNDED_YEAR}~{current_year})",
                min_value=MIN_FOUNDED_YEAR,
                max_value=current_year,
                value=None,
                step=1,
                placeholder="예: 2018",
            )
        description = st.text_area("소개 (선택)", max_chars=255, placeholder="동아리 활동 소개를 입력하세요.")
        submitted = st.form_submit_button("등록하기", type="primary")

    if not submitted:
        return

    clean_name = _clean_text(name)
    clean_room = _clean_text(room)
    clean_desc = _clean_text(description)
    year_val = int(founded_year) if founded_year is not None else None

    try:
        errors = _validate_club_inputs(
            name=clean_name,
            category=category,
            room=clean_room,
            founded_year=year_val,
            description=clean_desc,
        )
    except Exception as err:
        st.error(format_db_error(err))
        return

    if errors:
        for msg in errors:
            st.error(msg)
        return

    try:
        insert_club(
            name=clean_name,
            category=category,
            room=clean_room or None,
            founded_year=year_val,
            description=clean_desc or None,
        )
    except Exception as err:
        st.error(format_db_error(err))
        return

    st.session_state["club_flash_success"] = f"'{clean_name}' 동아리가 등록되었습니다."
    st.rerun()


def _render_edit_tab(all_clubs_df: pd.DataFrame) -> None:
    """동아리 수정 탭을 렌더링한다."""
    st.subheader("동아리 정보 수정")
    if all_clubs_df.empty:
        st.info("수정할 동아리가 없습니다.")
        return

    current_year = date.today().year
    club_ids = [int(cid) for cid in all_clubs_df["club_id"].tolist()]
    label_map = {int(r["club_id"]): _format_club_label(r) for _, r in all_clubs_df.iterrows()}

    selected_id = st.selectbox(
        "수정할 동아리 선택",
        options=club_ids,
        format_func=lambda cid: label_map[cid],
        key="club_edit_target",
    )

    row = all_clubs_df[all_clubs_df["club_id"] == selected_id].iloc[0]
    default_cat_idx = CATEGORIES.index(row["category"]) if row["category"] in CATEGORIES else 0
    default_room = "" if pd.isna(row["room"]) or row["room"] is None else str(row["room"])
    default_year = None if pd.isna(row["founded_year"]) or row["founded_year"] is None else int(row["founded_year"])
    default_desc = "" if pd.isna(row["description"]) or row["description"] is None else str(row["description"])

    with st.form(f"club_edit_form_{selected_id}"):
        c1, c2 = st.columns(2)
        with c1:
            name = st.text_input(
                "동아리명 *",
                value=str(row["name"]),
                max_chars=50,
                key=f"club_edit_name_{selected_id}",
            )
            category = st.selectbox(
                "분야 *",
                options=CATEGORIES,
                index=default_cat_idx,
                key=f"club_edit_category_{selected_id}",
            )
        with c2:
            room = st.text_input(
                "동아리방 (선택)",
                value=default_room,
                max_chars=30,
                key=f"club_edit_room_{selected_id}",
            )
            founded_year = st.number_input(
                f"창립연도 (선택, {MIN_FOUNDED_YEAR}~{current_year})",
                min_value=MIN_FOUNDED_YEAR,
                max_value=current_year,
                value=default_year,
                step=1,
                key=f"club_edit_year_{selected_id}",
            )
        description = st.text_area(
            "소개 (선택)",
            value=default_desc,
            max_chars=255,
            key=f"club_edit_desc_{selected_id}",
        )
        submitted = st.form_submit_button("수정하기", type="primary")

    if not submitted:
        return

    clean_name = _clean_text(name)
    clean_room = _clean_text(room)
    clean_desc = _clean_text(description)
    year_val = int(founded_year) if founded_year is not None else None

    try:
        errors = _validate_club_inputs(
            name=clean_name,
            category=category,
            room=clean_room,
            founded_year=year_val,
            description=clean_desc,
            exclude_club_id=selected_id,
        )
    except Exception as err:
        st.error(format_db_error(err))
        return

    if errors:
        for msg in errors:
            st.error(msg)
        return

    try:
        update_club(
            club_id=selected_id,
            name=clean_name,
            category=category,
            room=clean_room or None,
            founded_year=year_val,
            description=clean_desc or None,
        )
    except Exception as err:
        st.error(format_db_error(err))
        return

    st.session_state["club_flash_success"] = f"'{clean_name}' 동아리 정보가 수정되었습니다."
    st.rerun()


def _render_delete_tab(all_clubs_df: pd.DataFrame) -> None:
    """동아리 삭제 탭(소속 회원·활동 수 사전 차단 및 1451 이중 보호)을 렌더링한다."""
    st.subheader("동아리 삭제")
    if all_clubs_df.empty:
        st.info("삭제할 동아리가 없습니다.")
        return

    club_ids = [int(cid) for cid in all_clubs_df["club_id"].tolist()]
    label_map = {int(r["club_id"]): _format_club_label(r) for _, r in all_clubs_df.iterrows()}

    selected_id = st.selectbox(
        "삭제할 동아리 선택",
        options=club_ids,
        format_func=lambda cid: label_map[cid],
        key="club_delete_target",
    )

    row = all_clubs_df[all_clubs_df["club_id"] == selected_id].iloc[0]

    try:
        dep_counts = get_club_dependency_counts(selected_id)
    except Exception as err:
        st.error(format_db_error(err))
        return

    member_cnt = dep_counts["member_count"]
    activity_cnt = dep_counts["activity_count"]

    with st.container(border=True):
        st.markdown(f"**🏫 동아리 정보 — {row['name']}**")
        c1, c2, c3 = st.columns(3)
        c1.write(f"**동아리ID:** {int(row['club_id'])}")
        c1.write(f"**분야:** {row['category']}")
        c2.write(f"**동아리방:** {_format_optional_str(row['room'])}")
        c2.write(f"**창립연도:** {_format_year(row['founded_year'])}")
        c3.write(f"**소속 회원:** {member_cnt}명")
        c3.write(f"**활동 기록:** {activity_cnt}건")
        st.write(f"**소개:** {_format_optional_str(row['description'])}")

    if member_cnt > 0 or activity_cnt > 0:
        st.error(
            f"회원 {member_cnt}명, 활동 {activity_cnt}건이 있어 삭제할 수 없습니다. "
            "먼저 회원·활동을 정리하세요."
        )
        st.button("동아리 삭제", disabled=True, key=f"club_delete_blocked_{selected_id}")
        return

    confirm_key = "club_delete_confirm_id"
    if st.session_state.get(confirm_key) != selected_id:
        if st.button("동아리 삭제", type="secondary", key=f"club_delete_ask_{selected_id}"):
            st.session_state[confirm_key] = selected_id
            st.rerun()
        return

    st.warning("⚠️ 선택한 동아리를 삭제하시겠습니까? 삭제 후에는 되돌릴 수 없습니다.")
    c1, c2, _ = st.columns([1, 1, 4])
    with c1:
        if st.button("취소", key=f"club_delete_cancel_{selected_id}"):
            st.session_state.pop(confirm_key, None)
            st.rerun()
    with c2:
        if st.button("삭제하기", type="primary", key=f"club_delete_confirm_{selected_id}"):
            try:
                delete_club(selected_id)
            except Exception as err:
                if is_fk_restrict_error(err):
                    try:
                        latest = get_club_dependency_counts(selected_id)
                        st.error(
                            f"회원 {latest['member_count']}명, 활동 {latest['activity_count']}건이 있어 "
                            "삭제할 수 없습니다. 먼저 회원·활동을 정리하세요."
                        )
                    except Exception:
                        st.error(format_db_error(err))
                else:
                    st.error(format_db_error(err))
                return

            st.session_state.pop(confirm_key, None)
            st.session_state["club_flash_success"] = f"'{row['name']}' 동아리가 삭제되었습니다."
            st.rerun()


def render() -> None:
    """동아리 관리 화면(조회·등록·수정·삭제)을 렌더링한다."""
    st.title("🏫 동아리 관리")
    st.caption("교내 동아리를 조회하고 등록·수정·삭제할 수 있습니다.")

    flash_msg = st.session_state.pop("club_flash_success", None)
    if flash_msg:
        st.success(flash_msg)

    try:
        all_clubs_df = search_clubs()
    except Exception as err:
        st.error(format_db_error(err))
        return

    tab_search, tab_create, tab_edit, tab_delete = st.tabs(["조회", "등록", "수정", "삭제"])

    with tab_search:
        _render_search_tab()
    with tab_create:
        _render_create_tab()
    with tab_edit:
        _render_edit_tab(all_clubs_df)
    with tab_delete:
        _render_delete_tab(all_clubs_df)
