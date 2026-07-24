from __future__ import annotations

import json
import mimetypes
import os
import sqlite3
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "flower.db"
DATA_DIR = BASE_DIR / "data"
STATIC_DIR = BASE_DIR / "static"
HOST = "127.0.0.1"
PORT = int(os.environ.get("FLOWER_MANAGER_PORT", "5000"))

STATUSES = ["주문접수", "재고확인", "구매필요", "제작중", "제작완료", "배송준비", "배송중", "배송완료"]


def now_text() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def table_columns(conn: sqlite3.Connection, table: str) -> set[str]:
    return {row["name"] for row in conn.execute(f"pragma table_info({table})").fetchall()}


def table_exists(conn: sqlite3.Connection, table: str) -> bool:
    row = conn.execute("select 1 from sqlite_master where type = 'table' and name = ?", (table,)).fetchone()
    return row is not None


def row_to_dict(row: sqlite3.Row) -> dict:
    return {key: row[key] for key in row.keys()}


def create_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        create table if not exists orders (
            order_id integer primary key autoincrement,
            order_code text not null unique,
            ordered_at text not null,
            requested_delivery_at text,
            completed_delivery_at text,
            organization_name text,
            buyer_code text,
            buyer_name text not null,
            buyer_mobile text not null,
            buyer_phone text,
            buyer_email text,
            order_request text,
            payment_status text default 'N',
            payment_method text,
            paid_at text,
            total_paid_amount integer default 0,
            payer_name text,
            payment_memo text,
            order_status text default '주문접수',
            created_at text not null,
            updated_at text not null
        );

        create table if not exists order_lines (
            order_line_id integer primary key autoincrement,
            order_code text not null references orders(order_code),
            order_line_code text not null unique,
            product_code text,
            product_name text not null,
            unit_price integer not null default 0,
            quantity integer not null default 1,
            option_code text,
            list_amount integer not null default 0,
            sale_amount integer not null default 0,
            image_path text,
            delivery_place_code text,
            delivery_postal_code text,
            delivery_address text not null,
            delivery_address_detail text not null,
            recipient_code text,
            recipient_name text not null,
            recipient_mobile text not null,
            ribbon_phrase text,
            ribbon_sender text,
            card_message text,
            line_request text,
            line_status text default '주문접수',
            created_at text not null,
            updated_at text not null
        );

        create table if not exists order_files (
            file_id integer primary key autoincrement,
            order_code text,
            order_line_code text,
            file_type text not null,
            original_name text not null,
            saved_name text not null,
            file_path text not null,
            created_at text not null,
            deleted_at text
        );

        create table if not exists order_status_history (
            history_id integer primary key autoincrement,
            order_code text not null references orders(order_code),
            previous_status text,
            new_status text not null,
            changed_by text,
            changed_at text not null
        );

        create table if not exists inventory (
            inventory_id integer primary key autoincrement,
            item_name text not null,
            category text,
            quantity real default 0,
            unit text,
            minimum_quantity real default 0,
            updated_at text not null
        );
        """
    )


def migrate_legacy_schema(conn: sqlite3.Connection) -> None:
    if not table_exists(conn, "orders"):
        create_schema(conn)
        return

    if "order_code" in table_columns(conn, "orders"):
        create_schema(conn)
        return

    legacy_orders = conn.execute("select * from orders order by delivery_date, delivery_time, order_id").fetchall()
    legacy_items = conn.execute("select * from order_items order by item_id").fetchall() if table_exists(conn, "order_items") else []
    legacy_history = conn.execute("select * from order_status_history order by history_id").fetchall() if table_exists(conn, "order_status_history") else []

    stamp = datetime.now().strftime("%Y%m%d%H%M%S")
    conn.execute(f"alter table orders rename to orders_legacy_{stamp}")
    if table_exists(conn, "order_items"):
        conn.execute(f"alter table order_items rename to order_items_legacy_{stamp}")
    if table_exists(conn, "order_status_history"):
        conn.execute(f"alter table order_status_history rename to order_status_history_legacy_{stamp}")
    if table_exists(conn, "order_files"):
        conn.execute(f"alter table order_files rename to order_files_legacy_{stamp}")

    create_schema(conn)

    now = now_text()
    order_lookup = {row["order_id"]: row for row in legacy_orders}
    for row in legacy_orders:
        order_code = row["order_id"]
        ordered_at = row["created_at"] or now
        requested_delivery_at = combine_datetime(row["delivery_date"], row["delivery_time"])
        conn.execute(
            """
            insert into orders (
                order_code, ordered_at, requested_delivery_at, completed_delivery_at,
                organization_name, buyer_code, buyer_name, buyer_mobile, buyer_phone, buyer_email,
                order_request, payment_status, payment_method, paid_at, total_paid_amount,
                payer_name, payment_memo, order_status, created_at, updated_at
            ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                order_code,
                ordered_at,
                requested_delivery_at,
                requested_delivery_at if row["status"] == "배송완료" else None,
                "",
                "",
                row["customer_name"],
                row["customer_phone"] or "",
                "",
                "",
                row["memo"] or "",
                "N",
                None,
                None,
                row["price"] or 0,
                row["customer_name"],
                "",
                row["status"],
                row["created_at"] or now,
                row["updated_at"] or now,
            ),
        )

    line_counts: dict[str, int] = {}
    for item in legacy_items:
        source_order_id = item["order_id"]
        order = order_lookup.get(source_order_id)
        if not order:
            continue
        line_counts[source_order_id] = line_counts.get(source_order_id, 0) + 1
        order_line_code = f"{source_order_id}-{line_counts[source_order_id]:02d}"
        unit_price = item["unit_price"] or item["amount"] or order["price"] or 0
        quantity = item["quantity"] or 1
        list_amount = unit_price * quantity
        sale_amount = item["amount"] or list_amount
        conn.execute(
            """
            insert into order_lines (
                order_code, order_line_code, product_code, product_name, unit_price, quantity,
                option_code, list_amount, sale_amount, image_path, delivery_place_code,
                delivery_postal_code, delivery_address, delivery_address_detail, recipient_code,
                recipient_name, recipient_mobile, ribbon_phrase, ribbon_sender, card_message,
                line_request, line_status, created_at, updated_at
            ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                source_order_id,
                order_line_code,
                item["product_code"] or "",
                item["product_name"],
                unit_price,
                quantity,
                "",
                list_amount,
                sale_amount,
                "",
                "",
                "",
                order["delivery_address"],
                "",
                "",
                order["recipient_name"],
                order["recipient_phone"] or "",
                "",
                "",
                order["message"] or "",
                item["memo"] or "",
                order["status"],
                order["created_at"] or now,
                order["updated_at"] or now,
            ),
        )

    for hist in legacy_history:
        if hist["order_id"] in order_lookup:
            conn.execute(
                "insert into order_status_history (order_code, previous_status, new_status, changed_by, changed_at) values (?, ?, ?, ?, ?)",
                (hist["order_id"], hist["previous_status"], hist["new_status"], hist["changed_by"], hist["changed_at"]),
            )


def combine_datetime(date_text: str | None, time_text: str | None) -> str | None:
    if not date_text:
        return None
    return f"{date_text} {time_text or '00:00'}"


def split_datetime(value: str | None) -> tuple[str, str]:
    if not value:
        return "", ""
    parts = value.replace("/", " ").split()
    return parts[0], parts[1] if len(parts) > 1 else ""


def init_db() -> None:
    DATA_DIR.mkdir(exist_ok=True)
    with db() as conn:
        migrate_legacy_schema(conn)
        seed_sample_orders(conn)
        seed_order_lines(conn)


def seed_sample_orders(conn: sqlite3.Connection) -> None:
    rows = [
        ("260801-001", "2026-07-23 09:00", "2026-08-01 09:15", None, "", "C000001", "홍길동", "010-1234-5678", "02-111-2222", "hong@example.com", "리본 문구 확인", "N", "입금", None, 140000, "홍길동", "", "주문접수"),
        ("260801-002", "2026-07-23 09:10", "2026-08-01 10:00", None, "", "C000002", "김영희", "010-2222-3333", "", "", "장미 추가 구매", "P", "카드", "2026-07-23 09:25", 30000, "김영희", "부분 결제", "구매필요"),
        ("260801-003", "2026-07-23 09:20", "2026-08-01 11:00", None, "", "C000003", "박지훈", "010-3333-4444", "", "", "카드 동봉", "Y", "현금", "2026-07-23 09:20", 90000, "박지훈", "", "제작중"),
        ("260801-004", "2026-07-23 09:35", "2026-08-01 13:00", None, "", "C000004", "오세라", "010-4444-5555", "", "", "완성 사진 필요", "N", "입금", None, 88000, "오세라", "", "제작완료"),
        ("260801-005", "2026-07-23 09:50", "2026-08-01 14:00", None, "블룸상사", "C000005", "정유진", "010-5555-6666", "", "", "김기사 배정", "Y", "카드", "2026-07-23 10:00", 120000, "정유진", "", "배송중"),
        ("260801-006", "2026-07-23 10:05", "2026-08-01 15:00", "2026-08-01 15:20", "", "C000006", "한소희", "010-6666-7777", "", "", "문자 발송 완료", "Y", "입금", "2026-07-23 10:10", 65000, "한소희", "", "배송완료"),
    ]
    existing = {row["order_code"] for row in conn.execute("select order_code from orders").fetchall()}
    now = now_text()
    for row in rows:
        if row[0] in existing:
            continue
        conn.execute(
            """
            insert into orders (
                order_code, ordered_at, requested_delivery_at, completed_delivery_at,
                organization_name, buyer_code, buyer_name, buyer_mobile, buyer_phone, buyer_email,
                order_request, payment_status, payment_method, paid_at, total_paid_amount,
                payer_name, payment_memo, order_status, created_at, updated_at
            ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (*row, now, now),
        )
        conn.execute(
            "insert into order_status_history (order_code, previous_status, new_status, changed_by, changed_at) values (?, ?, ?, ?, ?)",
            (row[0], None, row[17], "sample", now),
        )


def seed_order_lines(conn: sqlite3.Connection) -> None:
    rows = [
        ("260801-001", "260801-001-01", "P1001", "근조화환 3단", 130000, 1, "", 130000, 130000, "", "", "", "서울 강남구 역삼동 123-45", "OO빌딩 1층 로비", "R000001", "김민희", "010-2345-1111", "謹弔", "홍길동 일동", "건물 1층 로비에 놓아주세요.", "리본 문구 확인", "주문접수"),
        ("260801-001", "260801-001-02", "P9001", "리본 문구", 10000, 1, "", 10000, 10000, "", "", "", "서울 강남구 역삼동 123-45", "OO빌딩 1층 로비", "R000001", "김민희", "010-2345-1111", "", "홍길동 일동", "", "축하 문구 리본", "주문접수"),
        ("260801-002", "260801-002-01", "P2001", "핑크 장미 꽃다발", 70000, 1, "WRAP-PINK", 70000, 70000, "", "", "", "서울 송파구 석촌동", "", "R000002", "이수연", "010-3456-2222", "", "김영희", "생일 축하해.", "장미 추가 구매", "구매필요"),
        ("260801-003", "260801-003-01", "P3001", "금전수 대형", 90000, 1, "", 90000, 90000, "", "", "", "서울 마포구 상암동", "", "R000003", "박민수", "010-4567-3333", "祝昇進", "박지훈", "", "카드 동봉", "제작중"),
        ("260801-004", "260801-004-01", "P4001", "혼합 꽃바구니", 85000, 1, "", 85000, 85000, "", "", "", "서울 강서구 마곡동", "", "R000004", "최지은", "010-5678-4444", "", "오세라", "빠른 회복을 바랍니다.", "완성 사진 필요", "제작완료"),
        ("260801-004", "260801-004-02", "P9002", "미니 카드", 3000, 1, "", 3000, 3000, "", "", "", "서울 강서구 마곡동", "", "R000004", "최지은", "010-5678-4444", "", "오세라", "빠른 회복을 바랍니다.", "쾌유 카드", "제작완료"),
    ]
    now = now_text()
    for row in rows:
        exists = conn.execute("select 1 from order_lines where order_line_code = ?", (row[1],)).fetchone()
        if exists:
            continue
        conn.execute(
            """
            insert into order_lines (
                order_code, order_line_code, product_code, product_name, unit_price, quantity,
                option_code, list_amount, sale_amount, image_path, delivery_place_code,
                delivery_postal_code, delivery_address, delivery_address_detail, recipient_code,
                recipient_name, recipient_mobile, ribbon_phrase, ribbon_sender, card_message,
                line_request, line_status, created_at, updated_at
            ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (*row, now, now),
        )


def next_order_code(conn: sqlite3.Connection) -> str:
    prefix = datetime.now().strftime("%y%m%d")
    row = conn.execute(
        "select order_code from orders where order_code like ? order by order_code desc limit 1",
        (f"{prefix}-%",),
    ).fetchone()
    number = int(row["order_code"].split("-")[-1]) + 1 if row else 1
    return f"{prefix}-{number:03d}"


def get_order(order_code: str) -> dict | None:
    with db() as conn:
        order = conn.execute("select * from orders where order_code = ?", (order_code,)).fetchone()
        if not order:
            return None
        lines = conn.execute("select * from order_lines where order_code = ? order by order_line_code", (order_code,)).fetchall()
        files = conn.execute(
            "select * from order_files where order_code = ? and deleted_at is null order by file_id",
            (order_code,),
        ).fetchall()
        history = conn.execute(
            "select * from order_status_history where order_code = ? order by history_id desc",
            (order_code,),
        ).fetchall()

    result = normalize_order(row_to_dict(order))
    result["items"] = [row_to_dict(line) for line in lines]
    result["lines"] = result["items"]
    result["files"] = [row_to_dict(file) for file in files]
    result["history"] = [row_to_dict(item) for item in history]
    return result


def normalize_order(order: dict) -> dict:
    delivery_date, delivery_time = split_datetime(order.get("requested_delivery_at"))
    order["order_id"] = order["order_code"]
    order["customer_name"] = order["buyer_name"]
    order["customer_phone"] = order["buyer_mobile"]
    order["status"] = order["order_status"]
    order["price"] = order["total_paid_amount"]
    order["memo"] = order["order_request"] or ""
    order["delivery_date"] = delivery_date
    order["delivery_time"] = delivery_time
    return order


def card_html(order: dict) -> str:
    first = order["items"][0] if order["items"] else {}
    return f"""<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <title>{order["order_code"]} 주문카드</title>
  <link rel="stylesheet" href="/static/styles.css">
</head>
<body class="print-page">
  <main class="order-card">
    <section class="card-head">
      <div><p class="eyebrow">FLOWER ORDER CARD</p><h1>{order["order_code"]}</h1></div>
      <div>{order["order_status"]}</div>
    </section>
    <section class="card-grid">
      <div><span>상품</span><strong>{first.get("product_name", "")}</strong></div>
      <div><span>배송</span><strong>{order["requested_delivery_at"] or ""}</strong></div>
      <div><span>주문자</span><strong>{order["buyer_name"]} {order["buyer_mobile"]}</strong></div>
      <div><span>받는 분</span><strong>{first.get("recipient_name", "")} {first.get("recipient_mobile", "")}</strong></div>
      <div class="wide"><span>주소</span><strong>{first.get("delivery_address", "")} {first.get("delivery_address_detail", "")}</strong></div>
      <div class="wide"><span>카드 메시지</span><strong>{first.get("card_message", "")}</strong></div>
    </section>
    <section class="checklist">
      {"".join(f"<label><input type='checkbox'> {status}</label>" for status in STATUSES)}
    </section>
    <footer><div class="qr-box">{order["order_code"]}</div><button onclick="window.print()">인쇄</button></footer>
  </main>
</body>
</html>"""


class App(BaseHTTPRequestHandler):
    def send_bytes(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, status: int, payload: dict | list) -> None:
        self.send_bytes(status, json.dumps(payload, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        return json.loads(self.rfile.read(length).decode("utf-8")) if length else {}

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = unquote(parsed.path)
        if path == "/":
            return self.serve_file(STATIC_DIR / "index.html")
        if path.startswith("/static/") or path.startswith("/data/"):
            return self.serve_file(BASE_DIR / path.lstrip("/"))
        if path == "/api/orders":
            return self.list_orders(parse_qs(parsed.query))
        if path.startswith("/api/orders/"):
            return self.get_order_api(path.split("/")[-1])
        if path.startswith("/card/"):
            order = get_order(path.split("/")[-1])
            if not order:
                return self.send_json(404, {"error": "주문을 찾을 수 없습니다."})
            return self.send_bytes(200, card_html(order).encode("utf-8"), "text/html; charset=utf-8")
        self.send_json(404, {"error": "not found"})

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        if path == "/api/orders":
            return self.create_order()
        if path.endswith("/status") and path.startswith("/api/orders/"):
            return self.update_status(path.split("/")[-2])
        self.send_json(404, {"error": "not found"})

    def serve_file(self, path: Path) -> None:
        if not path.exists() or not path.is_file():
            return self.send_json(404, {"error": "file not found"})
        self.send_bytes(200, path.read_bytes(), mimetypes.guess_type(str(path))[0] or "application/octet-stream")

    def list_orders(self, query: dict) -> None:
        keyword = query.get("q", [""])[0].strip()
        where = []
        params = []
        if keyword:
            like = f"%{keyword}%"
            where.append("(orders.order_code like ? or buyer_name like ? or order_lines.recipient_name like ? or order_lines.product_name like ? or order_lines.delivery_address like ?)")
            params.extend([like, like, like, like, like])
        sql = """
            select
                orders.*,
                min(order_lines.product_name) as product_name,
                min(order_lines.recipient_name) as recipient_name,
                min(order_lines.recipient_mobile) as recipient_phone,
                min(order_lines.delivery_address || ' ' || order_lines.delivery_address_detail) as delivery_address,
                count(order_lines.order_line_id) as item_count,
                coalesce(sum(order_lines.quantity), 0) as item_quantity,
                coalesce(sum(order_lines.sale_amount), orders.total_paid_amount) as items_amount
            from orders
            left join order_lines on order_lines.order_code = orders.order_code
        """
        if where:
            sql += " where " + " and ".join(where)
        sql += " group by orders.order_code order by requested_delivery_at, orders.order_code"
        with db() as conn:
            rows = conn.execute(sql, params).fetchall()
        self.send_json(200, [normalize_order(row_to_dict(row)) for row in rows])

    def get_order_api(self, order_code: str) -> None:
        order = get_order(order_code)
        self.send_json(200, order) if order else self.send_json(404, {"error": "주문을 찾을 수 없습니다."})

    def create_order(self) -> None:
        payload = self.read_json()
        required = ["customer_name", "recipient_name", "product_name", "delivery_address", "delivery_date"]
        missing = [key for key in required if not str(payload.get(key, "")).strip()]
        if missing:
            return self.send_json(400, {"error": f"필수값 누락: {', '.join(missing)}"})
        with db() as conn:
            order_code = next_order_code(conn)
            now = now_text()
            requested_delivery_at = combine_datetime(payload.get("delivery_date"), payload.get("delivery_time"))
            buyer_name = payload.get("customer_name", "").strip()
            buyer_mobile = payload.get("customer_phone", "").strip() or "미입력"
            product_name = payload.get("product_name", "").strip()
            sale_amount = int(payload.get("price") or 0)
            conn.execute(
                """
                insert into orders (
                    order_code, ordered_at, requested_delivery_at, buyer_name, buyer_mobile,
                    order_request, payment_status, total_paid_amount, payer_name, order_status,
                    created_at, updated_at
                ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (order_code, now, requested_delivery_at, buyer_name, buyer_mobile, "", "N", sale_amount, buyer_name, "주문접수", now, now),
            )
            conn.execute(
                """
                insert into order_lines (
                    order_code, order_line_code, product_name, unit_price, quantity, list_amount,
                    sale_amount, delivery_address, delivery_address_detail, recipient_name,
                    recipient_mobile, card_message, line_status, created_at, updated_at
                ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    order_code,
                    f"{order_code}-01",
                    product_name,
                    sale_amount,
                    1,
                    sale_amount,
                    sale_amount,
                    payload.get("delivery_address", "").strip(),
                    "",
                    payload.get("recipient_name", "").strip(),
                    payload.get("recipient_phone", "").strip() or "미입력",
                    payload.get("message", "").strip(),
                    "주문접수",
                    now,
                    now,
                ),
            )
            conn.execute(
                "insert into order_status_history (order_code, previous_status, new_status, changed_by, changed_at) values (?, ?, ?, ?, ?)",
                (order_code, None, "주문접수", "shop", now),
            )
        self.send_json(201, get_order(order_code))

    def update_status(self, order_code: str) -> None:
        payload = self.read_json()
        new_status = payload.get("status")
        if new_status not in STATUSES:
            return self.send_json(400, {"error": "허용되지 않은 상태입니다."})
        with db() as conn:
            row = conn.execute("select order_status from orders where order_code = ?", (order_code,)).fetchone()
            if not row:
                return self.send_json(404, {"error": "주문을 찾을 수 없습니다."})
            now = now_text()
            completed_delivery_at = now if new_status == "배송완료" else None
            conn.execute(
                "update orders set order_status = ?, completed_delivery_at = coalesce(?, completed_delivery_at), updated_at = ? where order_code = ?",
                (new_status, completed_delivery_at, now, order_code),
            )
            conn.execute("update order_lines set line_status = ?, updated_at = ? where order_code = ?", (new_status, now, order_code))
            conn.execute(
                "insert into order_status_history (order_code, previous_status, new_status, changed_by, changed_at) values (?, ?, ?, ?, ?)",
                (order_code, row["order_status"], new_status, payload.get("changed_by", "shop"), now),
            )
        self.send_json(200, get_order(order_code))


def main() -> None:
    init_db()
    print(f"Project Bloom running at http://{HOST}:{PORT}")
    ThreadingHTTPServer((HOST, PORT), App).serve_forever()


if __name__ == "__main__":
    main()
