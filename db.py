"""데이터베이스 연결 및 SQL 실행 함수 모음."""

import certifi
import pandas as pd
import streamlit as st
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, OperationalError, SQLAlchemyError


def get_conn():
    """TiDB Cloud 데이터베이스 연결 객체를 반환한다."""
    return st.connection(
        "tidb",
        type="sql",
        pool_pre_ping=True,
        pool_recycle=300,
        connect_args={"ssl": {"ca": certifi.where()}},
    )


def fetch_df(sql: str, params: dict | None = None) -> pd.DataFrame:
    """SELECT 쿼리를 캐시 없이(ttl=0) 실행해 DataFrame으로 반환한다."""
    return get_conn().query(sql, params=params or {}, ttl=0)


def execute(sql: str, params: dict | None = None) -> int:
    """INSERT, UPDATE, DELETE 쿼리를 실행하고 반영된 행 수를 반환한다."""
    conn = get_conn()
    with conn.session as session:
        result = session.execute(text(sql), params or {})
        session.commit()
        return result.rowcount


def format_db_error(err: Exception) -> str:
    """DB 예외를 사용자가 이해하기 쉬운 한국어 안내 메시지로 변환한다."""
    if isinstance(err, IntegrityError):
        orig = getattr(err, "orig", None)
        args = getattr(orig, "args", ())
        code = args[0] if len(args) > 0 else None
        detail = str(args[1]).lower() if len(args) > 1 else ""

        if code == 1062:
            if "student_no" in detail or "uk_member_student_no" in detail:
                return "이미 등록된 학번입니다."
            if "club" in detail or "uk_club_name" in detail or "name" in detail:
                return "이미 등록된 동아리명입니다."
            return "이미 등록된 중복 데이터입니다."
        if code == 1451:
            return "소속 회원 또는 활동 기록이 있어 삭제할 수 없습니다."
        if code == 1452:
            return "선택한 동아리가 존재하지 않습니다."
        return "데이터 무결성 제약 조건에 위배되어 처리할 수 없습니다."

    if isinstance(err, OperationalError):
        return "데이터베이스에 연결할 수 없습니다. 잠시 후 다시 시도해 주세요."

    if isinstance(err, SQLAlchemyError):
        return "데이터베이스 처리 중 오류가 발생했습니다. 잠시 후 다시 시도해 주세요."

    return "요청을 처리하는 중 오류가 발생했습니다. 잠시 후 다시 시도해 주세요."


def get_dashboard_counts() -> dict[str, int]:
    """홈 대시보드용 전체 동아리 수, 회원 수, 활동 수를 조회한다."""
    sql = """
        SELECT
            (SELECT COUNT(*) FROM club) AS club_count,
            (SELECT COUNT(*) FROM member) AS member_count,
            (SELECT COUNT(*) FROM activity) AS activity_count
    """
    df = fetch_df(sql)
    if df.empty:
        return {"club_count": 0, "member_count": 0, "activity_count": 0}
    row = df.iloc[0]
    return {
        "club_count": int(row["club_count"]),
        "member_count": int(row["member_count"]),
        "activity_count": int(row["activity_count"]),
    }


def get_club_counts_by_category() -> pd.DataFrame:
    """분야별 동아리 수를 집계해 반환한다."""
    sql = """
        SELECT
            category AS `분야`,
            COUNT(*) AS `동아리 수`
        FROM club
        GROUP BY category
        ORDER BY `동아리 수` DESC, `분야` ASC
    """
    return fetch_df(sql)


def get_recent_activities(limit: int = 5) -> pd.DataFrame:
    """최근 활동 목록을 활동일 내림차순으로 동아리명과 함께 조회한다."""
    sql = """
        SELECT
            a.act_date AS `활동일`,
            c.name AS `동아리명`,
            a.title AS `활동명`,
            COALESCE(a.place, '-') AS `장소`,
            a.participants AS `참여 인원`
        FROM activity AS a
        INNER JOIN club AS c ON a.club_id = c.club_id
        ORDER BY a.act_date DESC, a.activity_id DESC
        LIMIT :limit
    """
    return fetch_df(sql, {"limit": int(limit)})


def list_clubs_simple() -> pd.DataFrame:
    """선택 목록(드롭다운)에 사용할 동아리 ID와 동아리명을 조회한다."""
    sql = """
        SELECT
            club_id,
            name
        FROM club
        ORDER BY name ASC, club_id ASC
    """
    return fetch_df(sql)


def search_members(
    keyword: str = "",
    club_id: int | None = None,
    grade: int | None = None,
    role: str | None = None,
) -> pd.DataFrame:
    """검색 조건에 맞는 회원 목록을 소속 동아리명과 함께 조회한다."""
    conditions: list[str] = []
    params: dict[str, object] = {}

    kw = keyword.strip()
    if kw:
        conditions.append(
            "(m.name LIKE :kw OR m.student_no LIKE :kw OR m.major LIKE :kw)"
        )
        params["kw"] = f"%{kw}%"

    if club_id is not None:
        conditions.append("m.club_id = :club_id")
        params["club_id"] = int(club_id)

    if grade is not None:
        conditions.append("m.grade = :grade")
        params["grade"] = int(grade)

    if role:
        conditions.append("m.role = :role")
        params["role"] = role

    where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    sql = f"""
        SELECT
            m.member_id,
            m.club_id,
            m.student_no,
            m.name,
            m.major,
            m.grade,
            m.phone,
            m.role,
            c.name AS club_name,
            m.joined_at
        FROM member AS m
        INNER JOIN club AS c ON m.club_id = c.club_id
        {where_clause}
        ORDER BY m.member_id DESC
    """
    return fetch_df(sql, params)


def get_member_by_id(member_id: int) -> dict | None:
    """회원 ID로 회원 단건 상세 정보를 조회한다."""
    sql = """
        SELECT
            m.member_id,
            m.club_id,
            c.name AS club_name,
            m.student_no,
            m.name,
            m.major,
            m.grade,
            m.phone,
            m.role,
            m.joined_at
        FROM member AS m
        INNER JOIN club AS c ON m.club_id = c.club_id
        WHERE m.member_id = :member_id
    """
    df = fetch_df(sql, {"member_id": int(member_id)})
    if df.empty:
        return None
    return df.iloc[0].to_dict()


def exists_student_no(student_no: str, exclude_member_id: int | None = None) -> bool:
    """학번 중복 여부를 확인한다. 수정 시 자기 자신은 제외할 수 있다."""
    params: dict[str, object] = {"student_no": student_no}
    if exclude_member_id is None:
        sql = "SELECT COUNT(*) AS cnt FROM member WHERE student_no = :student_no"
    else:
        sql = """
            SELECT COUNT(*) AS cnt
            FROM member
            WHERE student_no = :student_no
              AND member_id <> :exclude_member_id
        """
        params["exclude_member_id"] = int(exclude_member_id)

    df = fetch_df(sql, params)
    return int(df.iloc[0]["cnt"]) > 0


def insert_member(
    club_id: int,
    student_no: str,
    name: str,
    major: str,
    grade: int,
    phone: str | None,
    role: str,
    joined_at,
) -> int:
    """새 회원을 등록하고 반영된 행 수를 반환한다."""
    sql = """
        INSERT INTO member (
            club_id, student_no, name, major, grade, phone, role, joined_at
        )
        VALUES (
            :club_id, :student_no, :name, :major, :grade, :phone, :role, :joined_at
        )
    """
    return execute(
        sql,
        {
            "club_id": int(club_id),
            "student_no": student_no,
            "name": name,
            "major": major,
            "grade": int(grade),
            "phone": phone,
            "role": role,
            "joined_at": joined_at,
        },
    )


def update_member(
    member_id: int,
    club_id: int,
    student_no: str,
    name: str,
    major: str,
    grade: int,
    phone: str | None,
    role: str,
    joined_at,
) -> int:
    """기존 회원 정보를 수정하고 반영된 행 수를 반환한다."""
    sql = """
        UPDATE member
        SET
            club_id = :club_id,
            student_no = :student_no,
            name = :name,
            major = :major,
            grade = :grade,
            phone = :phone,
            role = :role,
            joined_at = :joined_at
        WHERE member_id = :member_id
    """
    return execute(
        sql,
        {
            "member_id": int(member_id),
            "club_id": int(club_id),
            "student_no": student_no,
            "name": name,
            "major": major,
            "grade": int(grade),
            "phone": phone,
            "role": role,
            "joined_at": joined_at,
        },
    )


def delete_member(member_id: int) -> int:
    """회원을 삭제하고 반영된 행 수를 반환한다."""
    sql = "DELETE FROM member WHERE member_id = :member_id"
    return execute(sql, {"member_id": int(member_id)})


def is_fk_restrict_error(err: Exception) -> bool:
    """예외가 MySQL 외래키 삭제 제한(1451) 오류인지 판별한다."""
    if not isinstance(err, IntegrityError):
        return False
    orig = getattr(err, "orig", None)
    args = getattr(orig, "args", ())
    return len(args) > 0 and args[0] == 1451


def search_clubs(keyword: str = "", category: str | None = None) -> pd.DataFrame:
    """동아리 목록을 회원 수·활동 수 집계(LEFT JOIN + GROUP BY)와 함께 조회한다."""
    conditions: list[str] = []
    params: dict[str, object] = {}

    kw = keyword.strip()
    if kw:
        conditions.append("c.name LIKE :kw")
        params["kw"] = f"%{kw}%"

    if category:
        conditions.append("c.category = :category")
        params["category"] = category

    where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    sql = f"""
        SELECT
            c.club_id,
            c.name,
            c.category,
            c.room,
            c.founded_year,
            c.description,
            c.created_at,
            COUNT(DISTINCT m.member_id) AS member_count,
            COUNT(DISTINCT a.activity_id) AS activity_count
        FROM club AS c
        LEFT JOIN member AS m ON c.club_id = m.club_id
        LEFT JOIN activity AS a ON c.club_id = a.club_id
        {where_clause}
        GROUP BY
            c.club_id,
            c.name,
            c.category,
            c.room,
            c.founded_year,
            c.description,
            c.created_at
        ORDER BY c.club_id ASC
    """
    return fetch_df(sql, params)


def exists_club_name(name: str, exclude_club_id: int | None = None) -> bool:
    """동아리명 중복 여부를 확인한다. 수정 시 자기 자신은 제외할 수 있다."""
    params: dict[str, object] = {"name": name}
    if exclude_club_id is None:
        sql = "SELECT COUNT(*) AS cnt FROM club WHERE name = :name"
    else:
        sql = """
            SELECT COUNT(*) AS cnt
            FROM club
            WHERE name = :name
              AND club_id <> :exclude_club_id
        """
        params["exclude_club_id"] = int(exclude_club_id)

    df = fetch_df(sql, params)
    return int(df.iloc[0]["cnt"]) > 0


def get_club_dependency_counts(club_id: int) -> dict[str, int]:
    """동아리에 소속된 회원 수와 활동 기록 수를 조회한다."""
    sql = """
        SELECT
            (SELECT COUNT(*) FROM member WHERE club_id = :club_id) AS member_count,
            (SELECT COUNT(*) FROM activity WHERE club_id = :club_id) AS activity_count
    """
    df = fetch_df(sql, {"club_id": int(club_id)})
    if df.empty:
        return {"member_count": 0, "activity_count": 0}
    row = df.iloc[0]
    return {
        "member_count": int(row["member_count"]),
        "activity_count": int(row["activity_count"]),
    }


def insert_club(
    name: str,
    category: str,
    room: str | None,
    founded_year: int | None,
    description: str | None,
) -> int:
    """새 동아리를 등록하고 반영된 행 수를 반환한다."""
    sql = """
        INSERT INTO club (name, category, room, founded_year, description)
        VALUES (:name, :category, :room, :founded_year, :description)
    """
    return execute(
        sql,
        {
            "name": name,
            "category": category,
            "room": room,
            "founded_year": int(founded_year) if founded_year is not None else None,
            "description": description,
        },
    )


def update_club(
    club_id: int,
    name: str,
    category: str,
    room: str | None,
    founded_year: int | None,
    description: str | None,
) -> int:
    """기존 동아리 정보를 수정하고 반영된 행 수를 반환한다."""
    sql = """
        UPDATE club
        SET
            name = :name,
            category = :category,
            room = :room,
            founded_year = :founded_year,
            description = :description
        WHERE club_id = :club_id
    """
    return execute(
        sql,
        {
            "club_id": int(club_id),
            "name": name,
            "category": category,
            "room": room,
            "founded_year": int(founded_year) if founded_year is not None else None,
            "description": description,
        },
    )


def delete_club(club_id: int) -> int:
    """동아리를 삭제하고 반영된 행 수를 반환한다."""
    sql = "DELETE FROM club WHERE club_id = :club_id"
    return execute(sql, {"club_id": int(club_id)})


def search_activities(
    club_id: int | None = None,
    start_date=None,
    end_date=None,
) -> pd.DataFrame:
    """동아리 및 기간 조건에 맞는 활동 목록을 동아리명과 함께 조회한다."""
    conditions: list[str] = []
    params: dict[str, object] = {}

    if club_id is not None:
        conditions.append("a.club_id = :club_id")
        params["club_id"] = int(club_id)

    if start_date is not None:
        conditions.append("a.act_date >= :start_date")
        params["start_date"] = start_date

    if end_date is not None:
        conditions.append("a.act_date <= :end_date")
        params["end_date"] = end_date

    where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    sql = f"""
        SELECT
            a.activity_id,
            a.club_id,
            c.name AS club_name,
            a.title,
            a.act_date,
            a.place,
            a.participants,
            a.description
        FROM activity AS a
        INNER JOIN club AS c ON a.club_id = c.club_id
        {where_clause}
        ORDER BY a.act_date DESC, a.activity_id DESC
    """
    return fetch_df(sql, params)


def insert_activity(
    club_id: int,
    title: str,
    act_date,
    place: str | None,
    participants: int,
    description: str | None,
) -> int:
    """새 활동 기록을 등록하고 반영된 행 수를 반환한다."""
    sql = """
        INSERT INTO activity (
            club_id, title, act_date, place, participants, description
        )
        VALUES (
            :club_id, :title, :act_date, :place, :participants, :description
        )
    """
    return execute(
        sql,
        {
            "club_id": int(club_id),
            "title": title,
            "act_date": act_date,
            "place": place,
            "participants": int(participants),
            "description": description,
        },
    )


def update_activity(
    activity_id: int,
    club_id: int,
    title: str,
    act_date,
    place: str | None,
    participants: int,
    description: str | None,
) -> int:
    """기존 활동 기록을 수정하고 반영된 행 수를 반환한다."""
    sql = """
        UPDATE activity
        SET
            club_id = :club_id,
            title = :title,
            act_date = :act_date,
            place = :place,
            participants = :participants,
            description = :description
        WHERE activity_id = :activity_id
    """
    return execute(
        sql,
        {
            "activity_id": int(activity_id),
            "club_id": int(club_id),
            "title": title,
            "act_date": act_date,
            "place": place,
            "participants": int(participants),
            "description": description,
        },
    )


def delete_activity(activity_id: int) -> int:
    """활동 기록을 삭제하고 반영된 행 수를 반환한다."""
    sql = "DELETE FROM activity WHERE activity_id = :activity_id"
    return execute(sql, {"activity_id": int(activity_id)})
