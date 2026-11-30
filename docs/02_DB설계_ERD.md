# 02. 데이터베이스 설계 — 동아리 관리 시스템

## 1. ERD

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

> 보고서용 그림: 위 코드를 https://mermaid.live 에 붙여넣으면 ERD 이미지가 나와요(PNG/SVG 다운로드 가능).
> dbdiagram.io를 쓰려면 이 문서 맨 아래 "dbdiagram.io용 코드"를 붙여넣으면 됩니다.

## 2. 관계 정리

| 관계 | 부모 | 자식 | FK | 삭제 규칙 | 의미 |
|---|---|---|---|---|---|
| 1 : N | club | member | member.club_id → club.club_id | RESTRICT | 한 동아리에 여러 회원 |
| 1 : N | club | activity | activity.club_id → club.club_id | RESTRICT | 한 동아리가 여러 활동 |

- 과제 조건 확인: 테이블 3개(2~5개 ✔), 모든 테이블에 PK ✔, FK 2개(1개 이상 ✔), 1:N 관계 2개(1개 이상 ✔), 샘플 데이터 club 10 / member 30 / activity 20건(10건 이상 ✔)

## 3. 테이블 정의서

### club (동아리)
| 컬럼 | 타입 | 제약 | 설명 |
|---|---|---|---|
| club_id | INT | PK, AUTO_INCREMENT | 동아리ID |
| name | VARCHAR(50) | NOT NULL, UNIQUE | 동아리명 |
| category | VARCHAR(20) | NOT NULL | 학술/체육/문화예술/봉사/취미 |
| room | VARCHAR(30) | NULL | 동아리방 위치 |
| founded_year | INT | NULL | 창립연도 |
| description | VARCHAR(255) | NULL | 소개 |
| created_at | DATETIME | NOT NULL, 기본값 현재시각 | 등록일시 |

### member (회원)
| 컬럼 | 타입 | 제약 | 설명 |
|---|---|---|---|
| member_id | INT | PK, AUTO_INCREMENT | 회원ID |
| club_id | INT | NOT NULL, FK → club | 소속 동아리 |
| student_no | VARCHAR(9) | NOT NULL, UNIQUE | 학번 9자리 |
| name | VARCHAR(30) | NOT NULL | 이름 |
| major | VARCHAR(50) | NOT NULL | 전공 |
| grade | TINYINT | NOT NULL | 학년(1~4, 앱에서 검사) |
| phone | VARCHAR(13) | NULL | 010-0000-0000 |
| role | VARCHAR(10) | NOT NULL, 기본값 '회원' | 회장/부회장/총무/회원 |
| joined_at | DATE | NOT NULL | 가입일 |

### activity (활동)
| 컬럼 | 타입 | 제약 | 설명 |
|---|---|---|---|
| activity_id | INT | PK, AUTO_INCREMENT | 활동ID |
| club_id | INT | NOT NULL, FK → club | 주최 동아리 |
| title | VARCHAR(100) | NOT NULL | 활동명 |
| act_date | DATE | NOT NULL | 활동일 |
| place | VARCHAR(50) | NULL | 장소 |
| participants | INT | NOT NULL, 기본값 0 | 참여 인원 |
| description | VARCHAR(255) | NULL | 활동 내용 |

## 4. 정규화 검토

처음에는 모든 정보를 하나의 표로 관리한다고 가정하고, 단계별로 나눠 가는 과정을 정리했다.

**[비정규형] 하나의 표에 모두 기록**

`동아리기록(동아리명, 분야, 동아리방, 회원들(학번·이름·전공…), 활동들(활동명·날짜…))`
→ 한 칸에 회원 여러 명, 활동 여러 개가 반복해서 들어간다.

**[1NF] 반복 그룹 제거 — 모든 칸에 값이 하나만 들어가게**

반복되는 회원과 활동을 행으로 펼쳤다. 그러면 회원 한 명, 활동 하나가 늘 때마다 동아리명·분야·동아리방이 계속 반복되고, 회원과 활동이 서로 상관없이 곱해져서(회원 3명 × 활동 2건 = 6행) 데이터가 크게 늘어난다. 그래서 회원과 활동을 서로 다른 표로 나눴다.

**[2NF] 부분 함수 종속 제거**

`회원표(동아리명, 학번, 이름, 전공, 학년, 동아리방, 분야)`의 기본키를 (동아리명, 학번)으로 보면, 이름·전공·학년은 학번에만, 동아리방·분야는 동아리명에만 종속된다(부분 종속). 그래서 동아리 정보는 `club`, 학생 정보는 `member`로 나누고 회원은 학번 하나로 식별하게 했다.

**[3NF] 이행 함수 종속 제거**

`member(학번, 이름, 전공, 동아리명, 동아리방, 분야)`로 두면 `학번 → 동아리명 → 동아리방, 분야`라는 이행 종속이 생긴다. 이 상태에서 동아리방이 바뀌면 그 동아리 회원 행을 전부 고쳐야 하고(갱신 이상), 회원이 한 명도 없는 신생 동아리는 등록할 수 없다(삽입 이상). 그래서 member에는 `club_id`(FK)만 남기고, 동아리 속성은 club 테이블에만 두었다. activity도 같은 이유로 `club_id`만 참조한다.

**[결과]** club, member, activity 세 테이블은 모두 기본키가 아닌 컬럼이 기본키에만 종속되므로 **3NF를 만족한다.**

> 검토 메모: 분야(category)를 별도 테이블로 뺄지도 검토했다. 하지만 분야는 이름 외에 다른 속성이 없어 이행 종속이 생기지 않으므로 3NF 위반이 아니다. 테이블 수를 늘리지 않고 앱에서 선택 목록(학술/체육/…)으로 값을 통제하기로 했다.

## 5. 무결성 설계

| 종류 | 적용 |
|---|---|
| 개체 무결성 | 모든 테이블에 PK (AUTO_INCREMENT) |
| 참조 무결성 | member.club_id, activity.club_id에 FK + ON DELETE RESTRICT → 소속 데이터가 있는 동아리는 삭제 불가 |
| 도메인 무결성 | NOT NULL, UNIQUE(동아리명, 학번), 기본값. 학년 범위·학번 형식·전화번호 형식은 입력 폼에서 검사 |

## 6. 설계상 한계와 개선 방향 (보고서 "개선 사항"에 활용)

- 현재는 학생 한 명이 한 동아리에만 소속된다. 여러 동아리 가입을 허용하려면 `student(학생)` 테이블과 `club_member(가입)` 연결 테이블을 두어 학생–동아리를 **N:M 관계**로 바꿔야 한다.
- 활동 참여자를 사람 단위로 기록하려면 `activity_participant(활동ID, 회원ID)` 연결 테이블이 필요하다.

---

### dbdiagram.io용 코드

```
Table club {
  club_id int [pk, increment]
  name varchar(50) [not null, unique]
  category varchar(20) [not null]
  room varchar(30)
  founded_year int
  description varchar(255)
  created_at datetime [not null]
}

Table member {
  member_id int [pk, increment]
  club_id int [not null, ref: > club.club_id]
  student_no varchar(9) [not null, unique]
  name varchar(30) [not null]
  major varchar(50) [not null]
  grade tinyint [not null]
  phone varchar(13)
  role varchar(10) [not null]
  joined_at date [not null]
}

Table activity {
  activity_id int [pk, increment]
  club_id int [not null, ref: > club.club_id]
  title varchar(100) [not null]
  act_date date [not null]
  place varchar(50)
  participants int [not null]
  description varchar(255)
}
```
