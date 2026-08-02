// =====================================================
// 1. 공통 코드 마스터
// =====================================================
Table common_code {
  code varchar(100) [pk, note: '시스템 전체에서 유일한 공통 코드']

  table_name varchar(100) [not null, note: '대표 사용 테이블명 또는 업무 영역명']
  column_name varchar(100) [not null, note: '대표 사용 컬럼명']

  code_name varchar(100) [not null, note: '화면 표시용 코드명']
  sort_order integer [not null, default: 1, note: '정렬 순서']
  is_active char(1) [not null, default: 'Y', note: '활성화 여부 (Y/N)']
  description varchar(255) [note: '코드 설명']

  created_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  created_by bigint
  updated_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  updated_by bigint

  indexes {
    (table_name, column_name, sort_order)
    (table_name, column_name, is_active)
  }
}


// =====================================================
// 1-1. 주문 진행 단계 코드 마스터
// =====================================================
Table step_code {
  id bigint [pk, increment, note: '진행 단계 코드 내부 식별자']
  code varchar(100) [not null, unique, note: '진행 단계 코드 (시스템 유일)']

  cate_1 varchar(50) [not null, note: '대분류 (예: 주문, 제작, 배송)']
  cate_2 varchar(50) [note: '중분류']

  code_name varchar(100) [not null, note: '화면 표시용 코드명']
  sort_order integer [not null, default: 1, note: '정렬 순서']
  is_active char(1) [not null, default: 'Y', note: '활성화 여부 (Y/N)']
  description varchar(255) [note: '코드 설명']

  created_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  created_by bigint
  updated_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  updated_by bigint

  indexes {
    code
    cate_1
    cate_2
    (cate_1, cate_2, sort_order)
    (is_active, sort_order)
  }
}


// =====================================================
// 1-2. 거래 및 정산/결제 코드 마스터
// =====================================================
Table account_code {
  id bigint [pk, increment, note: '거래/정산 코드 내부 식별자']
  code varchar(100) [not null, unique, note: '거래/정산 코드 (시스템 유일)']

  cate_1 varchar(50) [not null, note: '대분류 (예: 과목, 세목, 지급방법, 지급현황)']
  cate_2 varchar(50) [note: '중분류']

  code_name varchar(100) [not null, note: '화면 표시용 코드명']
  sort_order integer [not null, default: 1, note: '정렬 순서']
  is_active char(1) [not null, default: 'Y', note: '활성화 여부 (Y/N)']
  description varchar(255) [note: '코드 설명']

  created_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  created_by bigint
  updated_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  updated_by bigint

  indexes {
    code
    cate_1
    cate_2
    (cate_1, cate_2, sort_order)
    (is_active, sort_order)
  }
}


// =====================================================
// 2. 회원 및 관계자 정보
// =====================================================
Table members {
  member_id bigint [pk, increment, note: '회원 내부 식별자']
  member_no varchar(30) [not null, unique, note: '회원 표시번호 또는 업무번호']

  member_category_code varchar(100) [note: '회원 구분 코드']
  member_group varchar(100) [not null, note: '그룹 또는 소속']

  member_name varchar(50) [not null, note: '회원 또는 관계자 이름']
  mobile_phone varchar(20) [note: '휴대전화번호']
  telephone varchar(20) [note: '일반 전화번호']
  email varchar(100) [note: '이메일 주소']

  is_active char(1) [not null, default: 'Y', note: '활성화 여부 (Y/N)']

  created_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  created_by bigint
  updated_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  updated_by bigint

  indexes {
    member_category_code
    member_group
    member_name
    mobile_phone
    email
    (is_active, member_name)
  }
}


// =====================================================
// 3. 상품 및 소재 마스터
// =====================================================
Table product {
  product_id bigint [pk, increment, note: '상품/소재 내부 식별자']
  product_code varchar(30) [not null, unique, note: '상품/소재 표시 코드']

  cate_1 varchar(50) [not null, note: '대분류 (예: 식물, 자재, 세트상품)']
  cate_2 varchar(50) [note: '중분류 (예: 동양난, 관엽, 주름화분)']

  product_name varchar(100) [not null, note: '상품/소재명']

  cost_price decimal(13,2) [not null, default: 0, note: '원가/입고 단가']
  fixed_price decimal(13,2) [not null, default: 0, note: '판매 확정 단가']

  stock_quantity integer [not null, default: 0, note: '현재 재고 수량 (소재 관리용)']
  is_set char(1) [not null, default: 'N', note: '완제품/조합 상품 여부 (Y: 완제품, N: 개별 자재/소재)']

  image_path varchar(500) [note: '상품/소재 이미지 경로']
  remarks text [note: '기타 사항']

  is_active char(1) [not null, default: 'Y', note: '활성화 여부 (Y/N)']

  created_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  created_by bigint
  updated_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  updated_by bigint

  indexes {
    cate_1
    cate_2
    (cate_1, cate_2)
    product_name
    is_set
    (is_active, cate_1)
    (is_active, product_name)
  }
}


// =====================================================
// 3-1. 세트/완제품 구성품 관계 (BOM)
// =====================================================
Table product_composition {
  composition_id bigint [pk, increment, note: '구성 관계 내부 식별자']
  parent_product_id bigint [not null, note: '상위 완제품/세트 ID (product.product_id)']
  child_product_id bigint [not null, note: '하위 구성 자재/소재 ID (product.product_id)']

  quantity integer [not null, default: 1, note: '완제품 1개 제작 시 필요한 소요 수량']

  created_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  created_by bigint
  updated_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  updated_by bigint

  indexes {
    (parent_product_id, child_product_id) [unique]
    parent_product_id
    child_product_id
  }
}


// =====================================================
// 4. 주문 헤더
// =====================================================
Table order_header {
  order_id bigint [pk, increment, note: '주문 내부 식별자']
  order_no varchar(30) [not null, unique, note: '화면 표시용 주문번호']

  ordered_at datetime [not null, default: `CURRENT_TIMESTAMP`, note: '주문 접수 일시']
  requested_delivery_at datetime [note: '주문 전체 공통 배달 희망 일시']
  completed_at datetime [note: '모든 주문 상세가 완료된 일시']

  order_step_code varchar(100) [not null, note: '주문 전체 진행 단계 코드 (step_code 참조)']

  orderer_member_id bigint [note: '발주 회원 ID']

  orderer_group varchar(100) [note: '주문 당시 발주자 그룹']
  orderer_name varchar(50) [not null, note: '주문 당시 발주자 이름']
  orderer_mobile_phone varchar(20) [note: '주문 당시 발주자 휴대전화번호']
  orderer_telephone varchar(20) [note: '주문 당시 발주자 일반 전화번호']
  orderer_email varchar(100) [note: '주문 당시 발주자 이메일']

  // 정산/결제 관련 코드 모음
  account_status_code varchar(100) [not null, note: '지급현황 코드 (account_code 참조 - 예: 완납, 미납)']
  account_method_code varchar(100) [note: '지급방법 코드 (account_code 참조 - 예: 카드, 계좌이체)']

  trade_amount decimal(13,2) [not null, default: 0, note: '최종 거래 금액']
  traded_at datetime [note: '거래 처리 일시']
  trader_name varchar(50) [note: '거래 처리자 이름']

  created_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  created_by bigint
  updated_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  updated_by bigint

  indexes {
    ordered_at
    requested_delivery_at
    completed_at

    orderer_member_id
    order_step_code
    account_status_code
    account_method_code

    (order_step_code, ordered_at)
    (account_status_code, ordered_at)
    (orderer_member_id, ordered_at)
  }
}


// =====================================================
// 5. 주문 상세
// =====================================================
Table order_detail {
  order_detail_id bigint [pk, increment, note: '주문 상세 내부 식별자']
  order_id bigint [not null, note: '주문 헤더 ID']

  requested_delivery_at datetime [not null, note: '개별 상품 배달 희망 일시']
  completed_at datetime [note: '개별 주문 상세 완료 일시']

  current_step_code varchar(100) [not null, note: '현재 주문 진행 단계 코드 (step_code 참조)']

  product_id bigint [note: '참조 상품 ID']
  product_name varchar(100) [not null, note: '주문 당시 상품명']

  unit_price decimal(13,2) [not null, default: 0, note: '주문 당시 단가']
  unit_discount decimal(13,2) [not null, default: 0, note: '단가 할인 금액']
  quantity integer [not null, default: 1, note: '주문 수량']
  total_discount decimal(13,2) [not null, default: 0, note: '총 할인 금액']
  total_amount decimal(13,2) [not null, default: 0, note: '주문 상세 최종 금액']

  zipcode varchar(10) [note: '우편번호']
  delivery_address varchar(255) [not null, note: '기본 배달 주소']
  delivery_detail_address varchar(255) [not null, note: '상세 배달 주소']

  recipient_member_id bigint [note: '수신 회원 ID']

  recipient_group varchar(100) [note: '주문 당시 수신자 그룹']
  recipient_name varchar(50) [not null, note: '주문 당시 수신자 이름']
  recipient_mobile_phone varchar(20) [note: '주문 당시 수신자 휴대전화번호']
  recipient_telephone varchar(20) [note: '주문 당시 수신자 일반 전화번호']
  recipient_email varchar(100) [note: '주문 당시 수신자 이메일']

  ribbon_congratulation varchar(255) [note: '경조사 문구']
  ribbon_sender varchar(255) [note: '리본 보내는 사람']
  card_message text [note: '카드 메시지']
  special_requests text [note: '기타 요청 사항']

  created_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  created_by bigint
  updated_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  updated_by bigint

  indexes {
    order_id
    product_id
    recipient_member_id
    current_step_code
    requested_delivery_at
    completed_at

    (order_id, current_step_code)
    (current_step_code, requested_delivery_at)
    (recipient_member_id, requested_delivery_at)
  }
}


// =====================================================
// 6. 주문 상세 단계 변경 이력
// =====================================================
Table order_detail_step_history {
  step_history_id bigint [pk, increment, note: '주문 단계 변경 이력 ID']

  order_detail_id bigint [not null, note: '주문 상세 ID']

  previous_step_code varchar(100) [note: '변경 전 단계 코드 (step_code 참조)']
  current_step_code varchar(100) [not null, note: '변경 후 단계 코드 (step_code 참조)']

  changed_at datetime [not null, default: `CURRENT_TIMESTAMP`, note: '단계 변경 일시']
  changed_by bigint [note: '단계를 변경한 회원 ID']

  change_reason varchar(255) [note: '단계 변경 사유']
  remarks text [note: '기타 사항']

  created_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  created_by bigint
  updated_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  updated_by bigint

  indexes {
    order_detail_id
    previous_step_code
    current_step_code
    changed_at
    changed_by

    (order_detail_id, changed_at)
    (order_detail_id, current_step_code, changed_at)
  }
}


// =====================================================
// 7. 거래서 헤더
// =====================================================
Table transaction_bill {
  transaction_bill_id bigint [pk, increment, note: '거래서 내부 식별자']

  bill_date date [not null, note: '거래서 기준 일자']
  transaction_detail varchar(255) [not null, note: '거래 내용']
  vendor_name varchar(100) [not null, note: '거래처명']

  // 정산/결제 관련 코드 모음
  account_group_code varchar(100) [not null, note: '과목 코드 (account_code 참조 - 예: 수입, 비용)']
  account_group_detail_code varchar(100) [not null, note: '세목 코드 (account_code 참조 - 예: 매출, 급료)']
  account_method_code varchar(100) [not null, note: '지급방법 코드 (account_code 참조 - 예: 세금계산서, 카드)']
  account_status_code varchar(100) [note: '지급현황 코드 (account_code 참조 - 예: 완납, 미납)']

  total_amount decimal(13,2) [not null, default: 0, note: '거래서 전체 금액']

  file_path varchar(500) [note: '영수증 또는 첨부파일 경로']
  remarks text [note: '기타 사항']

  created_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  created_by bigint
  updated_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  updated_by bigint

  indexes {
    bill_date
    vendor_name
    account_group_code
    account_group_detail_code
    account_method_code
    account_status_code

    (account_group_code, account_group_detail_code, bill_date)
    (vendor_name, bill_date)
  }
}


// =====================================================
// 8. 거래서 상세
// =====================================================
Table transaction_items {
  transaction_item_id bigint [pk, increment, note: '거래서 상세 내부 식별자']
  transaction_bill_id bigint [not null, note: '거래서 헤더 ID']

  item_date date [not null, note: '개별 품목 거래 일자']
  transaction_detail varchar(255) [not null, note: '개별 거래 내용']

  product_id bigint [not null, note: '거래 품목/상품 ID (product.product_id 참조)']

  unit_price decimal(13,2) [not null, default: 0, note: '단가']
  unit_discount decimal(13,2) [not null, default: 0, note: '단가 할인 금액']
  unit_measurement varchar(100) [not null, note: '단위']
  quantity integer [not null, default: 1, note: '수량']
  total_discount decimal(13,2) [not null, default: 0, note: '총액 할인 금액']
  total_amount decimal(13,2) [not null, default: 0, note: '최종 금액']

  file_path varchar(500) [note: '상세 첨부파일 경로']
  remarks text [note: '기타 사항']

  created_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  created_by bigint
  updated_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  updated_by bigint

  indexes {
    transaction_bill_id
    product_id
    item_date

    (transaction_bill_id, item_date)
    (product_id, item_date)
  }
}


// =====================================================
// Foreign Key Relationships
// =====================================================

// -----------------------------------------------------
// 회원 공통 코드
// -----------------------------------------------------
Ref: members.member_category_code > common_code.code [
  delete: set null,
  update: cascade
]


// -----------------------------------------------------
// 상품 구성품(BOM) 및 거래서 품목
// -----------------------------------------------------
Ref: product_composition.parent_product_id > product.product_id [
  delete: cascade,
  update: cascade
]

Ref: product_composition.child_product_id > product.product_id [
  delete: restrict,
  update: cascade
]

Ref: transaction_items.product_id > product.product_id [
  delete: restrict,
  update: cascade
]


// -----------------------------------------------------
// 주문 헤더 참조
// -----------------------------------------------------
Ref: order_header.orderer_member_id > members.member_id [
  delete: set null,
  update: cascade
]

Ref: order_header.order_step_code > step_code.code [
  delete: restrict,
  update: cascade
]

Ref: order_header.account_status_code > account_code.code [
  delete: restrict,
  update: cascade
]

Ref: order_header.account_method_code > account_code.code [
  delete: restrict,
  update: cascade
]


// -----------------------------------------------------
// 주문 상세 참조
// -----------------------------------------------------
Ref: order_detail.order_id > order_header.order_id [
  delete: cascade,
  update: cascade
]

Ref: order_detail.product_id > product.product_id [
  delete: set null,
  update: cascade
]

Ref: order_detail.recipient_member_id > members.member_id [
  delete: set null,
  update: cascade
]

Ref: order_detail.current_step_code > step_code.code [
  delete: restrict,
  update: cascade
]


// -----------------------------------------------------
// 주문 상세 단계 변경 이력 참조
// -----------------------------------------------------
Ref: order_detail_step_history.order_detail_id > order_detail.order_detail_id [
  delete: cascade,
  update: cascade
]

Ref: order_detail_step_history.previous_step_code > step_code.code [
  delete: restrict,
  update: cascade
]

Ref: order_detail_step_history.current_step_code > step_code.code [
  delete: restrict,
  update: cascade
]

Ref: order_detail_step_history.changed_by > members.member_id [
  delete: set null,
  update: cascade
]


// -----------------------------------------------------
// 거래서 헤더 참조
// -----------------------------------------------------
Ref: transaction_bill.account_group_code > account_code.code [
  delete: restrict,
  update: cascade
]

Ref: transaction_bill.account_group_detail_code > account_code.code [
  delete: restrict,
  update: cascade
]

Ref: transaction_bill.account_method_code > account_code.code [
  delete: restrict,
  update: cascade
]

Ref: transaction_bill.account_status_code > account_code.code [
  delete: restrict,
  update: cascade
]


// -----------------------------------------------------
// 거래서 상세 참조
// -----------------------------------------------------
Ref: transaction_items.transaction_bill_id > transaction_bill.transaction_bill_id [
  delete: cascade,
  update: cascade
]