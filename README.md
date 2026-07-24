# Project Bloom

꽃집 주문, 제작, 배송 흐름을 관리하기 위한 로컬 웹앱입니다.

현재 버전은 `HTML + CSS + JavaScript + Python 표준 라이브러리 + SQLite`로 구성되어 있습니다. 별도 웹 프레임워크 없이 `app.py`를 실행하면 로컬 서버가 열리고, 데이터는 `flower.db`에 저장됩니다.

## 실행

```powershell
python app.py
```

브라우저에서 아래 주소를 엽니다.

```text
http://127.0.0.1:5000
```

## 현재 구현된 화면

- 대시보드
  - 좌측 메뉴 바
  - 상단 현재시간, 알림, 계정 영역
  - 주문/제작 칸반 보드
  - 오늘 주문, 최근 3일 주문, 구매 필요 건수 표시
  - 빠른 주문 등록
  - 주문 상세 및 상태 변경

- 주문제작
  - 엑셀형 주문 테이블
  - 배송희망일시 기준 시간순 정렬
  - 주문 단위 상위 행 표시
  - 주문 행을 펼치면 주문상품정보 여러 건 표시
  - 한 주문에 여러 상품이 붙는 1:N 구조 표현

## 현재 DB 구조

관계는 다음과 같습니다.

```text
orders.order_code 1 ─── N order_lines.order_code
```

`orders`는 주문 묶음 정보입니다.

```text
order_id
order_code
ordered_at
requested_delivery_at
completed_delivery_at
organization_name
buyer_code
buyer_name
buyer_mobile
buyer_phone
buyer_email
order_request
payment_status
payment_method
paid_at
total_paid_amount
payer_name
payment_memo
order_status
created_at
updated_at
```

`order_lines`는 주문에 딸린 개별 상품/제작/배송 단위입니다.

```text
order_line_id
order_code
order_line_code
product_code
product_name
unit_price
quantity
option_code
list_amount
sale_amount
image_path
delivery_place_code
delivery_postal_code
delivery_address
delivery_address_detail
recipient_code
recipient_name
recipient_mobile
ribbon_phrase
ribbon_sender
card_message
line_request
line_status
created_at
updated_at
```

보조 테이블:

```text
order_status_history
order_files
inventory
```

## 예시 데이터

현재 `flower.db`에는 예시 주문 20건과 주문상품정보 24건이 들어 있습니다.

예:

```text
주문정보: 260801-001
주문상품정보:
- 260801-001-01 근조화환 3단
- 260801-001-02 리본 문구
```

## 상태값

현재 사용하는 주문 상태:

```text
주문접수
재고확인
구매필요
제작중
제작완료
배송준비
배송중
배송완료
```

대시보드 칸반에서는 `재고확인`, `구매필요`를 `주문접수` 칸에 함께 표시하고, 구매 필요 건수는 별도 요약으로 표시합니다.

## 참고한 엑셀 입력폼

아래 엑셀 파일의 필드 구성을 참고했습니다.

```text
M:\Downloads\거래처별거래내역(간편)\로즈웹주문입력폼.xls
M:\Downloads\거래처별거래내역(간편)\로즈웹고객입력폼.xls
```

엑셀 구조를 그대로 복사하지 않고, 꽃집 운영 흐름에 맞춰 `주문정보`와 `주문상품정보`를 분리했습니다.

## 다음 단계 후보

- 주문 등록 화면을 새 DB 구조 전체 필드에 맞게 확장
- 주문상품 여러 개 추가/수정/삭제 기능
- 상품관리 `products` 테이블 추가
- 고객관리 `customers` 테이블 추가
- 배송관리 화면 추가
- 인수증 서명/사진 첨부를 `order_lines` 기준으로 연결
- 엑셀 가져오기/내보내기
- 주문카드 QR 코드 출력
- 실행파일 패키징
