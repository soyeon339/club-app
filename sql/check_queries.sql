-- =====================================================================
-- 동아리 관리 시스템 - 확인용 쿼리 (보고서 "주요 SQL" 항목에 활용)
-- TiDB SQL Editor에서 하나씩 실행해 보고 결과를 캡처해 두면 좋음
-- =====================================================================

USE clubdb;

-- [1] 1:N 관계 확인 - 회원 목록과 소속 동아리 (JOIN)
SELECT m.member_id, m.name, m.student_no, m.major, m.grade, m.role, c.name AS club_name
FROM member m
JOIN club c ON m.club_id = c.club_id
ORDER BY c.club_id, m.member_id;

-- [2] 키워드 검색 - 이름/학번/전공에 '공학'이 들어간 회원
SELECT m.name, m.student_no, m.major, c.name AS club_name
FROM member m
JOIN club c ON m.club_id = c.club_id
WHERE m.name LIKE '%공학%' OR m.student_no LIKE '%공학%' OR m.major LIKE '%공학%';

-- [3] 동아리별 회원 수·활동 수 집계 (LEFT JOIN + GROUP BY)
SELECT c.club_id, c.name, c.category,
       COUNT(DISTINCT m.member_id)   AS member_count,
       COUNT(DISTINCT a.activity_id) AS activity_count
FROM club c
LEFT JOIN member   m ON m.club_id = c.club_id
LEFT JOIN activity a ON a.club_id = c.club_id
GROUP BY c.club_id, c.name, c.category
ORDER BY c.club_id;

-- [4] 분야별 동아리 수
SELECT category, COUNT(*) AS club_count
FROM club
GROUP BY category
ORDER BY club_count DESC;

-- [5] 기간 검색 - 2026년 하반기 활동
SELECT a.act_date, c.name AS club_name, a.title, a.place, a.participants
FROM activity a
JOIN club c ON a.club_id = c.club_id
WHERE a.act_date BETWEEN '2026-07-01' AND '2026-12-31'
ORDER BY a.act_date;

-- =====================================================================
-- [6] 무결성(FK) 동작 테스트 - 아래 두 문장은 "오류가 나는 것이 정상"
-- =====================================================================

-- (a) 회원이 있는 동아리 삭제 시도 → ERROR 1451 (Cannot delete or update a parent row ...)
DELETE FROM club WHERE club_id = 1;

-- (b) 존재하지 않는 동아리(999)에 회원 추가 시도 → ERROR 1452 (Cannot add or update a child row ...)
INSERT INTO member (club_id, student_no, name, major, grade, role, joined_at)
VALUES (999, '209999999', '테스트', '테스트학과', 1, '회원', '2026-01-01');

-- (c) 중복 학번 추가 시도 → ERROR 1062 (Duplicate entry ...)
INSERT INTO member (club_id, student_no, name, major, grade, role, joined_at)
VALUES (1, '202211034', '중복테스트', '테스트학과', 1, '회원', '2026-01-01');

-- 만약 (a)나 (b)가 오류 없이 실행되면 FK 검사가 꺼져 있는 것이므로 아래로 확인:
-- SELECT @@foreign_key_checks;   -- 1이어야 정상
-- 그리고 (b)로 잘못 들어간 행은 삭제:  DELETE FROM member WHERE student_no = '209999999';
