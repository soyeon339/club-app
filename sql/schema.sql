-- =====================================================================
-- 동아리 관리 시스템 - 테이블 생성 스크립트
-- 대상 DB : TiDB Cloud Starter (MySQL 호환 → MySQL 문법 사용)
-- 실행 위치: TiDB Cloud 콘솔 > SQL Editor  (위에서부터 순서대로 전체 실행)
-- 주의    : DROP 문이 있으므로 다시 실행하면 기존 데이터가 모두 지워짐
-- =====================================================================

CREATE DATABASE IF NOT EXISTS clubdb;
USE clubdb;

-- 자식 테이블부터 삭제 (FK 때문에 순서 중요)
DROP TABLE IF EXISTS activity;
DROP TABLE IF EXISTS member;
DROP TABLE IF EXISTS club;

-- ---------------------------------------------------------------------
-- 1) club : 동아리 (부모 테이블)
-- ---------------------------------------------------------------------
CREATE TABLE club (
  club_id      INT           NOT NULL AUTO_INCREMENT COMMENT '동아리ID(PK)',
  name         VARCHAR(50)   NOT NULL                COMMENT '동아리명(중복 불가)',
  category     VARCHAR(20)   NOT NULL                COMMENT '분야: 학술/체육/문화예술/봉사/취미',
  room         VARCHAR(30)   NULL                    COMMENT '동아리방 위치',
  founded_year INT           NULL                    COMMENT '창립연도',
  description  VARCHAR(255)  NULL                    COMMENT '소개',
  created_at   DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '등록일시',
  PRIMARY KEY (club_id),
  UNIQUE KEY uk_club_name (name)
) DEFAULT CHARSET = utf8mb4 /*T![auto_id_cache] AUTO_ID_CACHE=1 */;

-- ---------------------------------------------------------------------
-- 2) member : 회원 (club 1 : N member)
-- ---------------------------------------------------------------------
CREATE TABLE member (
  member_id    INT           NOT NULL AUTO_INCREMENT COMMENT '회원ID(PK)',
  club_id      INT           NOT NULL                COMMENT '소속 동아리(FK → club)',
  student_no   VARCHAR(9)    NOT NULL                COMMENT '학번 9자리(중복 불가)',
  name         VARCHAR(30)   NOT NULL                COMMENT '이름',
  major        VARCHAR(50)   NOT NULL                COMMENT '전공',
  grade        TINYINT       NOT NULL                COMMENT '학년 1~4',
  phone        VARCHAR(13)   NULL                    COMMENT '연락처 010-0000-0000',
  role         VARCHAR(10)   NOT NULL DEFAULT '회원' COMMENT '직책: 회장/부회장/총무/회원',
  joined_at    DATE          NOT NULL                COMMENT '가입일',
  PRIMARY KEY (member_id),
  UNIQUE KEY uk_member_student_no (student_no),
  KEY idx_member_club (club_id),
  CONSTRAINT fk_member_club FOREIGN KEY (club_id)
    REFERENCES club (club_id)
    ON DELETE RESTRICT        -- 회원이 있는 동아리는 삭제 불가
    ON UPDATE CASCADE
) DEFAULT CHARSET = utf8mb4 /*T![auto_id_cache] AUTO_ID_CACHE=1 */;

-- ---------------------------------------------------------------------
-- 3) activity : 활동 (club 1 : N activity)
-- ---------------------------------------------------------------------
CREATE TABLE activity (
  activity_id  INT           NOT NULL AUTO_INCREMENT COMMENT '활동ID(PK)',
  club_id      INT           NOT NULL                COMMENT '주최 동아리(FK → club)',
  title        VARCHAR(100)  NOT NULL                COMMENT '활동명',
  act_date     DATE          NOT NULL                COMMENT '활동일',
  place        VARCHAR(50)   NULL                    COMMENT '장소',
  participants INT           NOT NULL DEFAULT 0      COMMENT '참여 인원',
  description  VARCHAR(255)  NULL                    COMMENT '활동 내용',
  PRIMARY KEY (activity_id),
  KEY idx_activity_club (club_id),
  KEY idx_activity_date (act_date),
  CONSTRAINT fk_activity_club FOREIGN KEY (club_id)
    REFERENCES club (club_id)
    ON DELETE RESTRICT        -- 활동 기록이 있는 동아리는 삭제 불가
    ON UPDATE CASCADE
) DEFAULT CHARSET = utf8mb4 /*T![auto_id_cache] AUTO_ID_CACHE=1 */;

-- 참고
-- * /*T![auto_id_cache] AUTO_ID_CACHE=1 */ 는 TiDB 전용 옵션으로, ID가 1,2,3… 순서대로
--   붙도록 해 줌 (없으면 TiDB 특성상 새로 추가한 행의 ID가 30001처럼 크게 튈 수 있음).
--   일반 MySQL에서는 주석으로 처리되어 무시됨.
-- * 학년 1~4, 학번 형식, 전화번호 형식 같은 값 검사는 웹 앱(입력 폼)에서 처리함.
