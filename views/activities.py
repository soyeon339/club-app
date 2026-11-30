"""활동 관리 화면 (F-13 ~ F-14)."""

from datetime import date

import pandas as pd
import streamlit as st

from db import (
    delete_activity,
    format_db_error,
    insert_activity,
    list_clubs_simple,
    search_activities,
    update_activity,
)


def _clean_text(value: str | None) -> str:
    """문자열 앞뒤 공백을 제거해 반환한다."""
    return (value or "").strip()


def _format_optional_str(value) -> str:
    """NULL 또는 빈 문자열을 '-'로 변환해 반환한다."""
    if pd.isna(value) or value is None or not str(value).strip():
        return "-"
    return str(value)


def _to_date(value) -> date:
    """날짜 값을 datetime.date 객체로 변환한다."""
    if isinstance(value, date):
        return value
    return pd.to_datetime(value).date()


def _format_activity_label(row: pd.Series) -> str:
    """수정·삭제 선택 목록용 활동 라벨 문자열을 만든다."""
    return f"[{row['club_name']}] {row['title']} ({row['act_date']})"


def _validate_activity_inputs(
    club_id: int | None,
    title: str,
    act_date: date | None,
    place: str,
    participants: int | None,
    description: str,
) -> list[str]:
    """활동 등록·수정 입력값을 검증해 오류 메시지 목록을 반환한다."""
    errors: list[str] = []

    if club_id is None:
        errors.append("주최 동아리를 선택해 주세요.")

    if not title:
        errors.append("활동명을 입력해 주세요.")
    elif len(title) > 100:
        errors.append("활동명은 100자 이내로 입력해 주세요.")

    if act_date is None:
        errors.append("활동일을 입력해 주세요.")

    if len(place) > 50:
        errors.append("장소는 50자 이내로 입력해 주세요.")

    if participants is None or participants < 0:
        errors.append("참여 인원은 0 이상의 정수로 입력해 주세요.")

    if len(description) > 255:
        errors.append("활동 내용은 255자 이내로 입력해 주세요.")

    return errors


def _render_activity_detail(row: pd.Series) -> None:
    """선택한 활동의 상세 정보를 카드 형태로 표시한다."""
    with st.container(border=True):
        st.markdown(f"**📅 활동 정보 — {row['title']}**")
        c1, c2, c3 = st.columns(3)
        c1.write(f"**활동ID:** {int(row['activity_id'])}")
        c1.write(f"**주최 동아리:** {row['club_name']}")
        c2.write(f"**활동일:** {row['act_date']}")
        c2.write(f"**장소:** {_format_optional_str(row['place'])}")
        c3.write(f"**참여 인원:** {int(row['participants'])}명")
        st.write(f"**활동 내용:** {_format_optional_str(row['description'])}")


def _render_search_tab(clubs_df: pd.DataFrame) -> None:
    """활동 조회 탭(동아리 및 기간 필터)을 렌더링한다."""
    st.subheader("활동 목록 조회")
    current_year = date.today().year
    default_start = date(current_year, 1, 1)
    default_end = date(current_year, 12, 31)

    c1, c2, c3 = st.columns([1.5, 1, 1])
    with c1:
        club_options: list[int | None] = [None] + [int(cid) for cid in clubs_df["club_id"].tolist()]
        club_name_map = {int(r["club_id"]): r["name"] for _, r in clubs_df.iterrows()}
        selected_club_id = st.selectbox(
            "동아리",
            options=club_options,
            format_func=lambda cid: "전체" if cid is None else club_name_map.get(cid, str(cid)),
            key="activity_search_club",
        )
    with c2:
        start_date = st.date_input("시작일", value=default_start, key="activity_search_start")
    with c3:
        end_date = st.date_input("종료일", value=default_end, key="activity_search_end")

    if start_date > end_date:
        st.warning("시작일은 종료일보다 이후일 수 없습니다.")
        return

    try:
        activities_df = search_activities(
            club_id=selected_club_id,
            start_date=start_date,
            end_date=end_date,
        )
    except Exception as err:
        st.error(format_db_error(err))
        return

    st.markdown(f"**검색 결과 총 {len(activities_df)}건**")
    if activities_df.empty:
        st.info("선택한 조건에 해당하는 활동 기록이 없습니다.")
        return

    display_df = activities_df.copy()
    display_df["place_disp"] = display_df["place"].apply(_format_optional_str)
    display_df["desc_disp"] = display_df["description"].apply(_format_optional_str)

    display_df = display_df[
        ["activity_id", "act_date", "club_name", "title", "place_disp", "participants", "desc_disp"]
    ].rename(
        columns={
            "activity_id": "활동ID",
            "act_date": "활동일",
            "club_name": "동아리명",
            "title": "활동명",
            "place_disp": "장소",
            "participants": "참여 인원",
            "desc_disp": "활동 내용",
        }
    )

    st.dataframe(display_df, use_container_width=True, hide_index=True)


def _render_create_tab(clubs_df: pd.DataFrame) -> None:
    """활동 등록 탭을 렌더링한다."""
    st.subheader("새 활동 등록")
    if clubs_df.empty:
        st.warning("등록된 동아리가 없습니다. 먼저 동아리를 등록해 주세요.")
        return

    club_ids = [int(cid) for cid in clubs_df["club_id"].tolist()]
    club_name_map = {int(r["club_id"]): r["name"] for _, r in clubs_df.iterrows()}

    with st.form("activity_create_form", clear_on_submit=False):
        c1, c2 = st.columns(2)
        with c1:
            club_id = st.selectbox(
                "주최 동아리 *",
                options=club_ids,
                format_func=lambda cid: club_name_map[cid],
            )
            title = st.text_input("활동명 *", max_chars=100, placeholder="예: 정기 알고리즘 세미나")
            act_date = st.date_input("활동일 *", value=date.today())
        with c2:
            place = st.text_input("장소 (선택)", max_chars=50, placeholder="예: 공학관 301호")
            participants = st.number_input("참여 인원 (0 이상) *", min_value=0, value=0, step=1)
        description = st.text_area("활동 내용 (선택)", max_chars=255, placeholder="활동 내용을 입력하세요.")

        submitted = st.form_submit_button("등록하기", type="primary")

    if not submitted:
        return

    clean_title = _clean_text(title)
    clean_place = _clean_text(place)
    clean_desc = _clean_text(description)
    part_val = int(participants) if participants is not None else None

    errors = _validate_activity_inputs(
        club_id=club_id,
        title=clean_title,
        act_date=act_date,
        place=clean_place,
        participants=part_val,
        description=clean_desc,
    )
    if errors:
        for msg in errors:
            st.error(msg)
        return

    try:
        insert_activity(
            club_id=club_id,
            title=clean_title,
            act_date=act_date,
            place=clean_place or None,
            participants=part_val,
            description=clean_desc or None,
        )
    except Exception as err:
        st.error(format_db_error(err))
        return

    st.session_state["activity_flash_success"] = f"'{clean_title}' 활동이 등록되었습니다."
    st.rerun()


def _render_edit_tab(clubs_df: pd.DataFrame, all_activities_df: pd.DataFrame) -> None:
    """활동 수정 탭을 렌더링한다."""
    st.subheader("활동 정보 수정")
    if all_activities_df.empty:
        st.info("수정할 활동이 없습니다.")
        return
    if clubs_df.empty:
        st.warning("등록된 동아리가 없습니다.")
        return

    activity_ids = [int(aid) for aid in all_activities_df["activity_id"].tolist()]
    label_map = {int(r["activity_id"]): _format_activity_label(r) for _, r in all_activities_df.iterrows()}

    selected_id = st.selectbox(
        "수정할 활동 선택",
        options=activity_ids,
        format_func=lambda aid: label_map[aid],
        key="activity_edit_target",
    )

    row = all_activities_df[all_activities_df["activity_id"] == selected_id].iloc[0]
    club_ids = [int(cid) for cid in clubs_df["club_id"].tolist()]
    club_name_map = {int(r["club_id"]): r["name"] for _, r in clubs_df.iterrows()}

    default_club_idx = club_ids.index(int(row["club_id"])) if int(row["club_id"]) in club_ids else 0
    default_date = _to_date(row["act_date"])
    default_place = "" if pd.isna(row["place"]) or row["place"] is None else str(row["place"])
    default_participants = int(row["participants"]) if not pd.isna(row["participants"]) else 0
    default_desc = "" if pd.isna(row["description"]) or row["description"] is None else str(row["description"])

    with st.form(f"activity_edit_form_{selected_id}"):
        c1, c2 = st.columns(2)
        with c1:
            club_id = st.selectbox(
                "주최 동아리 *",
                options=club_ids,
                index=default_club_idx,
                format_func=lambda cid: club_name_map[cid],
                key=f"act_edit_club_{selected_id}",
            )
            title = st.text_input(
                "활동명 *",
                value=str(row["title"]),
                max_chars=100,
                key=f"act_edit_title_{selected_id}",
            )
            act_date = st.date_input(
                "활동일 *",
                value=default_date,
                key=f"act_edit_date_{selected_id}",
            )
        with c2:
            place = st.text_input(
                "장소 (선택)",
                value=default_place,
                max_chars=50,
                key=f"act_edit_place_{selected_id}",
            )
            participants = st.number_input(
                "참여 인원 (0 이상) *",
                min_value=0,
                value=default_participants,
                step=1,
                key=f"act_edit_participants_{selected_id}",
            )
        description = st.text_area(
            "활동 내용 (선택)",
            value=default_desc,
            max_chars=255,
            key=f"act_edit_desc_{selected_id}",
        )

        submitted = st.form_submit_button("수정하기", type="primary")

    if not submitted:
        return

    clean_title = _clean_text(title)
    clean_place = _clean_text(place)
    clean_desc = _clean_text(description)
    part_val = int(participants) if participants is not None else None

    errors = _validate_activity_inputs(
        club_id=club_id,
        title=clean_title,
        act_date=act_date,
        place=clean_place,
        participants=part_val,
        description=clean_desc,
    )
    if errors:
        for msg in errors:
            st.error(msg)
        return

    try:
        update_activity(
            activity_id=selected_id,
            club_id=club_id,
            title=clean_title,
            act_date=act_date,
            place=clean_place or None,
            participants=part_val,
            description=clean_desc or None,
        )
    except Exception as err:
        st.error(format_db_error(err))
        return

    st.session_state["activity_flash_success"] = f"'{clean_title}' 활동 정보가 수정되었습니다."
    st.rerun()


def _render_delete_tab(all_activities_df: pd.DataFrame) -> None:
    """활동 삭제 탭을 렌더링한다."""
    st.subheader("활동 삭제")
    if all_activities_df.empty:
        st.info("삭제할 활동이 없습니다.")
        return

    activity_ids = [int(aid) for aid in all_activities_df["activity_id"].tolist()]
    label_map = {int(r["activity_id"]): _format_activity_label(r) for _, r in all_activities_df.iterrows()}

    selected_id = st.selectbox(
        "삭제할 활동 선택",
        options=activity_ids,
        format_func=lambda aid: label_map[aid],
        key="activity_delete_target",
    )

    row = all_activities_df[all_activities_df["activity_id"] == selected_id].iloc[0]
    _render_activity_detail(row)

    confirm_key = "activity_delete_confirm_id"
    if st.session_state.get(confirm_key) != selected_id:
        if st.button("활동 삭제", type="secondary", key=f"act_delete_ask_{selected_id}"):
            st.session_state[confirm_key] = selected_id
            st.rerun()
        return

    st.warning("⚠️ 선택한 활동을 삭제하시겠습니까? 삭제 후에는 되돌릴 수 없습니다.")
    c1, c2, _ = st.columns([1, 1, 4])
    with c1:
        if st.button("취소", key=f"act_delete_cancel_{selected_id}"):
            st.session_state.pop(confirm_key, None)
            st.rerun()
    with c2:
        if st.button("삭제하기", type="primary", key=f"act_delete_confirm_{selected_id}"):
            try:
                delete_activity(selected_id)
            except Exception as err:
                st.error(format_db_error(err))
                return
            st.session_state.pop(confirm_key, None)
            st.session_state["activity_flash_success"] = f"'{row['title']}' 활동이 삭제되었습니다."
            st.rerun()


def render() -> None:
    """활동 관리 화면(조회·등록·수정·삭제)을 렌더링한다."""
    st.title("📅 활동 관리")
    st.caption("동아리별 활동 내역을 기간별로 조회하고 등록·수정·삭제할 수 있습니다.")

    flash_msg = st.session_state.pop("activity_flash_success", None)
    if flash_msg:
        st.success(flash_msg)

    try:
        clubs_df = list_clubs_simple()
        all_activities_df = search_activities()
    except Exception as err:
        st.error(format_db_error(err))
        return

    tab_search, tab_create, tab_edit, tab_delete = st.tabs(["조회", "등록", "수정", "삭제"])

    with tab_search:
        _render_search_tab(clubs_df)
    with tab_create:
        _render_create_tab(clubs_df)
    with tab_edit:
        _render_edit_tab(clubs_df, all_activities_df)
    with tab_delete:
        _render_delete_tab(all_activities_df)
