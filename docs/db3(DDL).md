// =====================================================
// Project: Flower Shop Integrated Management
// File: schema_ddl_inventory_management.dbml
//
// Naming convention
// 1. 모든 테이블 PK: <table_name>_id BIGINT AUTO INCREMENT
// 2. 모든 FK: 참조 대상 또는 업무 의미 + _id
// 3. 업무용 code 값은 UNIQUE로 유지하고 FK에는 사용하지 않음
// 4. 생성/수정 사용자 FK: created_by_user_id / updated_by_user_id
// =====================================================

Project flower_shop_management {
  database_type: 'MySQL'
  Note: '상품 마스터와 거래 당시 구매명세를 분리하고, 가변 규격·단위량·수량 및 선택적 재고 반영을 지원하는 스키마'
}


// =====================================================
// 1. 공통 코드
// =====================================================
Table common_code {
  common_code_id bigint [pk, increment]
  code_group varchar(100) [not null]
  code varchar(100) [not null]
  code_name varchar(100) [not null]
  sort_order integer [not null, default: 1]
  is_active char(1) [not null, default: 'Y']
  description varchar(255)

  created_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  created_by_user_id bigint
  updated_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  updated_by_user_id bigint

  indexes {
    (code_group, code) [unique]
    (code_group, sort_order)
    (code_group, is_active)
  }
}


// =====================================================
// 2. 시스템 사용자
// =====================================================
Table system_user {
  system_user_id bigint [pk, increment]
  login_id varchar(100) [not null, unique]
  user_name varchar(100) [not null]
  email varchar(150) [unique]
  mobile_phone varchar(20)

  role_code_id bigint [not null, note: 'common_code의 USER_ROLE 코드 ID']

  password_hash varchar(255) [not null, note: 'Argon2id 또는 bcrypt 단방향 해시 결과']
  password_algorithm varchar(30) [not null, default: 'ARGON2ID']
  password_error_count integer [not null, default: 0]
  password_changed_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  must_change_password char(1) [not null, default: 'N']
  locked_until datetime
  last_login_at datetime
  is_active char(1) [not null, default: 'Y']

  created_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  created_by_user_id bigint
  updated_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  updated_by_user_id bigint

  indexes {
    login_id [unique]
    email [unique]
    role_code_id
    locked_until
    (is_active, user_name)
  }
}


// =====================================================
// 3. 진행 단계 코드
// =====================================================
Table step_code {
  step_code_id bigint [pk, increment]
  code varchar(100) [not null, unique]
  step_type varchar(50) [not null]
  parent_step_code_id bigint
  code_name varchar(100) [not null]
  sort_order integer [not null, default: 1]
  is_active char(1) [not null, default: 'Y']
  description varchar(255)

  created_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  created_by_user_id bigint
  updated_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  updated_by_user_id bigint

  indexes {
    code [unique]
    step_type
    parent_step_code_id
    (step_type, is_active, sort_order)
    (parent_step_code_id, is_active, sort_order)
  }
}


// =====================================================
// 4. 회계 코드
// =====================================================
Table account_code {
  account_code_id bigint [pk, increment]
  code varchar(100) [not null, unique]
  code_type varchar(50) [not null]
  parent_account_code_id bigint
  code_name varchar(100) [not null]
  sort_order integer [not null, default: 1]
  is_active char(1) [not null, default: 'Y']
  description varchar(255)

  created_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  created_by_user_id bigint
  updated_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  updated_by_user_id bigint

  indexes {
    code [unique]
    code_type
    parent_account_code_id
    (code_type, is_active, sort_order)
    (parent_account_code_id, is_active, sort_order)
  }
}


// =====================================================
// 5. 회원 및 관계자
// =====================================================
Table member {
  member_id bigint [pk, increment]
  member_no varchar(30) [not null, unique]
  member_category_code_id bigint
  member_group varchar(100) [not null]
  member_name varchar(50) [not null]
  mobile_phone varchar(20)
  telephone varchar(20)
  email varchar(100)
  is_active char(1) [not null, default: 'Y']

  created_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  created_by_user_id bigint
  updated_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  updated_by_user_id bigint

  indexes {
    member_no [unique]
    member_category_code_id
    member_group
    member_name
    mobile_phone
    email
    (is_active, member_name)
  }
}


// =====================================================
// 6. 상품 및 소재
// =====================================================
Table product {
  product_id bigint [pk, increment]
  product_code varchar(30) [not null, unique]
  category_code_id bigint [not null]
  product_name varchar(100) [not null]

  cost_price decimal(13,2) [not null, default: 0]
  fixed_price decimal(13,2) [not null, default: 0]

  inventory_management_type_code_id bigint [not null, note: 'common_code의 INVENTORY_MANAGEMENT_TYPE 코드 ID: EXACT, STANDARD, PERIODIC, NONE']
  inventory_unit_code_id bigint [note: '수량 관리 상품의 재고 기준 단위. 수량관리안함(NONE)이면 NULL 허용']

  stock_quantity decimal(13,3) [not null, default: 0, note: '수량 관리 상품의 현재 전산 재고. NONE 상품은 0 유지']
  safety_stock_quantity decimal(13,3) [not null, default: 0, note: '재고 기준 단위의 안전재고']
  stock_count_cycle_code_id bigint [note: 'common_code의 STOCK_COUNT_CYCLE 코드 ID: DAILY, WEEKLY, MONTHLY, QUARTERLY']

  is_set char(1) [not null, default: 'N']
  image_path varchar(500)
  remarks text
  is_active char(1) [not null, default: 'Y']

  created_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  created_by_user_id bigint
  updated_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  updated_by_user_id bigint

  indexes {
    product_code [unique]
    category_code_id
    inventory_management_type_code_id
    inventory_unit_code_id
    stock_count_cycle_code_id
    product_name
    is_set
    (is_active, category_code_id)
    (is_active, product_name)
  }
}


// =====================================================
// 7. 상품 구성
// =====================================================
Table product_composition {
  product_composition_id bigint [pk, increment]
  parent_product_id bigint [not null]
  child_product_id bigint [not null]
  standard_quantity decimal(13,3) [not null, default: 1, note: '완제품 1개 제작 시 사용하는 자재의 표준 수량']
  loss_rate decimal(5,2) [not null, default: 0, note: '표준 사용량에 추가 적용할 예상 손실률(%)']
  auto_deduct_yn char(1) [not null, default: 'Y', note: '주문 제작 또는 출고 처리 시 자동 차감 여부']
  is_optional char(1) [not null, default: 'N', note: '선택 구성품 여부']
  remarks varchar(500)

  created_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  created_by_user_id bigint
  updated_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  updated_by_user_id bigint

  indexes {
    (parent_product_id, child_product_id) [unique]
    parent_product_id
    child_product_id
  }
}


// =====================================================
// 8. 주문 헤더
// =====================================================
Table order_header {
  order_header_id bigint [pk, increment]
  order_no varchar(30) [not null, unique]
  ordered_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  requested_delivery_at datetime
  completed_at datetime

  order_step_code_id bigint [not null]
  orderer_member_id bigint
  orderer_group varchar(100)
  orderer_name varchar(50) [not null]
  orderer_mobile_phone varchar(20)
  orderer_telephone varchar(20)
  orderer_email varchar(100)

  account_status_code_id bigint [not null]
  account_method_code_id bigint
  trade_amount decimal(13,2) [not null, default: 0]
  settled_amount decimal(13,2) [not null, default: 0]
  settlement_due_date date
  settled_at datetime
  trader_name varchar(50)

  created_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  created_by_user_id bigint
  updated_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  updated_by_user_id bigint

  indexes {
    order_no [unique]
    ordered_at
    requested_delivery_at
    completed_at
    order_step_code_id
    orderer_member_id
    account_status_code_id
    account_method_code_id
    settlement_due_date
    (order_step_code_id, ordered_at)
    (account_status_code_id, ordered_at)
    (orderer_member_id, ordered_at)
  }
}


// =====================================================
// 9. 주문 상세
// =====================================================
Table order_detail {
  order_detail_id bigint [pk, increment]
  order_header_id bigint [not null]
  requested_delivery_at datetime [not null]
  completed_at datetime
  current_step_code_id bigint [not null]

  product_id bigint
  product_name varchar(100) [not null]
  unit_price decimal(13,2) [not null, default: 0]
  unit_discount decimal(13,2) [not null, default: 0]
  quantity decimal(13,3) [not null, default: 1]
  total_discount decimal(13,2) [not null, default: 0]
  total_amount decimal(13,2) [not null, default: 0]

  zipcode varchar(10)
  delivery_address varchar(255) [not null]
  delivery_detail_address varchar(255) [not null]

  recipient_member_id bigint
  recipient_group varchar(100)
  recipient_name varchar(50) [not null]
  recipient_mobile_phone varchar(20)
  recipient_telephone varchar(20)
  recipient_email varchar(100)

  ribbon_congratulation varchar(255)
  ribbon_sender varchar(255)
  card_message text
  special_requests text

  created_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  created_by_user_id bigint
  updated_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  updated_by_user_id bigint

  indexes {
    order_header_id
    current_step_code_id
    product_id
    recipient_member_id
    requested_delivery_at
    completed_at
    (order_header_id, current_step_code_id)
    (current_step_code_id, requested_delivery_at)
  }
}


// =====================================================
// 10. 주문 상세 단계 이력
// =====================================================
Table order_detail_step_history {
  order_detail_step_history_id bigint [pk, increment]
  order_detail_id bigint [not null]
  previous_step_code_id bigint
  current_step_code_id bigint [not null]
  changed_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  changed_by_user_id bigint
  change_reason varchar(255)
  remarks text

  created_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  created_by_user_id bigint
  updated_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  updated_by_user_id bigint

  indexes {
    order_detail_id
    previous_step_code_id
    current_step_code_id
    changed_at
    changed_by_user_id
    (order_detail_id, changed_at)
  }
}


// =====================================================
// 11. 거래 헤더
// =====================================================
Table transaction_header {
  transaction_header_id bigint [pk, increment]
  transaction_no varchar(30) [not null, unique]
  transaction_date date [not null]
  order_header_id bigint [note: '주문 매출과 연결하는 선택 FK. 매입·일반비용 거래는 NULL']
  transaction_type_code_id bigint [not null]
  transaction_detail varchar(255) [not null]
  vendor_name varchar(100) [not null]

  account_detail_code_id bigint [not null]
  account_method_code_id bigint [not null]
  account_status_code_id bigint [not null]

  total_amount decimal(13,2) [not null, default: 0]
  settled_amount decimal(13,2) [not null, default: 0]
  settlement_due_date date
  settled_at datetime
  remarks text

  created_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  created_by_user_id bigint
  updated_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  updated_by_user_id bigint

  indexes {
    transaction_no [unique]
    transaction_date
    order_header_id
    transaction_type_code_id
    account_detail_code_id
    account_method_code_id
    account_status_code_id
    vendor_name
    settlement_due_date
    (account_detail_code_id, transaction_date)
    (vendor_name, transaction_date)
  }
}


// =====================================================
// 12. 거래 상세
// =====================================================
Table transaction_item {
  transaction_item_id bigint [pk, increment]
  transaction_header_id bigint [not null]
  item_date date [not null]

  product_id bigint [note: '기존 상품 선택 또는 신규 상품 생성 후 연결. 임차료·수수료 등 비상품 비용은 NULL 허용']
  item_name varchar(100) [not null, note: '거래 당시 품목명 스냅샷. product 상품명이 변경되어도 원거래 명칭 보존']
  specification varchar(100) [note: '중짜, 대짜, 고운입자, 폭 25mm 등 거래 당시 규격']

  unit_quantity decimal(13,3) [not null, default: 1, note: '구매 단위 1개에 포함된 내용량. 예: 마사토 10kg이면 10, 동양난 1개면 1']
  unit_code_id bigint [not null, note: '단위량의 단위 코드. 예: KG, L, M, EA']
  quantity decimal(13,3) [not null, default: 1, note: '구매 개수 또는 거래 수량. 예: 10kg 마사토 3포이면 3']

  unit_price decimal(13,2) [not null, default: 0, note: '구매 단위 1개당 단가']
  unit_discount decimal(13,2) [not null, default: 0]
  supply_amount decimal(13,2) [not null, default: 0]
  tax_amount decimal(13,2) [not null, default: 0]
  total_discount decimal(13,2) [not null, default: 0]
  total_amount decimal(13,2) [not null, default: 0]

  inventory_reflected_yn char(1) [not null, default: 'N', note: '해당 거래 품목으로 재고 입고 이력을 생성했는지 여부']
  remarks text

  created_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  created_by_user_id bigint
  updated_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  updated_by_user_id bigint

  indexes {
    transaction_header_id
    product_id
    item_name
    unit_code_id
    item_date
    inventory_reflected_yn
    (transaction_header_id, item_date)
    (product_id, item_date)
    (item_name, specification)
  }
}


// =====================================================
// 13. 거래 증빙
// =====================================================
Table transaction_evidence {
  transaction_evidence_id bigint [pk, increment]
  transaction_header_id bigint [not null]
  evidence_type_code_id bigint [not null]
  original_file_name varchar(255)
  stored_file_name varchar(255)
  file_path varchar(500) [not null]
  mime_type varchar(100)
  file_size bigint
  issued_date date
  remarks varchar(500)

  created_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  created_by_user_id bigint
  updated_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  updated_by_user_id bigint

  indexes {
    transaction_header_id
    evidence_type_code_id
    issued_date
    (transaction_header_id, evidence_type_code_id)
  }
}


// =====================================================
// 14. 재고 입출고 이력
// =====================================================
Table inventory_transaction {
  inventory_transaction_id bigint [pk, increment]
  product_id bigint [not null]
  transaction_item_id bigint [note: '매입 거래에서 생성된 재고 입고인 경우 원본 거래 품목 ID']
  inventory_type_code_id bigint [not null]
  quantity decimal(13,3) [not null, note: '입고는 양수, 출고는 음수로 저장하며 product.inventory_unit_code_id 기준']
  unit_code_id bigint [not null, note: '원칙적으로 product.inventory_unit_code_id와 동일']
  unit_cost decimal(13,2)

  reference_type varchar(50)
  reference_id bigint
  occurred_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  balance_after decimal(13,3)
  remarks varchar(500)

  created_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  created_by_user_id bigint
  updated_at datetime [not null, default: `CURRENT_TIMESTAMP`]
  updated_by_user_id bigint

  indexes {
    product_id
    transaction_item_id
    inventory_type_code_id
    unit_code_id
    occurred_at
    (product_id, occurred_at)
    (reference_type, reference_id)
  }
}


// =====================================================
// Foreign Keys
// =====================================================

// 공통 코드 및 사용자
Ref: system_user.role_code_id > common_code.common_code_id [delete: restrict, update: cascade]
Ref: system_user.created_by_user_id > system_user.system_user_id [delete: set null, update: cascade]
Ref: system_user.updated_by_user_id > system_user.system_user_id [delete: set null, update: cascade]

Ref: common_code.created_by_user_id > system_user.system_user_id [delete: set null, update: cascade]
Ref: common_code.updated_by_user_id > system_user.system_user_id [delete: set null, update: cascade]

// 진행 단계
Ref: step_code.parent_step_code_id > step_code.step_code_id [delete: restrict, update: cascade]
Ref: step_code.created_by_user_id > system_user.system_user_id [delete: set null, update: cascade]
Ref: step_code.updated_by_user_id > system_user.system_user_id [delete: set null, update: cascade]

// 회계 코드
Ref: account_code.parent_account_code_id > account_code.account_code_id [delete: restrict, update: cascade]
Ref: account_code.created_by_user_id > system_user.system_user_id [delete: set null, update: cascade]
Ref: account_code.updated_by_user_id > system_user.system_user_id [delete: set null, update: cascade]

// 회원
Ref: member.member_category_code_id > common_code.common_code_id [delete: restrict, update: cascade]
Ref: member.created_by_user_id > system_user.system_user_id [delete: set null, update: cascade]
Ref: member.updated_by_user_id > system_user.system_user_id [delete: set null, update: cascade]

// 상품
Ref: product.category_code_id > common_code.common_code_id [delete: restrict, update: cascade]
Ref: product.inventory_management_type_code_id > common_code.common_code_id [delete: restrict, update: cascade]
Ref: product.inventory_unit_code_id > common_code.common_code_id [delete: restrict, update: cascade]
Ref: product.stock_count_cycle_code_id > common_code.common_code_id [delete: restrict, update: cascade]
Ref: product.created_by_user_id > system_user.system_user_id [delete: set null, update: cascade]
Ref: product.updated_by_user_id > system_user.system_user_id [delete: set null, update: cascade]

Ref: product_composition.parent_product_id > product.product_id [delete: cascade, update: cascade]
Ref: product_composition.child_product_id > product.product_id [delete: restrict, update: cascade]
Ref: product_composition.created_by_user_id > system_user.system_user_id [delete: set null, update: cascade]
Ref: product_composition.updated_by_user_id > system_user.system_user_id [delete: set null, update: cascade]

// 주문
Ref: order_header.order_step_code_id > step_code.step_code_id [delete: restrict, update: cascade]
Ref: order_header.orderer_member_id > member.member_id [delete: set null, update: cascade]
Ref: order_header.account_status_code_id > account_code.account_code_id [delete: restrict, update: cascade]
Ref: order_header.account_method_code_id > account_code.account_code_id [delete: restrict, update: cascade]
Ref: order_header.created_by_user_id > system_user.system_user_id [delete: set null, update: cascade]
Ref: order_header.updated_by_user_id > system_user.system_user_id [delete: set null, update: cascade]

Ref: order_detail.order_header_id > order_header.order_header_id [delete: cascade, update: cascade]
Ref: order_detail.current_step_code_id > step_code.step_code_id [delete: restrict, update: cascade]
Ref: order_detail.product_id > product.product_id [delete: set null, update: cascade]
Ref: order_detail.recipient_member_id > member.member_id [delete: set null, update: cascade]
Ref: order_detail.created_by_user_id > system_user.system_user_id [delete: set null, update: cascade]
Ref: order_detail.updated_by_user_id > system_user.system_user_id [delete: set null, update: cascade]

Ref: order_detail_step_history.order_detail_id > order_detail.order_detail_id [delete: cascade, update: cascade]
Ref: order_detail_step_history.previous_step_code_id > step_code.step_code_id [delete: restrict, update: cascade]
Ref: order_detail_step_history.current_step_code_id > step_code.step_code_id [delete: restrict, update: cascade]
Ref: order_detail_step_history.changed_by_user_id > system_user.system_user_id [delete: set null, update: cascade]
Ref: order_detail_step_history.created_by_user_id > system_user.system_user_id [delete: set null, update: cascade]
Ref: order_detail_step_history.updated_by_user_id > system_user.system_user_id [delete: set null, update: cascade]

// 거래
Ref: transaction_header.order_header_id > order_header.order_header_id [delete: set null, update: cascade]
Ref: transaction_header.transaction_type_code_id > common_code.common_code_id [delete: restrict, update: cascade]
Ref: transaction_header.account_detail_code_id > account_code.account_code_id [delete: restrict, update: cascade]
Ref: transaction_header.account_method_code_id > account_code.account_code_id [delete: restrict, update: cascade]
Ref: transaction_header.account_status_code_id > account_code.account_code_id [delete: restrict, update: cascade]
Ref: transaction_header.created_by_user_id > system_user.system_user_id [delete: set null, update: cascade]
Ref: transaction_header.updated_by_user_id > system_user.system_user_id [delete: set null, update: cascade]

Ref: transaction_item.transaction_header_id > transaction_header.transaction_header_id [delete: cascade, update: cascade]
Ref: transaction_item.product_id > product.product_id [delete: set null, update: cascade]
Ref: transaction_item.unit_code_id > common_code.common_code_id [delete: restrict, update: cascade]
Ref: transaction_item.created_by_user_id > system_user.system_user_id [delete: set null, update: cascade]
Ref: transaction_item.updated_by_user_id > system_user.system_user_id [delete: set null, update: cascade]

Ref: transaction_evidence.transaction_header_id > transaction_header.transaction_header_id [delete: cascade, update: cascade]
Ref: transaction_evidence.evidence_type_code_id > account_code.account_code_id [delete: restrict, update: cascade]
Ref: transaction_evidence.created_by_user_id > system_user.system_user_id [delete: set null, update: cascade]
Ref: transaction_evidence.updated_by_user_id > system_user.system_user_id [delete: set null, update: cascade]

// 재고
Ref: inventory_transaction.product_id > product.product_id [delete: restrict, update: cascade]
Ref: inventory_transaction.transaction_item_id > transaction_item.transaction_item_id [delete: set null, update: cascade]
Ref: inventory_transaction.inventory_type_code_id > common_code.common_code_id [delete: restrict, update: cascade]
Ref: inventory_transaction.unit_code_id > common_code.common_code_id [delete: restrict, update: cascade]
Ref: inventory_transaction.created_by_user_id > system_user.system_user_id [delete: set null, update: cascade]
Ref: inventory_transaction.updated_by_user_id > system_user.system_user_id [delete: set null, update: cascade]
