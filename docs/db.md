https://dbdiagram.io/d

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
// 3. 상품 마스터
// =====================================================
Table product {
  product_id bigint [pk, increment, note: '상품 내부 식별자']
  product_code varchar(30) [not null, unique, note: '상품 표시 코드']

  product_category_code varchar(100) [note: '상품 구분 코드']
  product_name varchar(100) [not null, note: '상품명']

  flower_info varchar(255) [note: '꽃 구성 정보']
  pot_info varchar(255) [note: '화분 구성 정보']

  cost_price decimal(13,2) [not null, default: 0, note: '원가']
  fixed_price decimal(13,2) [not null, default: 0, note: '판매 확정 단가']

  image_path varchar(500) [note: '상품 이미지 경로']
  remarks text [note: '기타 사항']

  is_active char(1) [not null, default: 'Y', note: '활성화 여부 (Y/N)']

  created_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  created_by bigint
  updated_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  updated_by bigint

  indexes {
    product_category_code
    product_name
    (is_active, product_category_code)
    (is_active, product_name)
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

  order_step_code varchar(100) [not null, note: '주문 전체 진행 단계 코드']

  orderer_member_id bigint [note: '발주 회원 ID']

  orderer_group varchar(100) [note: '주문 당시 발주자 그룹']
  orderer_name varchar(50) [not null, note: '주문 당시 발주자 이름']
  orderer_mobile_phone varchar(20) [note: '주문 당시 발주자 휴대전화번호']
  orderer_telephone varchar(20) [note: '주문 당시 발주자 일반 전화번호']
  orderer_email varchar(100) [note: '주문 당시 발주자 이메일']

  trade_status_code varchar(100) [not null, note: '거래 상태 코드']
  trade_type_code varchar(50) [note: '외부 결제 또는 거래 코드']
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
    trade_status_code

    (order_step_code, ordered_at)
    (trade_status_code, ordered_at)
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

  current_step_code varchar(100) [not null, note: '현재 주문 진행 단계 코드']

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

  previous_step_code varchar(100) [note: '변경 전 단계 코드']
  current_step_code varchar(100) [not null, note: '변경 후 단계 코드']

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
Table purchase_bill {
  purchase_bill_id bigint [pk, increment, note: '거래서 내부 식별자']

  bill_date date [not null, note: '거래서 기준 일자']

  category_major_code varchar(100) [not null, note: '대분류 계정과목 코드']
  category_minor_code varchar(100) [not null, note: '소분류 계정과목 코드']

  transaction_detail varchar(255) [not null, note: '거래 내용']
  vendor_name varchar(100) [not null, note: '거래처명']

  total_amount decimal(13,2) [not null, default: 0, note: '거래서 전체 금액']

  trade_type_code varchar(100) [not null, note: '지급 유형 코드']
  file_path varchar(500) [note: '영수증 또는 첨부파일 경로']
  remarks text [note: '기타 사항']

  created_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  created_by bigint
  updated_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  updated_by bigint

  indexes {
    bill_date
    category_major_code
    category_minor_code
    trade_type_code
    vendor_name

    (category_major_code, category_minor_code, bill_date)
    (vendor_name, bill_date)
  }
}


// =====================================================
// 8. 거래서 상세
// =====================================================
Table purchase_items {
  purchase_item_id bigint [pk, increment, note: '거래서 상세 내부 식별자']
  purchase_bill_id bigint [not null, note: '거래서 헤더 ID']

  item_date date [not null, note: '개별 품목 거래 일자']
  transaction_detail varchar(255) [not null, note: '개별 거래 내용']

  item_code varchar(100) [not null, note: '거래 품목 코드']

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
    purchase_bill_id
    item_date
    item_code

    (purchase_bill_id, item_date)
    (item_code, item_date)
  }
}


// =====================================================
// Foreign Key Relationships
// =====================================================

// -----------------------------------------------------
// 회원 및 상품 공통 코드
// -----------------------------------------------------
Ref: members.member_category_code > common_code.code [
  delete: set null,
  update: cascade
]

Ref: product.product_category_code > common_code.code [
  delete: set null,
  update: cascade
]


// -----------------------------------------------------
// 주문 헤더
// -----------------------------------------------------
Ref: order_header.orderer_member_id > members.member_id [
  delete: set null,
  update: cascade
]

Ref: order_header.order_step_code > common_code.code [
  delete: restrict,
  update: cascade
]

Ref: order_header.trade_status_code > common_code.code [
  delete: restrict,
  update: cascade
]

Ref: order_header.trade_type_code > common_code.code [
  delete: restrict,
  update: cascade
]

// -----------------------------------------------------
// 주문 상세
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

Ref: order_detail.current_step_code > common_code.code [
  delete: restrict,
  update: cascade
]


// -----------------------------------------------------
// 주문 상세 단계 변경 이력
// -----------------------------------------------------
Ref: order_detail_step_history.order_detail_id > order_detail.order_detail_id [
  delete: cascade,
  update: cascade
]

Ref: order_detail_step_history.previous_step_code > common_code.code [
  delete: restrict,
  update: cascade
]

Ref: order_detail_step_history.current_step_code > common_code.code [
  delete: restrict,
  update: cascade
]

Ref: order_detail_step_history.changed_by > members.member_id [
  delete: set null,
  update: cascade
]


// -----------------------------------------------------
// 거래서 헤더
// -----------------------------------------------------
Ref: purchase_bill.category_major_code > common_code.code [
  delete: restrict,
  update: cascade
]

Ref: purchase_bill.category_minor_code > common_code.code [
  delete: restrict,
  update: cascade
]

Ref: purchase_bill.trade_type_code > common_code.code [
  delete: restrict,
  update: cascade
]


// -----------------------------------------------------
// 거래서 상세
// -----------------------------------------------------
Ref: purchase_items.purchase_bill_id > purchase_bill.purchase_bill_id [
  delete: cascade,
  update: cascade
]

Ref: purchase_items.item_code > common_code.code [
  delete: restrict,
  update: cascade
]