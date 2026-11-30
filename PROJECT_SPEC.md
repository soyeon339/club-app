# PROJECT_SPEC — 동아리 관리 시스템 (AI 에이전트용 개발 명세)

> 이 문서는 AI 코딩 에이전트(Google Antigravity)가 읽고 따라야 하는 **개발 기준 문서**입니다.
> 코드를 만들거나 고치기 전에 이 문서와 `docs/`, `sql/` 폴더를 먼저 읽으세요.
> 이 문서와 다르게 구현해야 할 이유가 있으면, 바꾸기 전에 먼저 사용자에게 제안하고 승인을 받으세요.

## 1. 프로젝트 요약

- 교내 동아리(club), 회원(member), 활동(activity)을 관리하는 **웹 데이터베이스 응용시스템**
- 대학 "데이터베이스" 과목 과제. 필수 기능: **검색·추가·수정·삭제(CRUD)**
- 최종 결과물: GitHub 저장소 + Streamlit Community Cloud 공개 URL

## 2. 참고 문서 (반드시 먼저 읽기)

| 파일 | 내용 |
|---|---|
| `docs/01_요구사항_명세.md` | 기능 요구사항 F-01~F-16, 비기능 요구사항 N-01~N-06 |
| `docs/02_DB설계_ERD.md` | ERD, 테이블 정의서, 관계, 정규화 |
| `sql/schema.sql` | 실제 테이블 구조 (**이미 DB에 생성되어 있음 — 변경 금지**) |
| `sql/sample_data.sql` | 이미 들어가 있는 샘플 데이터 |

## 3. 기술 스택 (고정)

- Python 3.11 이상
- `streamlit` (1.40 이상), `SQLAlchemy` (2.x), `PyMySQL`, `certifi`, `pandas`
- DB: **TiDB Cloud Starter** — MySQL 호환이므로 **MySQL 문법**으로 SQL 작성 (SQLite 문법 아님)
- ORM 모델 클래스 만들지 말 것. **SQL 문을 직접 작성**하고 `sqlalchemy.text()`로 실행 (보고서에 SQL을 보여줘야 함)

## 4. 폴더 구조 (목표)

```
club-app/
├─ app.py                  # 진입점: 페이지 설정, 사이드바 메뉴, 페이지 라우팅
├─ db.py                   # DB 연결과 모든 SQL 함수 (화면 코드에 SQL 쓰지 말 것)
├─ views/
│  ├─ home.py              # 대시보드 (F-15)
│  ├─ members.py           # 회원 조회/등록/수정/삭제 (F-01~F-08)
│  ├─ clubs.py             # 동아리 관리 (F-09~F-12)
│  ├─ activities.py        # 활동 관리 (F-13~F-14)
│  └─ about.py             # 소개 + ERD (F-16)
├─ requirements.txt
├─ README.md
├─ .gitignore              # 이미 있음 (.streamlit/secrets.toml 제외 설정됨)
├─ .streamlit/
│  ├─ secrets.toml         # 실제 접속 정보 — 절대 커밋 금지, 코드에서 읽기만
│  └─ secrets.toml.example # 형식 예시 (커밋 O)
├─ docs/  sql/  prompts/   # 설계 자료 (수정하지 말 것)
```

## 5. DB 연결 규칙 (검증된 방식 — 그대로 사용)

`.streamlit/secrets.toml`의 `[connections.tidb]` 섹션을 `st.connection`으로 읽는다.
TiDB Cloud Starter는 **TLS 연결이 필수**이므로 `certifi` CA 번들을 `connect_args`로 넘긴다
(Windows·Mac·리눅스·Streamlit Cloud 어디서나 동작).

```python
# db.py (핵심 부분)
import certifi
import streamlit as st
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, OperationalError

def get_conn():
    return st.connection(
        "tidb",
        type="sql",
        pool_pre_ping=True,      # 끊긴 연결 자동 재연결 (무료 클러스터 절전 대비)
        pool_recycle=300,
        connect_args={"ssl": {"ca": certifi.where()}},
    )

# 조회: 항상 ttl=0 (캐시 끄기 → 수정/삭제 결과가 바로 보이도록)
def fetch_df(sql: str, params: dict | None = None):
    return get_conn().query(sql, params=params or {}, ttl=0)

# 변경(INSERT/UPDATE/DELETE): session + text() + commit
def execute(sql: str, params: dict | None = None) -> int:
    conn = get_conn()
    with conn.session as s:
        result = s.execute(text(sql), params or {})
        s.commit()
        return result.rowcount
```

**MySQL 오류 코드 → 사용자 메시지** (IntegrityError의 `e.orig.args[0]`)

| 코드 | 상황 | 화면 메시지 예 |
|---|---|---|
| 1062 | UNIQUE 중복 (학번, 동아리명) | "이미 등록된 학번입니다." |
| 1451 | FK 때문에 부모 삭제 불가 | "소속 회원 또는 활동 기록이 있어 삭제할 수 없습니다." |
| 1452 | 존재하지 않는 동아리 참조 | "선택한 동아리가 존재하지 않습니다." |
| OperationalError | 연결 실패 | "데이터베이스에 연결할 수 없습니다. 잠시 후 다시 시도해 주세요." |

## 6. 코딩 규칙

1. **SQL은 전부 파라미터 바인딩** (`:name` 형식). f-string이나 `+`로 SQL에 값 넣기 금지.
   - LIKE 검색: `WHERE m.name LIKE :kw` + `{"kw": f"%{keyword}%"}`
2. SQL은 `db.py` 함수로만 실행하고, 화면 파일(views/)에는 SQL을 쓰지 않는다.
3. 화면 문구, 버튼, 메시지, 표 컬럼명은 **모두 한국어**. (예: `student_no` → "학번")
4. 성공 시 `st.success` 후 화면 새로고침(`st.rerun()`), 실패 시 `st.error`로 안내. 파이썬 오류 원문(traceback)을 사용자에게 그대로 보여주지 말 것.
5. DB 접속 정보(host, user, password)를 코드에 직접 쓰지 말 것. `st.secrets`로만 읽는다.
6. 테이블 구조(`sql/schema.sql`) 변경 금지. 필요하면 먼저 제안할 것.
7. 함수마다 짧은 한국어 docstring을 단다 (보고서 작성과 코드 이해를 위해).

## 7. 화면 명세

### 공통 레이아웃
- `st.set_page_config(page_title="동아리 관리 시스템", page_icon="🎓", layout="wide")`
- 사이드바 메뉴: **🏠 홈 / 👥 회원 관리 / 🏫 동아리 관리 / 📅 활동 관리 / ℹ️ 소개**
- 각 관리 화면은 `st.tabs`로 **조회 · 등록 · 수정 · 삭제** 탭을 둔다.

### 🏠 홈 (F-15)
- 지표 카드 3개(`st.metric`): 전체 동아리 수 / 전체 회원 수 / 전체 활동 수
- 분야별 동아리 수 막대 차트
- 최근 활동 5건 표 (활동일 내림차순, 동아리명 포함)

### 👥 회원 관리 (F-01~F-08)
- **조회 탭**
  - 검색 조건: 키워드 입력(이름/학번/전공), 동아리 선택(전체 + 동아리 목록), 학년(전체/1~4), 직책(전체/회장/부회장/총무/회원)
  - 결과: "검색 결과 총 N건" + 표(회원ID, 이름, 학번, 전공, 학년, 직책, 소속 동아리, 가입일) — member JOIN club
  - 표에서 행을 고르면(또는 selectbox) 아래에 상세 정보 표시
- **등록 탭** (`st.form`)
  - 입력: 소속 동아리(selectbox), 학번, 이름, 전공, 학년(selectbox 1~4), 연락처, 직책(selectbox), 가입일(date_input, 기본 오늘)
  - 검증: 필수값(동아리·학번·이름·전공·가입일), 학번 `^\d{9}$`, 연락처는 비워도 되지만 입력하면 `^010-\d{4}-\d{4}$`, 가입일은 오늘 이후 불가, 학번 중복(저장 전 조회 + 1062 처리 둘 다)
  - 오류는 어떤 항목이 왜 틀렸는지 각각 알려준다
- **수정 탭**
  - "이름 (학번) - 동아리명" 형식 selectbox로 회원 선택 → 기존 값이 채워진 폼 → [수정하기]
  - 검증은 등록과 동일. 학번을 바꾸는 경우 **자기 자신을 제외하고** 중복 검사
- **삭제 탭**
  - 회원 선택 → 정보 미리보기 → ⚠️ "선택한 회원을 삭제하시겠습니까?" → [취소] [삭제하기]
  - 확인 단계는 `st.dialog` 또는 session_state 2단계 버튼으로 구현 (실수로 바로 지워지지 않게)

### 🏫 동아리 관리 (F-09~F-12)
- **조회**: 동아리명 키워드 + 분야 필터, 표에 **회원 수·활동 수 집계** 포함 (LEFT JOIN + GROUP BY — 회원 0명인 동아리도 나와야 함)
- **등록/수정**: 동아리명(필수, 중복 불가), 분야(selectbox: 학술/체육/문화예술/봉사/취미), 동아리방, 창립연도(1950~올해), 소개
- **삭제**: 삭제 전 소속 회원 수·활동 수를 조회해서 하나라도 있으면 버튼을 비활성화하고
  "회원 N명, 활동 M건이 있어 삭제할 수 없습니다. 먼저 회원·활동을 정리하세요." 안내.
  DB의 FK(ON DELETE RESTRICT)도 막아 주지만, 앱에서 먼저 안내하는 **이중 보호**로 만든다.

### 📅 활동 관리 (F-13~F-14)
- **조회**: 동아리 선택(전체 포함) + 기간(시작일~종료일, 기본: 올해 1/1~12/31) → 활동일순 표
- **등록/수정**: 동아리(필수), 활동명(필수), 활동일(필수), 장소, 참여 인원(0 이상 정수), 활동 내용
- **삭제**: 확인 후 삭제

### ℹ️ 소개 (F-16)
- 시스템 소개, 사용 기술(Antigravity 2.0 / TiDB Cloud / Streamlit / GitHub / Streamlit Community Cloud)
- 테이블 구조를 `st.graphviz_chart`로 표시 (club → member, club → activity, 1:N 표시)

## 8. requirements.txt

```
streamlit>=1.40
SQLAlchemy>=2.0
PyMySQL>=1.1
certifi
pandas
```

## 9. 완료 기준 (Definition of Done)

- [ ] `streamlit run app.py`로 로컬 실행 시 오류 없음
- [ ] 홈 화면에 동아리 10 / 회원 30 / 활동 20 (샘플 기준)이 표시됨
- [ ] 회원·동아리·활동 각각 검색·추가·수정·삭제가 실제 DB에 반영됨
- [ ] 중복 학번 등록, 회원 있는 동아리 삭제 시 친절한 오류 메시지
- [ ] 코드·커밋에 비밀번호 없음 (`git status`에 secrets.toml이 안 보여야 함)
- [ ] README.md에 소개, 기능, 테이블 구조, 로컬 실행 방법, 배포 URL 자리 포함
