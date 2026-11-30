# 🎓 동아리 관리 시스템 (Club Manager)

> **대학 "데이터베이스" 과목 과제** — Streamlit + TiDB Cloud(MySQL 호환)로 구현한 웹 데이터베이스 응용시스템

---

## 🔗 링크

| 항목 | URL |
|---|---|
| 배포 URL | https://club-manager-soyeon.streamlit.app |
| GitHub 저장소 | https://github.com/soyeon339/club-app |

---

## 📌 프로젝트 소개

교내 **동아리**, **소속 회원**, **동아리 활동** 기록을 한 곳에서 검색·등록·수정·삭제(CRUD)할 수 있는 웹 시스템입니다.

- **개발 도구**: Google Antigravity 2.0 (AI 에이전트 기반 개발)
- **데이터베이스**: TiDB Cloud Starter (MySQL 호환 클라우드 DB)
- **UI 프레임워크**: Streamlit (Python)
- **배포**: GitHub → Streamlit Community Cloud (공개 URL)

---

## ✨ 주요 기능

### 🏠 홈 대시보드
- 전체 동아리 수 / 회원 수 / 활동 수 지표 카드
- 분야별 동아리 수 막대 차트
- 최근 활동 5건 목록 (동아리명 포함)

### 👥 회원 관리 (F-01 ~ F-08)
- **복합 검색**: 이름·학번·전공 키워드 + 소속 동아리·학년·직책 조건 조합 검색
- **상세 보기**: 목록 행 클릭 또는 선택으로 회원 전체 정보 표시
- **등록·수정**: 입력값 검증 — 학번 9자리 숫자, 학년 1~4, 연락처 `010-0000-0000` 형식, 미래 가입일 불가, 학번 중복 검사 (수정 시 자기 자신 제외)
- **삭제**: 미리보기 → 2단계 확인 (실수 삭제 방지)

### 🏫 동아리 관리 (F-09 ~ F-12)
- **집계 조회**: 동아리별 회원 수·활동 수 (`LEFT JOIN + GROUP BY`, 회원 0명 동아리도 표시)
- **등록·수정**: 동아리명 중복 검사, 창립연도 1950~올해 범위 검증
- **삭제 이중 보호**: 소속 회원·활동 기록이 있으면 삭제 버튼 비활성화 + 안내 문구, DB `ON DELETE RESTRICT`로 추가 차단

### 📅 활동 관리 (F-13 ~ F-14)
- **기간·동아리 조회**: 시작일~종료일 + 동아리 선택 필터 (기본: 올해 1/1~12/31)
- **등록·수정·삭제**: 동아리·활동명·활동일 필수, 참여 인원 0 이상 정수 검증

### 🔒 무결성 처리 (N-03 ~ N-05)
- 모든 SQL은 파라미터 바인딩(`:name` 형식)으로 SQL 인젝션 방지
- MySQL 오류 코드(`1062` 중복, `1451` FK 삭제 제한, `1452` FK 없는 참조, 연결 오류)를 한국어 안내 메시지로 변환
- 조회 캐시 비활성화(`ttl=0`) → 등록·수정·삭제 결과 즉시 반영

---

## 🛠️ 기술 스택

| 구분 | 기술 | 역할 |
|---|---|---|
| AI 개발 도구 | Antigravity 2.0 | 명세 기반 애플리케이션 설계·구현 |
| 데이터베이스 | TiDB Cloud Starter (MySQL 호환) | 클라우드 관계형 DB, TLS 보안 연결 |
| 웹 프레임워크 | Streamlit 1.40 이상 | Python 기반 대화형 웹 UI |
| DB 연동 | SQLAlchemy 2.x + PyMySQL + certifi | 파라미터 바인딩 SQL 실행, SSL 인증 |
| 형상 관리 | GitHub | 소스 코드 버전 관리 |
| 배포 | Streamlit Community Cloud | 공개 URL 호스팅 |

---

## 🗄️ DB 구조

### 테이블 목록

| 테이블 | 설명 | 주요 제약 |
|---|---|---|
| `club` | 동아리 정보 | `name` UNIQUE, `category` NOT NULL |
| `member` | 소속 회원 정보 | `student_no` UNIQUE, FK → `club` (RESTRICT) |
| `activity` | 동아리 활동 기록 | FK → `club` (RESTRICT) |

### 관계 (ERD)

```mermaid
erDiagram
    CLUB ||--o{ MEMBER : "소속(1:N)"
    CLUB ||--o{ ACTIVITY : "주최(1:N)"

    CLUB {
        INT club_id PK "동아리ID"
        VARCHAR name UK "동아리명"
        VARCHAR category "분야"
        VARCHAR room "동아리방"
        INT founded_year "창립연도"
        VARCHAR description "소개"
        DATETIME created_at "등록일시"
    }
    MEMBER {
        INT member_id PK "회원ID"
        INT club_id FK "소속 동아리"
        VARCHAR student_no UK "학번"
        VARCHAR name "이름"
        VARCHAR major "전공"
        TINYINT grade "학년"
        VARCHAR phone "연락처"
        VARCHAR role "직책"
        DATE joined_at "가입일"
    }
    ACTIVITY {
        INT activity_id PK "활동ID"
        INT club_id FK "주최 동아리"
        VARCHAR title "활동명"
        DATE act_date "활동일"
        VARCHAR place "장소"
        INT participants "참여 인원"
        VARCHAR description "활동 내용"
    }
```

- `club → member` : 1:N (동아리 1개에 회원 여러 명)
- `club → activity` : 1:N (동아리 1개가 여러 활동 주최)
- 두 FK 모두 `ON DELETE RESTRICT` — 소속 데이터가 있는 동아리는 삭제 불가

---

## 📂 폴더 구조

```
club-app/
├── app.py                  # 진입점: 페이지 설정, 사이드바 메뉴, 라우팅
├── db.py                   # DB 연결과 모든 SQL 함수 (뷰 파일에 SQL 없음)
├── views/
│   ├── home.py             # 홈 대시보드 (F-15)
│   ├── members.py          # 회원 관리 (F-01~F-08)
│   ├── clubs.py            # 동아리 관리 (F-09~F-12)
│   ├── activities.py       # 활동 관리 (F-13~F-14)
│   └── about.py            # 소개 + ERD (F-16)
├── requirements.txt
├── README.md
├── .gitignore
├── .streamlit/
│   ├── secrets.toml        # 실제 접속 정보 — 커밋 금지
│   └── secrets.toml.example
├── docs/
│   ├── 01_요구사항_명세.md
│   ├── 02_DB설계_ERD.md
│   └── 03_작업기록.md
└── sql/
    ├── schema.sql          # 테이블 생성 DDL
    ├── sample_data.sql     # 샘플 데이터 (club 10 / member 30 / activity 20)
    └── check_queries.sql
```

---

## 🚀 로컬 실행 방법

### 사전 준비
- Python 3.11 이상
- TiDB Cloud Starter 클러스터 (또는 MySQL 호환 DB)

### 1. 저장소 클론 및 가상환경 생성

```bash
git clone <저장소 URL>
cd club-app

# 가상환경 생성 및 활성화 (Windows PowerShell)
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1

# macOS / Linux
python3 -m venv .venv
source .venv/bin/activate
```

### 2. 패키지 설치

```bash
pip install -r requirements.txt
```

### 3. DB 접속 정보 설정

`.streamlit/secrets.toml.example`을 복사해 `.streamlit/secrets.toml`을 만들고, TiDB Cloud 콘솔의 Connect 화면에서 얻은 값으로 채웁니다.

```bash
# Windows
copy .streamlit\secrets.toml.example .streamlit\secrets.toml

# macOS / Linux
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
```

```toml
# .streamlit/secrets.toml (예시 형식)
[connections.tidb]
dialect = "mysql"
driver = "pymysql"
host = "gateway01.ap-northeast-1.prod.aws.tidbcloud.com"
port = 4000
database = "clubdb"
username = "xxxxxxxx.root"
password = "your_password"
query = { charset = "utf8mb4" }
```

> ⚠️ `secrets.toml`은 `.gitignore`에 등록되어 있어 GitHub에 올라가지 않습니다.

### 4. 앱 실행

```bash
streamlit run app.py
```

브라우저에서 `http://localhost:8501`로 접속합니다.

---

## 🗃️ DB 초기화 방법

TiDB Cloud 콘솔 **SQL Editor**에서 아래 순서대로 실행합니다.

> ⚠️ `schema.sql`에는 `DROP TABLE IF EXISTS`가 포함되어 있어, 재실행 시 기존 데이터가 모두 삭제됩니다.

```sql
-- 1단계: 테이블 생성 (sql/schema.sql 전체 붙여넣기)
-- 2단계: 샘플 데이터 삽입 (sql/sample_data.sql 전체 붙여넣기)
```

샘플 데이터 기준: **동아리 10개 / 회원 30명 / 활동 20건**

---

## 📄 라이선스

본 프로젝트는 대학 수업 과제용으로 작성된 교육 목적 코드입니다.
