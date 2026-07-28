table_name: purchase bill

column_name: category_major
수입, 비용, 제조비용, 사업용 유형자산 및 무형자산 증감
column_name: category_minor

description
수입 - 매출 - 상품이나 제품을 판매하거나 용역을 제공하고 받은 대가
수입 - 기타(수입) - 일반적인 영업 외의 활동에서 발생하는 이익
비용 - 상품매입 - 상품(판매 물품) 구입 시 지급하였거나 지급할 대가
비용 - 급료 - 종업원에게 지급되는 월급, 잡급, 일당, 퇴직금 등 인건비
비용 - 제세공과금 - 업무용 자동차세, 면허세, 상공회의소 회비 등
비용 - 임차료 - 사업목적으로 사용하는 건물 및 토지를 빌리고 지급하는 대가(월세, 연세)
비용 - 지급이자 - 업무와 관련하여 은행 등 타인으로부터 돈을 빌리고 지급하는 이자
비용 - 기업업무추진비(접대비) - 업무와 관련하여 거래처와의 관계 유지를 위한 지출(거래처 식사, 거래처 선물, 경조사비 등)
비용 - 기부금 - 사업과 관련없이 무상으로 지출하는 금액 (* 세법에 따른 특례기부금 및 일반기부금은 필요경비에 산입할 수 있음)
비용 - 감가상각비 - 사업용 유형자산 및 무형자산 가치 감소분 (* 감가상각을 위한 내용연수 및 상각률은 세법에 규정되어 있음)
비용 - 차량유지비 - 업무용 차량의 유류대, 수리비, 자동차보험료 등
비용 - 지급수수료 - 서비스를 제공받고 지불하는 비용(송금수수료, 신용카드 결제수수료, 각종 비품 유지수수료, 자문수수료, 도메인 등록수수료 등)
비용 - 소모품비 - 사무용 설비 및 소모성 자재 구입 비용(팩스, 복사기 토너 등 부품 비용, 열쇠, 건전지, 복사용지 등)
비용 - 복리후생비 - 종업원의 복리후생을 위하여 지출하는 비용(종업원 건강·고용보험료, 회식대, 간식대, 경조사비, 생수대금, 피복비 등)
비용 - 운반비 - 상품·제품 등을 판매하면서 발생하는 운반비용(퀵서비스료, 택배비, 용달운임 등)
비용 - 광고선전비 - 판매촉진 목적으로 불특정 다수인에게 광고선전하는데 드는 비용(전단지 배포비, 판촉물 등)
비용 - 여비교통비 - 임직원이 업무를 수행하기 위해 출장가는 경우 소요되는 비용(회사 내부규정에 따른 여비 및 교통비)
비용 - 기타(비용) - 업무와 관련하여 발생한 위 항목에 속하지 않는 기타 비용
제조비용 - 재료비 - 물품을 생산하기 위해 사용되는 재료
제조비용 - 노무비 - 물품 생산에 종사하는 직원의 인건비
제조비용 - 경비 - 제품을 생산하기 위해 소요되는 비용(전기요금, 운반비, 수선비, 외주가공비 등)
사업용 유형자산 및 무형자산 증감 - 건물 및 구축물 - 업무에 사용하는 건물 및 구축물(사무실, 창고, 기숙사, 공장, 점포 등)
사업용 유형자산 및 무형자산 증감 - 차량운반구 - 업무에 사용하는 차량과 운반구
사업용 유형자산 및 무형자산 증감 - 기계장치 - 업무에 사용하는 기계와 부속 설비
사업용 유형자산 및 무형자산 증감 - 비품 - 업무에 사용하는 책상, 의자, 컴퓨터, 가구, 금고 등
사업용 유형자산 및 무형자산 증감 - 기타 - 업무에 사용하는 자산 중 위 계정과목에 없는 자산

trade_type_code:
세금계산서, 계산서, 신용카드, 현금영수증, 간이영수증, 기타 


order_step_code
접수, 확인, 재료없음, 재료있음, 제작시작, 제작완료, 배송시작, 배송완료, 정산완료

trade_status_code
미납, 일부, 완납

member_category_code
개인, 단체, 관리자, 

product_category_code
꽃, 화분...

-----------------------------------------------
before
-----------------------------------------------
CREATE TABLE common_code (
    group_code        VARCHAR(50)  NOT NULL COMMENT '그룹/대분류 코드 (예: ORDER_STEP, TRADE_STATUS, USER_CATE 등)',
    code              VARCHAR(50)  NOT NULL COMMENT '상세 코드',
    code_name         VARCHAR(100) NOT NULL COMMENT '코드명 (화면 표시용)',
    sort_order        INT          NOT NULL DEFAULT 1 COMMENT '정렬 순서',
    is_use            CHAR(1)      NOT NULL DEFAULT 'Y' COMMENT '사용 여부 (Y/N)',
    description       VARCHAR(255) NULL     COMMENT '비고 및 상세 설명',
    registed_datetime TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '등록일시',
    updated_datetime  TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '수정일시',
    PRIMARY KEY (group_code, code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='공통 코드 마스터 테이블';

CREATE TABLE users (
    user_id           VARCHAR(20)  NOT NULL COMMENT '유저아이디 (규칙: US-yymmdd0001~)',
    user_cate         VARCHAR(50)  NULL     COMMENT '구분 (common_code 연결 가능)',
    user_group        VARCHAR(100) NOT NULL COMMENT '그룹/소속',
    user_name         VARCHAR(50)  NOT NULL COMMENT '이름',
    user_phone        VARCHAR(20)  NULL     COMMENT '핸드폰 번호',
    user_call         VARCHAR(20)  NULL     COMMENT '전화번호',
    user_email        VARCHAR(100) NULL     COMMENT '이메일 주소',
    registed_datetime TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '등록일시',
    updated_datetime  TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '수정일시',
    PRIMARY KEY (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='사용자 정보 테이블';


CREATE TABLE product (
    product_id        VARCHAR(20)   NOT NULL COMMENT '상품아이디 (규칙: PD-yymmdd0001~)',
    product_cate_code VARCHAR(50)   NULL     COMMENT '상품구분코드 (common_code 연결 가능)',
    is_active         CHAR(1)       NOT NULL DEFAULT 'Y' COMMENT '활성화 여부 (기본값 Y)',
    product_name      VARCHAR(100)  NOT NULL COMMENT '상품명',
    flower_info       VARCHAR(255)  NULL     COMMENT '꽃 구성 정보',
    pot_info          VARCHAR(255)  NULL     COMMENT '화분 구성 정보',
    cost_price        DECIMAL(13,2) NULL     COMMENT '원가 (최저선)',
    fixed_price       DECIMAL(13,2) NOT NULL COMMENT '확정가 (단가)',
    image_path        VARCHAR(500)  NULL     COMMENT '이미지 경로',
    remarks           TEXT          NULL     COMMENT '기타사항',
    registed_datetime TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '등록일시',
    updated_datetime  TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '수정일시',
    PRIMARY KEY (product_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='상품 마스터 테이블';


CREATE TABLE order_from (
    order_id             VARCHAR(20)   NOT NULL COMMENT '주문아이디 (규칙: OF-yymmdd0001~)',
    order_datetime       DATETIME      NOT NULL COMMENT '주문일시 (yyyymmdd hhmmss)',
    common_delivery_time DATETIME      NULL     COMMENT '공통배달희망일시 (yyyymmdd hhmmss)',
    final_completed_time DATETIME      NULL     COMMENT '최종완료일시 (yyyymmdd hhmmss)',
    order_step           VARCHAR(50)   NOT NULL DEFAULT 'RECEIVED' COMMENT '진행단계 (기본값: 접수. 하위 상품 단계 종합 판단)',
    orderer_user_id      VARCHAR(20)   NULL     COMMENT '발주자 아이디 (FK: users.user_id)',
    orderer_group        VARCHAR(100)  NULL     COMMENT '발주자 그룹',
    orderer_name         VARCHAR(50)   NOT NULL COMMENT '발주자 이름',
    orderer_phone        VARCHAR(20)   NULL     COMMENT '발주자 핸드폰',
    orderer_call         VARCHAR(20)   NULL     COMMENT '발주자 전화',
    orderer_email        VARCHAR(100)  NULL     COMMENT '발주자 이메일',
    trade_status         VARCHAR(50)   NOT NULL DEFAULT 'WAITING' COMMENT '거래현황 (대기/일부/완료)',
    trade_code           VARCHAR(50)   NULL     COMMENT '거래코드',
    trade_amount         DECIMAL(13,2) NOT NULL COMMENT '거래금액',
    trade_datetime       DATETIME      NULL     COMMENT '거래일시 (yyyymmdd hhmmss)',
    trader_name          VARCHAR(50)   NULL     COMMENT '거래자 이름',
    registed_datetime   TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '등록일시',
    updated_datetime     TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '수정일시',
    PRIMARY KEY (order_id),
    CONSTRAINT fk_order_from_orderer_id 
        FOREIGN KEY (orderer_user_id) REFERENCES users (user_id) 
        ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='주문 메인(발주) 테이블';


CREATE TABLE order_to (
    order_item_id        VARCHAR(20)   NOT NULL COMMENT '주문상품아이디 (규칙: OF-yymmdd0001~)',
    order_id             VARCHAR(20)   NOT NULL COMMENT '주문아이디 (FK: order_from.order_id)',
    order_datetime       DATETIME      NOT NULL COMMENT '주문일시 (yyyymmdd hhmmss)',
    delivery_time        DATETIME      NOT NULL COMMENT '배달희망일시 (yyyymmdd hhmmss)',
    final_completed_time DATETIME      NULL     COMMENT '최종완료일시 (yyyymmdd hhmmss)',
   
    step_received_time   DATETIME      NULL     COMMENT '접수 완료 일시',
    step_producing_time  DATETIME      NULL     COMMENT '제작 중 전환 일시',
    step_produced_time   DATETIME      NULL     COMMENT '제작 완료 일시',
    step_shipping_time   DATETIME      NULL     COMMENT '배송 중 전환 일시',
    step_shipped_time    DATETIME      NULL     COMMENT '배송 완료 일시',
    current_step         VARCHAR(50)   NOT NULL COMMENT '현재 진행단계 (접수>제작중>제작완료>배송중>배송완료)',

    product_code         VARCHAR(20)   NULL     COMMENT '상품코드 (FK: product.product_id)',
    product_name         VARCHAR(100)  NOT NULL COMMENT '상품명',
    unit_price           DECIMAL(13,2) NULL     COMMENT '단가',
    unit_discount        DECIMAL(13,2) NULL     COMMENT '단가 할인',
    quantity             INT           NULL     COMMENT '수량',
    total_discount       DECIMAL(13,2) NULL     COMMENT '총액 할인',
    total_amount         DECIMAL(13,2) NOT NULL COMMENT '총액',
    
    zipcode              VARCHAR(10)   NULL     COMMENT '우편번호',
    delivery_address     VARCHAR(255)  NOT NULL COMMENT '배달주소',
    delivery_detail_addr VARCHAR(255)  NOT NULL COMMENT '배달주소상세',
    
    recipient_user_id    VARCHAR(20)   NULL     COMMENT '수신자 아이디 (FK: users.user_id)',
    recipient_group      VARCHAR(100)  NULL     COMMENT '수신자 그룹',
    recipient_name       VARCHAR(50)   NOT NULL COMMENT '수신자 이름',
    recipient_phone      VARCHAR(20)   NULL     COMMENT '수신자 핸드폰',
    recipient_call       VARCHAR(20)   NULL     COMMENT '수신자 전화',
    recipient_email      VARCHAR(100)  NULL     COMMENT '수신자 이메일',
    
    ribbon_congratulation VARCHAR(255) NULL     COMMENT '경조사어(리본)',
    ribbon_sender        VARCHAR(255)  NULL     COMMENT '보내는이(리본)',
    card_message         TEXT          NULL     COMMENT '카드메세지',
    special_requests     TEXT          NULL     COMMENT '기타 요구사항',
    
    registed_datetime    TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '등록일시',
    updated_datetime     TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '수정일시',
    
    PRIMARY KEY (order_item_id),
    CONSTRAINT fk_order_to_order_id 
        FOREIGN KEY (order_id) REFERENCES order_from (order_id) 
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_order_to_product_code 
        FOREIGN KEY (product_code) REFERENCES product (product_id) 
        ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT fk_order_to_recipient_id 
        FOREIGN KEY (recipient_user_id) REFERENCES users (user_id) 
        ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='주문 상세 상품(수신자/배송) 테이블';

CREATE TABLE item_code (
    group_code        VARCHAR(50)  NOT NULL DEFAULT 'ITEM_GROUP' COMMENT '그룹/대분류 코드',
    code              VARCHAR(50)  NOT NULL COMMENT '상세 품목 코드',
    code_name         VARCHAR(100) NOT NULL COMMENT '품목명 (화면 표시용)',
    file_path         VARCHAR(500) NULL     COMMENT '품목 대표 이미지/파일 경로 (NULL 허용)',
    sort_order        INT          NOT NULL DEFAULT 1 COMMENT '정렬 순서',
    is_use            CHAR(1)      NOT NULL DEFAULT 'Y' COMMENT '사용 여부 (Y/N)',
    description       VARCHAR(255) NULL     COMMENT '비고 및 상세 설명',
    registed_datetime TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '등록일시',
    updated_datetime  TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '수정일시',
    PRIMARY KEY (group_code, code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='거래품목 코드 마스터 테이블';

CREATE TABLE purchase_bill (
    purchase_bill_id   BIGINT       AUTO_INCREMENT PRIMARY KEY COMMENT '거래서 고유 ID (PK)',
    bill_date          DATE         NOT NULL COMMENT '거래일자',
    category_major     VARCHAR(50)  NOT NULL COMMENT '과목-대 (예: 자산, 소모품비)',
    category_minor     VARCHAR(50)  NOT NULL COMMENT '과목-소 (예: 비품, 사무용품비)',
    transaction_detail VARCHAR(255) NOT NULL COMMENT '거래내용',
    vendor             VARCHAR(100) NOT NULL COMMENT '거래처',
    total_amount       DECIMAL(13,2) NOT NULL COMMENT '거래금액',
    note               VARCHAR(100) NOT NULL COMMENT '비고 (세금계산서, 카드, 현금영수증 등)',
    file_path          VARCHAR(500) NULL     COMMENT '파일경로 (영수증/첨부파일, NULL 허용)',
    comment            TEXT         NULL     COMMENT '코멘트 (NULL 허용)',
    registed_datetime  TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '등록일시',
    updated_datetime   TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '수정일시',

    INDEX idx_purchase_bill_date (bill_date),
    INDEX idx_purchase_vendor (vendor)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='거래서 메인 테이블';

CREATE TABLE purchase_items (
    purchase_item_id   BIGINT        AUTO_INCREMENT PRIMARY KEY COMMENT '거래목록 고유 ID (PK)',
    purchase_bill_id   BIGINT        NOT NULL COMMENT '거래서 아이디 (FK: purchase_bill.purchase_bill_id)',
    item_date          DATE          NOT NULL COMMENT '날짜',
    transaction_detail VARCHAR(255)  NOT NULL COMMENT '거래내용',
    item_group_code    VARCHAR(50)   NOT NULL DEFAULT 'ITEM_GROUP' COMMENT '품목 그룹 코드 (FK)',
    item_code          VARCHAR(50)   NOT NULL COMMENT '거래품목 코드 (FK)',
    unit_price         DECIMAL(13,2) NOT NULL DEFAULT 0.00 COMMENT '단가',
    unit_discount      DECIMAL(13,2) NOT NULL DEFAULT 0.00 COMMENT '단가할인',
    unit               VARCHAR(20)   NOT NULL COMMENT '단위 (예: 개, 박스, 대 등)',
    quantity           INT           NOT NULL DEFAULT 1 COMMENT '수량',
    total_discount     DECIMAL(13,2) NOT NULL DEFAULT 0.00 COMMENT '총액할인',
    total_amount       DECIMAL(13,2) NOT NULL COMMENT '총액',
    file_path          VARCHAR(500)  NULL     COMMENT '파일경로 (NULL 허용)',
    comment            TEXT          NULL     COMMENT '코멘트 (NULL 허용)',
    registed_datetime  TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '등록일시',
    updated_datetime   TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '수정일시',

    CONSTRAINT fk_purchase_items_bill_id 
        FOREIGN KEY (purchase_bill_id) 
        REFERENCES purchase_bill (purchase_bill_id) 
        ON DELETE CASCADE 
        ON UPDATE CASCADE,

    CONSTRAINT fk_purchase_items_item_code 
        FOREIGN KEY (item_group_code, item_code) 
        REFERENCES item_code (group_code, code) 
        ON UPDATE CASCADE,

    INDEX idx_purchase_items_bill_id (purchase_bill_id),
    INDEX idx_purchase_items_date (item_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='거래목록 상세 테이블';