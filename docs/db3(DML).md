-- =============================================================
-- Flower Shop Integrated Management - Seed DML v2
-- Target: MySQL 8.x
-- Basis: schema_ddl_transaction_item_actual_purchase.dbml
--
-- 핵심 원칙
-- 1) product는 동일 상품을 묶는 마스터이다.
-- 2) transaction_item은 거래 당시 품명·규격·단위량·단위·수량·단가를 보존한다.
-- 3) 마사토 10kg/20kg처럼 포장량이 달라도 같은 product_id를 사용할 수 있다.
-- 4) 재고관리 NONE/PERIODIC 상품은 매입기록만 남기고 inventory_transaction을 만들지 않는다.
-- 5) EXACT/STANDARD 상품만 필요에 따라 재고 이력을 생성한다.
-- =============================================================

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;
START TRANSACTION;

TRUNCATE TABLE inventory_transaction;
TRUNCATE TABLE transaction_evidence;
TRUNCATE TABLE transaction_item;
TRUNCATE TABLE transaction_header;
TRUNCATE TABLE order_detail_step_history;
TRUNCATE TABLE order_detail;
TRUNCATE TABLE order_header;
TRUNCATE TABLE product_composition;
TRUNCATE TABLE product;
TRUNCATE TABLE member;
TRUNCATE TABLE account_code;
TRUNCATE TABLE step_code;
TRUNCATE TABLE system_user;
TRUNCATE TABLE common_code;

-- =============================================================
-- 1. 공통코드
-- =============================================================
INSERT INTO common_code
(common_code_id, code_group, code, code_name, sort_order, is_active, description)
VALUES
-- 사용자 역할
(1,  'USER_ROLE', 'ADMIN',    '관리자',       1, 'Y', '전체 권한'),
(2,  'USER_ROLE', 'MANAGER',  '매니저',       2, 'Y', '주문·거래·재고 관리'),
(3,  'USER_ROLE', 'SALES',    '판매담당',     3, 'Y', '주문 및 고객 관리'),
(4,  'USER_ROLE', 'FLORIST',  '플로리스트',   4, 'Y', '상품 제작'),
(5,  'USER_ROLE', 'DELIVERY', '배송담당',     5, 'Y', '배송 처리'),
(6,  'USER_ROLE', 'ACCOUNT',  '회계담당',     6, 'Y', '거래 및 정산 관리'),

-- 회원 구분
(10, 'MEMBER_CATEGORY', 'CUSTOMER', '일반고객',  1, 'Y', NULL),
(11, 'MEMBER_CATEGORY', 'COMPANY',  '기업고객',  2, 'Y', NULL),
(12, 'MEMBER_CATEGORY', 'VENDOR',   '거래처',    3, 'Y', NULL),
(13, 'MEMBER_CATEGORY', 'RECIPIENT','수령인',    4, 'Y', NULL),

-- 상품 구분
(20, 'PRODUCT_CATEGORY', 'FINISHED', '완제품',       1, 'Y', NULL),
(21, 'PRODUCT_CATEGORY', 'FLOWER',   '꽃·난',        2, 'Y', NULL),
(22, 'PRODUCT_CATEGORY', 'POT',      '화분·용기',    3, 'Y', NULL),
(23, 'PRODUCT_CATEGORY', 'MATERIAL', '부자재',       4, 'Y', NULL),
(24, 'PRODUCT_CATEGORY', 'SOIL',     '흙·배양재',    5, 'Y', NULL),
(25, 'PRODUCT_CATEGORY', 'SERVICE',  '서비스',       6, 'Y', NULL),

-- 재고 관리 방식
(30, 'INVENTORY_MANAGEMENT_TYPE', 'EXACT',    '정확 수량관리', 1, 'Y', '개·본 등 정확 입출고'),
(31, 'INVENTORY_MANAGEMENT_TYPE', 'STANDARD', '표준 수량관리', 2, 'Y', '구성표 기준 자동 차감'),
(32, 'INVENTORY_MANAGEMENT_TYPE', 'PERIODIC', '정기 실사관리', 3, 'Y', '거래기록은 남기되 건별 재고 차감 안 함'),
(33, 'INVENTORY_MANAGEMENT_TYPE', 'NONE',     '수량관리안함',  4, 'Y', '거래기록만 관리'),

-- 단위
(40, 'UNIT', 'EA',   '개',   1, 'Y', NULL),
(41, 'UNIT', 'STEM', '본',   2, 'Y', NULL),
(42, 'UNIT', 'POT',  '분',   3, 'Y', NULL),
(43, 'UNIT', 'KG',   'kg',   4, 'Y', NULL),
(44, 'UNIT', 'G',    'g',    5, 'Y', NULL),
(45, 'UNIT', 'L',    'L',    6, 'Y', NULL),
(46, 'UNIT', 'M',    'm',    7, 'Y', NULL),
(47, 'UNIT', 'ROLL', '롤',   8, 'Y', NULL),
(48, 'UNIT', 'BAG',  '포',   9, 'Y', NULL),
(49, 'UNIT', 'BOX',  '박스',10, 'Y', NULL),
(50, 'UNIT', 'BUNDLE','단', 11, 'Y', NULL),

-- 재고 실사 주기
(60, 'STOCK_COUNT_CYCLE', 'DAILY',     '매일',   1, 'Y', NULL),
(61, 'STOCK_COUNT_CYCLE', 'WEEKLY',    '매주',   2, 'Y', NULL),
(62, 'STOCK_COUNT_CYCLE', 'MONTHLY',   '매월',   3, 'Y', NULL),
(63, 'STOCK_COUNT_CYCLE', 'QUARTERLY', '분기',   4, 'Y', NULL),

-- 거래 유형
(70, 'TRANSACTION_TYPE', 'PURCHASE', '매입', 1, 'Y', NULL),
(71, 'TRANSACTION_TYPE', 'SALE',     '매출', 2, 'Y', NULL),
(72, 'TRANSACTION_TYPE', 'EXPENSE',  '비용', 3, 'Y', NULL),

-- 재고 이력 유형
(80, 'INVENTORY_TYPE', 'PURCHASE_IN', '매입입고', 1, 'Y', NULL),
(81, 'INVENTORY_TYPE', 'ORDER_OUT',   '주문출고', 2, 'Y', NULL),
(82, 'INVENTORY_TYPE', 'ADJUST_IN',   '실사증가', 3, 'Y', NULL),
(83, 'INVENTORY_TYPE', 'ADJUST_OUT',  '실사감소', 4, 'Y', NULL),
(84, 'INVENTORY_TYPE', 'DISPOSAL',    '폐기',     5, 'Y', NULL),
(85, 'INVENTORY_TYPE', 'RETURN_IN',   '반품입고', 6, 'Y', NULL);

-- =============================================================
-- 2. 사용자
-- 관리자 1번은 자기참조 문제를 피하기 위해 감사 FK를 NULL로 등록
-- =============================================================
INSERT INTO system_user
(system_user_id, login_id, user_name, email, mobile_phone, role_code_id,
 password_hash, password_algorithm, password_error_count, password_changed_at,
 must_change_password, locked_until, last_login_at, is_active,
 created_at, created_by_user_id, updated_at, updated_by_user_id)
VALUES
(1, 'admin', '김관리', 'admin@flower.local', '010-1000-0001', 1,
 '$2y$10$DEMO_HASH_REPLACE_BEFORE_PRODUCTION', 'BCRYPT', 0, '2026-07-01 09:00:00',
 'Y', NULL, '2026-07-31 08:30:00', 'Y', '2026-07-01 09:00:00', NULL, '2026-07-31 08:30:00', NULL),
(2, 'manager01', '이매니저', 'manager01@flower.local', '010-1000-0002', 2,
 '$2y$10$DEMO_HASH_REPLACE_BEFORE_PRODUCTION', 'BCRYPT', 0, '2026-07-01 09:10:00',
 'N', NULL, '2026-07-31 08:20:00', 'Y', '2026-07-01 09:10:00', 1, '2026-07-31 08:20:00', 1),
(3, 'sales01', '박주문', 'sales01@flower.local', '010-1000-0003', 3,
 '$2y$10$DEMO_HASH_REPLACE_BEFORE_PRODUCTION', 'BCRYPT', 0, '2026-07-01 09:20:00',
 'N', NULL, '2026-07-31 08:15:00', 'Y', '2026-07-01 09:20:00', 1, '2026-07-31 08:15:00', 1),
(4, 'florist01', '최플로', 'florist01@flower.local', '010-1000-0004', 4,
 '$2y$10$DEMO_HASH_REPLACE_BEFORE_PRODUCTION', 'BCRYPT', 0, '2026-07-01 09:30:00',
 'N', NULL, '2026-07-30 18:10:00', 'Y', '2026-07-01 09:30:00', 1, '2026-07-30 18:10:00', 1),
(5, 'delivery01', '정배송', 'delivery01@flower.local', '010-1000-0005', 5,
 '$2y$10$DEMO_HASH_REPLACE_BEFORE_PRODUCTION', 'BCRYPT', 0, '2026-07-01 09:40:00',
 'N', NULL, '2026-07-30 17:50:00', 'Y', '2026-07-01 09:40:00', 1, '2026-07-30 17:50:00', 1),
(6, 'account01', '윤회계', 'account01@flower.local', '010-1000-0006', 6,
 '$2y$10$DEMO_HASH_REPLACE_BEFORE_PRODUCTION', 'BCRYPT', 0, '2026-07-01 09:50:00',
 'N', NULL, '2026-07-31 08:10:00', 'Y', '2026-07-01 09:50:00', 1, '2026-07-31 08:10:00', 1);

UPDATE common_code SET created_by_user_id = 1, updated_by_user_id = 1;

-- =============================================================
-- 3. 단계 코드
-- =============================================================
INSERT INTO step_code
(step_code_id, code, step_type, parent_step_code_id, code_name, sort_order, is_active, description,
 created_by_user_id, updated_by_user_id)
VALUES
(1, 'ORDER_RECEIVED',  'ORDER', NULL, '주문접수', 1, 'Y', NULL, 1, 1),
(2, 'ORDER_CONFIRMED', 'ORDER', NULL, '주문확인', 2, 'Y', NULL, 1, 1),
(3, 'ORDER_PRODUCING', 'ORDER', NULL, '제작중',   3, 'Y', NULL, 1, 1),
(4, 'ORDER_DELIVERING','ORDER', NULL, '배송중',   4, 'Y', NULL, 1, 1),
(5, 'ORDER_COMPLETED', 'ORDER', NULL, '완료',     5, 'Y', NULL, 1, 1),
(6, 'ORDER_CANCELLED', 'ORDER', NULL, '취소',     6, 'Y', NULL, 1, 1),
(10,'DETAIL_RECEIVED', 'DETAIL',NULL, '상세접수', 1, 'Y', NULL, 1, 1),
(11,'DETAIL_CONFIRMED','DETAIL',NULL, '상세확인', 2, 'Y', NULL, 1, 1),
(12,'DETAIL_PRODUCING','DETAIL',NULL, '제작중',   3, 'Y', NULL, 1, 1),
(13,'DETAIL_READY',    'DETAIL',NULL, '출고대기', 4, 'Y', NULL, 1, 1),
(14,'DETAIL_DELIVERING','DETAIL',NULL,'배송중',   5, 'Y', NULL, 1, 1),
(15,'DETAIL_COMPLETED','DETAIL',NULL, '완료',     6, 'Y', NULL, 1, 1),
(16,'DETAIL_CANCELLED','DETAIL',NULL, '취소',     7, 'Y', NULL, 1, 1);

-- =============================================================
-- 4. 회계 코드
-- =============================================================
INSERT INTO account_code
(account_code_id, code, code_type, parent_account_code_id, code_name, sort_order, is_active, description,
 created_by_user_id, updated_by_user_id)
VALUES
(1,  'PURCHASE_MATERIAL', 'DETAIL', NULL, '원재료 매입',     1, 'Y', NULL, 1, 1),
(2,  'PURCHASE_SUPPLY',   'DETAIL', NULL, '부자재 매입',     2, 'Y', NULL, 1, 1),
(3,  'SALES_PRODUCT',     'DETAIL', NULL, '상품 매출',       3, 'Y', NULL, 1, 1),
(4,  'DELIVERY_EXPENSE',  'DETAIL', NULL, '배송비',          4, 'Y', NULL, 1, 1),
(10, 'CASH',              'METHOD', NULL, '현금',            1, 'Y', NULL, 1, 1),
(11, 'CARD',              'METHOD', NULL, '카드',            2, 'Y', NULL, 1, 1),
(12, 'BANK_TRANSFER',     'METHOD', NULL, '계좌이체',        3, 'Y', NULL, 1, 1),
(20, 'UNPAID',            'STATUS', NULL, '미정산',          1, 'Y', NULL, 1, 1),
(21, 'PARTIAL',           'STATUS', NULL, '부분정산',        2, 'Y', NULL, 1, 1),
(22, 'PAID',              'STATUS', NULL, '정산완료',        3, 'Y', NULL, 1, 1),
(30, 'RECEIPT',           'EVIDENCE',NULL,'영수증',          1, 'Y', NULL, 1, 1),
(31, 'TAX_INVOICE',       'EVIDENCE',NULL,'세금계산서',      2, 'Y', NULL, 1, 1),
(32, 'CARD_SLIP',         'EVIDENCE',NULL,'카드전표',        3, 'Y', NULL, 1, 1),
(33, 'BANK_STATEMENT',    'EVIDENCE',NULL,'이체확인증',      4, 'Y', NULL, 1, 1);

-- =============================================================
-- 5. 회원·거래처
-- =============================================================
INSERT INTO member
(member_id, member_no, member_category_code_id, member_group, member_name,
 mobile_phone, telephone, email, is_active, created_by_user_id, updated_by_user_id)
VALUES
(1, 'M000001', 10, '개인',       '홍길동',       '010-2000-0001', NULL, 'hong@example.com', 'Y', 3, 3),
(2, 'M000002', 10, '개인',       '김하늘',       '010-2000-0002', NULL, 'sky@example.com',  'Y', 3, 3),
(3, 'M000003', 11, '나목기업',   '나목기업 총무팀','010-3000-0001','02-3000-1000','ga@namok.co.kr','Y',3,3),
(4, 'M000004', 11, '세움건설',   '세움건설 인사팀','010-3000-0002','02-3000-2000','hr@seum.co.kr','Y',3,3),
(5, 'V000001', 12, '거래처',     '서울화훼유통', '010-4000-0001','02-4000-1000','sales@seoulflower.co.kr','Y',2,2),
(6, 'V000002', 12, '거래처',     '그린원예자재', '010-4000-0002','02-4000-2000','order@greenmaterial.co.kr','Y',2,2),
(7, 'V000003', 12, '거래처',     '대한화분상사', '010-4000-0003','02-4000-3000','sales@daehanpot.co.kr','Y',2,2),
(8, 'R000001', 13, '수령인',     '이승진',       '010-5000-0001',NULL,NULL,'Y',3,3),
(9, 'R000002', 13, '수령인',     '박소연',       '010-5000-0002',NULL,NULL,'Y',3,3);

-- =============================================================
-- 6. 상품 마스터
-- 같은 상품은 포장량이나 매입 규격이 달라도 동일 product_id 사용 가능
-- =============================================================
INSERT INTO product
(product_id, product_code, category_code_id, product_name, cost_price, fixed_price,
 inventory_management_type_code_id, inventory_unit_code_id, stock_quantity,
 safety_stock_quantity, stock_count_cycle_code_id, is_set, image_path, remarks,
 is_active, created_by_user_id, updated_by_user_id)
VALUES
-- 완제품
(1,  'FG-ORCHID-001', 20, '동양난 기본형', 120000, 180000, 30, 42, 0, 2, 61, 'Y', NULL, '동양난과 화분으로 구성', 'Y', 2, 2),
(2,  'FG-POT-001',    20, '개업 대형화분', 90000, 150000, 30, 40, 0, 1, 61, 'Y', NULL, '관엽식물 개업화분', 'Y', 2, 2),
(3,  'FG-BASKET-001', 20, '축하 꽃바구니', 50000, 90000, 30, 40, 0, 2, 61, 'Y', NULL, '혼합 절화 바구니', 'Y', 2, 2),
-- 꽃·난
(10, 'FL-ORCHID-001', 21, '동양난',       25000, 35000, 30, 42, 18, 5, 61, 'N', NULL, '대·중·소 규격은 거래명세에 기록', 'Y', 2, 2),
(11, 'FL-ROSE-RED',   21, '빨강 장미',     1800, 3500, 31, 41, 80, 30, 60, 'N', NULL, NULL, 'Y', 2, 2),
(12, 'FL-LILY-WHITE', 21, '흰 백합',       2500, 4500, 31, 41, 40, 15, 60, 'N', NULL, NULL, 'Y', 2, 2),
(13, 'FL-FOLIAGE-001',21, '유칼립투스',    1200, 2500, 31, 41, 50, 20, 61, 'N', NULL, NULL, 'Y', 2, 2),
-- 화분·용기
(20, 'POT-CERAMIC-M', 22, '세라믹 화분',  15000, 25000, 30, 40, 12, 4, 61, 'N', NULL, '색상·크기는 거래명세 규격에 기록', 'Y', 2, 2),
(21, 'POT-BASKET-M',  22, '꽃바구니',       8000, 15000, 30, 40, 15, 5, 61, 'N', NULL, NULL, 'Y', 2, 2),
-- 흙·부자재: 수량관리 안 함 또는 정기 실사
(30, 'SOIL-MASA',     24, '마사토',            0, 0, 33, NULL, 0, 0, NULL, 'N', NULL, '10kg·20kg 등 포장량은 거래품목에 기록', 'Y', 2, 2),
(31, 'SOIL-POTTING',  24, '배양토',            0, 0, 33, NULL, 0, 0, NULL, 'N', NULL, 'L 또는 kg 포장 혼재 가능', 'Y', 2, 2),
(32, 'MAT-RIBBON-RED',23, '공단리본 빨강',      0, 0, 32, 46, 0, 0, 62, 'N', NULL, '정기 실사 관리', 'Y', 2, 2),
(33, 'MAT-OASIS',     23, '플로랄폼',        1000, 2000, 30, 40, 30, 10, 61, 'N', NULL, NULL, 'Y', 2, 2),
(34, 'MAT-CARD',      23, '메시지 카드',       300, 1000, 30, 40, 100, 30, 62, 'N', NULL, NULL, 'Y', 2, 2),
(35, 'MAT-WRAP',      23, '포장지',              0, 0, 32, 40, 0, 0, 62, 'N', NULL, '정기 실사 관리', 'Y', 2, 2),
(40, 'SVC-DELIVERY',  25, '배송 서비스',          0, 15000, 33, NULL, 0, 0, NULL, 'N', NULL, '재고관리 제외', 'Y', 2, 2);

-- 완제품 구성: 수량관리안함 자재는 구성표에 있어도 자동 차감 N
INSERT INTO product_composition
(product_composition_id, parent_product_id, child_product_id, standard_quantity,
 loss_rate, auto_deduct_yn, is_optional, remarks, created_by_user_id, updated_by_user_id)
VALUES
(1, 1, 10, 4, 0, 'Y', 'N', '동양난 4분', 2, 2),
(2, 1, 20, 1, 0, 'Y', 'N', '세라믹 화분', 2, 2),
(3, 1, 30, 5, 0, 'N', 'N', '마사토 사용기준 5kg이나 수량관리안함', 2, 2),
(4, 1, 34, 1, 0, 'Y', 'Y', '메시지 카드 선택', 2, 2),
(5, 3, 11, 8, 5, 'Y', 'N', '빨강 장미', 2, 2),
(6, 3, 12, 4, 5, 'Y', 'N', '흰 백합', 2, 2),
(7, 3, 13, 5, 5, 'Y', 'N', '유칼립투스', 2, 2),
(8, 3, 21, 1, 0, 'Y', 'N', '꽃바구니', 2, 2),
(9, 3, 33, 1, 0, 'Y', 'N', '플로랄폼', 2, 2),
(10,3, 32, 2, 0, 'N', 'N', '리본 약 2m, 정기 실사', 2, 2);

-- =============================================================
-- 7. 매입·비용 거래 헤더
-- =============================================================
INSERT INTO transaction_header
(transaction_header_id, transaction_no, transaction_date, order_header_id,
 transaction_type_code_id, transaction_detail, vendor_name,
 account_detail_code_id, account_method_code_id, account_status_code_id,
 total_amount, settled_amount, settlement_due_date, settled_at, remarks,
 created_by_user_id, updated_by_user_id)
VALUES
(1, 'TX-20260701-001', '2026-07-01', NULL, 70, '난류 매입',       '서울화훼유통', 1, 12, 22, 300000, 300000, '2026-07-01', '2026-07-01 14:00:00', NULL, 6, 6),
(2, 'TX-20260702-001', '2026-07-02', NULL, 70, '토양자재 매입',   '그린원예자재', 1, 12, 22,  30000,  30000, '2026-07-02', '2026-07-02 15:10:00', '마사토 10kg 3포', 6, 6),
(3, 'TX-20260710-001', '2026-07-10', NULL, 70, '토양자재 추가매입','그린원예자재',1, 12, 22,  36000,  36000, '2026-07-10', '2026-07-10 16:00:00', '동일 마사토 20kg 2포', 6, 6),
(4, 'TX-20260712-001', '2026-07-12', NULL, 70, '화분 매입',       '대한화분상사', 2, 12, 22, 180000, 180000, '2026-07-12', '2026-07-12 11:30:00', NULL, 6, 6),
(5, 'TX-20260715-001', '2026-07-15', NULL, 70, '절화 및 소재 매입','서울화훼유통',1, 12, 21, 382800, 200000, '2026-07-31', NULL, '일부 정산', 6, 6),
(6, 'TX-20260718-001', '2026-07-18', NULL, 70, '부자재 매입',     '그린원예자재', 2, 11, 22,  89000,  89000, '2026-07-18', '2026-07-18 13:20:00', NULL, 6, 6),
(7, 'TX-20260720-001', '2026-07-20', NULL, 72, '퀵배송 비용',     '바로퀵',       4, 12, 22,  45000,  45000, '2026-07-20', '2026-07-20 18:00:00', '상품과 연결하지 않는 비용', 6, 6);

-- =============================================================
-- 8. 거래 품목
-- item_name/specification은 거래 당시 원문을 보존
-- =============================================================
INSERT INTO transaction_item
(transaction_item_id, transaction_header_id, item_date, product_id, item_name,
 specification, unit_quantity, unit_code_id, quantity, unit_price,
 unit_discount, supply_amount, tax_amount, total_discount, total_amount,
 inventory_reflected_yn, remarks, created_by_user_id, updated_by_user_id)
VALUES
-- 동양난: 동일 product, 규격 중짜, 1분 단위, 10개
(1, 1, '2026-07-01', 10, '동양난', '중짜', 1, 42, 10, 30000, 0, 300000, 0, 0, 300000, 'Y', '동일 상품코드 FL-ORCHID-001', 6, 6),
-- 마사토: 같은 product_id로 서로 다른 포장량 구매
(2, 2, '2026-07-02', 30, '마사토', '일반 입자 / 10kg 포장', 10, 43, 3, 10000, 0, 30000, 0, 0, 30000, 'N', '수량관리안함: 거래기록만 생성', 6, 6),
(3, 3, '2026-07-10', 30, '마사토', '일반 입자 / 20kg 포장', 20, 43, 2, 18000, 0, 36000, 0, 0, 36000, 'N', '같은 상품이지만 포장량과 단가가 다름', 6, 6),
-- 화분: 1개 단위 10개와 5개
(4, 4, '2026-07-12', 20, '세라믹 화분', '중형 / 흰색 / 지름 30cm', 1, 40, 10, 18000, 0, 180000, 0, 0, 180000, 'Y', NULL, 6, 6),
-- 꽃
(5, 5, '2026-07-15', 11, '빨강 장미', 'A급 / 10본 1단', 10, 41, 10, 22000, 0, 220000, 0, 0, 220000, 'Y', '총 100본 입고', 6, 6),
(6, 5, '2026-07-15', 12, '흰 백합', '특 / 5본 1단', 5, 41, 8, 16000, 0, 128000, 0, 0, 128000, 'Y', '총 40본 입고', 6, 6),
(7, 5, '2026-07-15', 13, '유칼립투스', '1단 약 10본', 10, 41, 3, 11600, 0, 34800, 0, 0, 34800, 'Y', '총 30본 입고', 6, 6),
-- 부자재
(8, 6, '2026-07-18', 33, '플로랄폼', '표준 블록', 1, 40, 20, 1200, 0, 24000, 0, 0, 24000, 'Y', NULL, 6, 6),
(9, 6, '2026-07-18', 34, '메시지 카드', '무지 카드', 1, 40, 100, 350, 0, 35000, 0, 0, 35000, 'Y', NULL, 6, 6),
(10,6, '2026-07-18', 32, '공단리본 빨강', '폭 25mm / 50m 롤', 50, 46, 2, 15000, 0, 30000, 0, 0, 30000, 'N', '정기 실사관리: 입고 이력 생략', 6, 6),
-- product 없는 단순 비용 항목
(11,7, '2026-07-20', NULL, '퀵배송비', '강남구 3건', 1, 40, 3, 15000, 0, 45000, 0, 0, 45000, 'N', '상품 마스터 미연결 비용', 6, 6);

-- =============================================================
-- 9. 매입 재고 이력
-- 실제 재고단위로 기록한다. NONE/PERIODIC는 생성하지 않는다.
-- =============================================================
INSERT INTO inventory_transaction
(inventory_transaction_id, product_id, transaction_item_id, inventory_type_code_id,
 quantity, unit_code_id, unit_cost, reference_type, reference_id, occurred_at,
 balance_after, remarks, created_by_user_id, updated_by_user_id)
VALUES
(1, 10, 1, 80,  10, 42, 30000, 'TRANSACTION_ITEM', 1, '2026-07-01 14:00:00', 28, '동양난 중짜 10분 입고', 6, 6),
(2, 20, 4, 80,  10, 40, 18000, 'TRANSACTION_ITEM', 4, '2026-07-12 11:30:00', 22, '세라믹 화분 10개 입고', 6, 6),
(3, 11, 5, 80, 100, 41,  2200, 'TRANSACTION_ITEM', 5, '2026-07-15 09:00:00', 180, '10본×10단 = 100본', 6, 6),
(4, 12, 6, 80,  40, 41,  3200, 'TRANSACTION_ITEM', 6, '2026-07-15 09:05:00', 80, '5본×8단 = 40본', 6, 6),
(5, 13, 7, 80,  30, 41,  1160, 'TRANSACTION_ITEM', 7, '2026-07-15 09:10:00', 80, '10본×3단 = 30본', 6, 6),
(6, 33, 8, 80,  20, 40,  1200, 'TRANSACTION_ITEM', 8, '2026-07-18 13:20:00', 50, '플로랄폼 20개 입고', 6, 6),
(7, 34, 9, 80, 100, 40,   350, 'TRANSACTION_ITEM', 9, '2026-07-18 13:20:00', 200, '메시지 카드 100개 입고', 6, 6);

-- 현재 재고를 이력 합계와 일치시킴
UPDATE product p
LEFT JOIN (
    SELECT product_id, SUM(quantity) AS calculated_stock
    FROM inventory_transaction
    GROUP BY product_id
) x ON x.product_id = p.product_id
SET p.stock_quantity = CASE
    WHEN p.inventory_management_type_code_id IN (30,31)
        THEN COALESCE(x.calculated_stock, p.stock_quantity)
    ELSE 0
END,
p.updated_by_user_id = 6;

-- =============================================================
-- 10. 주문
-- =============================================================
INSERT INTO order_header
(order_header_id, order_no, ordered_at, requested_delivery_at, completed_at,
 order_step_code_id, orderer_member_id, orderer_group, orderer_name,
 orderer_mobile_phone, orderer_telephone, orderer_email,
 account_status_code_id, account_method_code_id, trade_amount, settled_amount,
 settlement_due_date, settled_at, trader_name, created_by_user_id, updated_by_user_id)
VALUES
(1, 'OR-20260721-001', '2026-07-21 09:15:00', '2026-07-22 14:00:00', '2026-07-22 13:40:00',
 5, 3, '나목기업', '나목기업 총무팀', '010-3000-0001', '02-3000-1000', 'ga@namok.co.kr',
 22, 12, 180000, 180000, '2026-07-31', '2026-07-22 15:00:00', '윤회계', 3, 3),
(2, 'OR-20260724-001', '2026-07-24 10:30:00', '2026-07-25 11:00:00', '2026-07-25 10:50:00',
 5, 1, '개인', '홍길동', '010-2000-0001', NULL, 'hong@example.com',
 22, 11, 90000, 90000, '2026-07-24', '2026-07-24 10:31:00', '박주문', 3, 3),
(3, 'OR-20260730-001', '2026-07-30 16:20:00', '2026-08-01 10:00:00', NULL,
 3, 4, '세움건설', '세움건설 인사팀', '010-3000-0002', '02-3000-2000', 'hr@seum.co.kr',
 20, 12, 300000, 0, '2026-08-10', NULL, '박주문', 3, 3);

INSERT INTO order_detail
(order_detail_id, order_header_id, requested_delivery_at, completed_at,
 current_step_code_id, product_id, product_name, unit_price, unit_discount,
 quantity, total_discount, total_amount, zipcode, delivery_address,
 delivery_detail_address, recipient_member_id, recipient_group, recipient_name,
 recipient_mobile_phone, recipient_telephone, recipient_email,
 ribbon_congratulation, ribbon_sender, card_message, special_requests,
 created_by_user_id, updated_by_user_id)
VALUES
(1, 1, '2026-07-22 14:00:00', '2026-07-22 13:40:00', 15, 1, '동양난 기본형', 180000, 0, 1, 0, 180000,
 '06100', '서울 강남구 테헤란로 100', '10층 대표이사실', 8, '나목기업', '이승진', '010-5000-0001', NULL, NULL,
 '취임을 축하드립니다', '나목기업 임직원 일동', NULL, '배송 전 담당자 연락', 3, 3),
(2, 2, '2026-07-25 11:00:00', '2026-07-25 10:50:00', 15, 3, '축하 꽃바구니', 90000, 0, 1, 0, 90000,
 '04000', '서울 마포구 월드컵북로 20', '1층 로비', 9, '개인', '박소연', '010-5000-0002', NULL, NULL,
 '개업을 축하합니다', '홍길동', '새 출발을 응원합니다.', NULL, 3, 3),
(3, 3, '2026-08-01 10:00:00', NULL, 12, 2, '개업 대형화분', 150000, 0, 2, 0, 300000,
 '04500', '서울 중구 세종대로 50', '신관 3층', NULL, '세움건설', '김현수', '010-6000-0001', NULL, NULL,
 '개업을 축하드립니다', '세움건설 대표이사', NULL, '화분 2개 각각 리본 부착', 3, 3);

INSERT INTO order_detail_step_history
(order_detail_step_history_id, order_detail_id, previous_step_code_id,
 current_step_code_id, changed_at, changed_by_user_id, change_reason, remarks,
 created_by_user_id, updated_by_user_id)
VALUES
(1, 1, NULL, 10, '2026-07-21 09:15:00', 3, '주문 상세 생성', NULL, 3, 3),
(2, 1, 10, 11, '2026-07-21 09:30:00', 3, '주문내용 확인', NULL, 3, 3),
(3, 1, 11, 12, '2026-07-21 10:00:00', 4, '제작 시작', NULL, 4, 4),
(4, 1, 12, 13, '2026-07-22 11:00:00', 4, '제작 완료', NULL, 4, 4),
(5, 1, 13, 14, '2026-07-22 12:30:00', 5, '배송 출발', NULL, 5, 5),
(6, 1, 14, 15, '2026-07-22 13:40:00', 5, '수령 확인', NULL, 5, 5),
(7, 2, NULL, 10, '2026-07-24 10:30:00', 3, '주문 상세 생성', NULL, 3, 3),
(8, 2, 10, 11, '2026-07-24 10:40:00', 3, '주문내용 확인', NULL, 3, 3),
(9, 2, 11, 12, '2026-07-24 13:00:00', 4, '제작 시작', NULL, 4, 4),
(10,2, 12, 13, '2026-07-25 09:00:00', 4, '제작 완료', NULL, 4, 4),
(11,2, 13, 14, '2026-07-25 10:00:00', 5, '배송 출발', NULL, 5, 5),
(12,2, 14, 15, '2026-07-25 10:50:00', 5, '배송 완료', NULL, 5, 5),
(13,3, NULL, 10, '2026-07-30 16:20:00', 3, '주문 상세 생성', NULL, 3, 3),
(14,3, 10, 11, '2026-07-30 16:40:00', 3, '주문내용 확인', NULL, 3, 3),
(15,3, 11, 12, '2026-07-31 08:20:00', 4, '제작 시작', NULL, 4, 4);

-- =============================================================
-- 11. 주문 제작·출고 재고 차감 예시
-- 수량관리 안 하는 마사토·리본은 차감 이력 없음
-- =============================================================
INSERT INTO inventory_transaction
(inventory_transaction_id, product_id, transaction_item_id, inventory_type_code_id,
 quantity, unit_code_id, unit_cost, reference_type, reference_id, occurred_at,
 balance_after, remarks, created_by_user_id, updated_by_user_id)
VALUES
(8, 10, NULL, 81, -4, 42, 30000, 'ORDER_DETAIL', 1, '2026-07-21 10:00:00', 24, '동양난 기본형 제작', 4, 4),
(9, 20, NULL, 81, -1, 40, 18000, 'ORDER_DETAIL', 1, '2026-07-21 10:00:00', 21, '세라믹 화분 사용', 4, 4),
(10,34, NULL, 81, -1, 40,   350, 'ORDER_DETAIL', 1, '2026-07-21 10:00:00',199, '메시지 카드 사용', 4, 4),
(11,11, NULL, 81, -9, 41,  2200, 'ORDER_DETAIL', 2, '2026-07-24 13:00:00',171, '표준 8본+손실률 반영', 4, 4),
(12,12, NULL, 81, -5, 41,  3200, 'ORDER_DETAIL', 2, '2026-07-24 13:00:00', 75, '표준 4본+손실률 반영', 4, 4),
(13,13, NULL, 81, -6, 41,  1160, 'ORDER_DETAIL', 2, '2026-07-24 13:00:00', 74, '표준 5본+손실률 반영', 4, 4),
(14,21, NULL, 81, -1, 40,  8000, 'ORDER_DETAIL', 2, '2026-07-24 13:00:00', 14, '꽃바구니 1개', 4, 4),
(15,33, NULL, 81, -1, 40,  1200, 'ORDER_DETAIL', 2, '2026-07-24 13:00:00', 49, '플로랄폼 1개', 4, 4),
(16,20, NULL, 81, -2, 40, 18000, 'ORDER_DETAIL', 3, '2026-07-31 08:20:00', 19, '대형화분 2개 제작용 화분', 4, 4);

-- 최종 재고 동기화
UPDATE product p
LEFT JOIN (
    SELECT product_id, SUM(quantity) AS calculated_stock
    FROM inventory_transaction
    GROUP BY product_id
) x ON x.product_id = p.product_id
SET p.stock_quantity = CASE
    WHEN p.inventory_management_type_code_id IN (30,31)
        THEN COALESCE(x.calculated_stock, 0)
    ELSE 0
END,
p.updated_by_user_id = 6;

-- =============================================================
-- 12. 거래 증빙
-- =============================================================
INSERT INTO transaction_evidence
(transaction_evidence_id, transaction_header_id, evidence_type_code_id,
 original_file_name, stored_file_name, file_path, mime_type, file_size,
 issued_date, remarks, created_by_user_id, updated_by_user_id)
VALUES
(1, 1, 31, '서울화훼유통_20260701.pdf', 'tx_1_tax_invoice.pdf', '/evidence/2026/07/tx_1_tax_invoice.pdf', 'application/pdf', 182400, '2026-07-01', NULL, 6, 6),
(2, 2, 30, '그린원예자재_영수증_0702.jpg', 'tx_2_receipt.jpg', '/evidence/2026/07/tx_2_receipt.jpg', 'image/jpeg', 83400, '2026-07-02', NULL, 6, 6),
(3, 3, 30, '그린원예자재_영수증_0710.jpg', 'tx_3_receipt.jpg', '/evidence/2026/07/tx_3_receipt.jpg', 'image/jpeg', 91200, '2026-07-10', NULL, 6, 6),
(4, 4, 33, '대한화분상사_이체확인.pdf', 'tx_4_bank.pdf', '/evidence/2026/07/tx_4_bank.pdf', 'application/pdf', 105300, '2026-07-12', NULL, 6, 6),
(5, 5, 31, '서울화훼유통_0715_세금계산서.pdf', 'tx_5_tax_invoice.pdf', '/evidence/2026/07/tx_5_tax_invoice.pdf', 'application/pdf', 210100, '2026-07-15', '부분정산 거래', 6, 6),
(6, 6, 32, '그린원예자재_카드전표.jpg', 'tx_6_card.jpg', '/evidence/2026/07/tx_6_card.jpg', 'image/jpeg', 76500, '2026-07-18', NULL, 6, 6);

COMMIT;
SET FOREIGN_KEY_CHECKS = 1;

-- =============================================================
-- 검증 쿼리
-- =============================================================

-- 거래 헤더 금액과 품목 합계 비교
SELECT
    h.transaction_no,
    h.total_amount AS header_amount,
    COALESCE(SUM(i.total_amount), 0) AS item_amount,
    h.total_amount - COALESCE(SUM(i.total_amount), 0) AS difference
FROM transaction_header h
LEFT JOIN transaction_item i ON i.transaction_header_id = h.transaction_header_id
GROUP BY h.transaction_header_id, h.transaction_no, h.total_amount
ORDER BY h.transaction_header_id;

-- 동일 상품의 가변 포장 구매 이력 확인
SELECT
    p.product_code,
    i.item_name,
    i.specification,
    i.unit_quantity,
    cc.code AS unit_code,
    i.quantity,
    i.unit_price,
    i.total_amount,
    i.inventory_reflected_yn
FROM transaction_item i
LEFT JOIN product p ON p.product_id = i.product_id
JOIN common_code cc ON cc.common_code_id = i.unit_code_id
WHERE i.product_id = 30
ORDER BY i.item_date;

-- 재고관리 방식에 따른 재고 이력 생성 여부 점검
SELECT
    p.product_code,
    p.product_name,
    mt.code AS inventory_management_type,
    COUNT(it.inventory_transaction_id) AS inventory_history_count,
    p.stock_quantity
FROM product p
JOIN common_code mt ON mt.common_code_id = p.inventory_management_type_code_id
LEFT JOIN inventory_transaction it ON it.product_id = p.product_id
GROUP BY p.product_id, p.product_code, p.product_name, mt.code, p.stock_quantity
ORDER BY p.product_id;
