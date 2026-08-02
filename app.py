from __future__ import annotations

import json
import hashlib
import csv
import io
import mimetypes
import os
import secrets
import sqlite3
from datetime import datetime
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "flower.db"
STATIC_DIR = BASE_DIR / "static"
HOST = "127.0.0.1"
PORT = int(os.environ.get("FLOWER_MANAGER_PORT", "5000"))
SESSIONS: dict[str, dict] = {}

STATUS_CODES = {
    "주문접수": "ORDER_RECEIVED",
    "재고확인": "ORDER_CONFIRMED",
    "구매필요": "ORDER_CONFIRMED",
    "제작중": "ORDER_PRODUCING",
    "제작완료": "ORDER_PRODUCING",
    "배송준비": "ORDER_DELIVERING",
    "배송중": "ORDER_DELIVERING",
    "배송완료": "ORDER_COMPLETED",
}
STATUSES = list(STATUS_CODES)


def now_text() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def hash_password(password: str, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 180_000)
    return f"PBKDF2$180000${salt.hex()}${digest.hex()}"


def verify_password(password: str, encoded: str) -> bool:
    try:
        algorithm, rounds, salt_hex, digest_hex = encoded.split('$')
        if algorithm != 'PBKDF2': return False
        digest = hashlib.pbkdf2_hmac('sha256', password.encode(), bytes.fromhex(salt_hex), int(rounds))
        return secrets.compare_digest(digest.hex(), digest_hex)
    except (ValueError, TypeError):
        return False


def db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("pragma foreign_keys = on")
    return conn


def row_to_dict(row: sqlite3.Row | None) -> dict:
    return {key: row[key] for key in row.keys()} if row else {}


def create_schema(conn: sqlite3.Connection) -> None:
    """SQLite implementation of docs/db3(DDL).md.

    The table names and foreign-key direction intentionally match the DBML so
    the UI is backed by the same model used for the MySQL deployment.
    """
    conn.executescript(
        """
        create table if not exists common_code (
            common_code_id integer primary key, code_group text not null,
            code text not null, code_name text not null, sort_order integer not null default 1,
            is_active text not null default 'Y', description text,
            created_at text not null default current_timestamp, created_by_user_id integer,
            updated_at text not null default current_timestamp, updated_by_user_id integer,
            foreign key(created_by_user_id) references system_user(system_user_id) on delete set null,
            foreign key(updated_by_user_id) references system_user(system_user_id) on delete set null,
            unique(code_group, code)
        );
        create table if not exists system_user (
            system_user_id integer primary key, login_id text not null unique,
            user_name text not null, email text unique, mobile_phone text,
            role_code_id integer not null references common_code(common_code_id),
            password_hash text not null, password_algorithm text not null default 'BCRYPT',
            password_error_count integer not null default 0, password_changed_at text not null default current_timestamp,
            must_change_password text not null default 'N', locked_until text, last_login_at text,
            is_active text not null default 'Y', created_at text not null default current_timestamp,
            created_by_user_id integer, updated_at text not null default current_timestamp, updated_by_user_id integer,
            foreign key(created_by_user_id) references system_user(system_user_id) on delete set null,
            foreign key(updated_by_user_id) references system_user(system_user_id) on delete set null
        );
        create table if not exists step_code (
            step_code_id integer primary key, code text not null unique, step_type text not null,
            parent_step_code_id integer references step_code(step_code_id), code_name text not null,
            sort_order integer not null default 1, is_active text not null default 'Y', description text,
            created_at text not null default current_timestamp, created_by_user_id integer,
            updated_at text not null default current_timestamp, updated_by_user_id integer,
            foreign key(created_by_user_id) references system_user(system_user_id) on delete set null,
            foreign key(updated_by_user_id) references system_user(system_user_id) on delete set null
        );
        create table if not exists account_code (
            account_code_id integer primary key, code text not null unique, code_type text not null,
            parent_account_code_id integer references account_code(account_code_id), code_name text not null,
            sort_order integer not null default 1, is_active text not null default 'Y', description text,
            created_at text not null default current_timestamp, created_by_user_id integer,
            updated_at text not null default current_timestamp, updated_by_user_id integer,
            foreign key(created_by_user_id) references system_user(system_user_id) on delete set null,
            foreign key(updated_by_user_id) references system_user(system_user_id) on delete set null
        );
        create table if not exists member (
            member_id integer primary key, member_no text not null unique, member_category_code_id integer,
            member_group text not null, member_name text not null, mobile_phone text, telephone text,
            email text, is_active text not null default 'Y', created_at text not null default current_timestamp,
            created_by_user_id integer, updated_at text not null default current_timestamp, updated_by_user_id integer,
            foreign key(member_category_code_id) references common_code(common_code_id),
            foreign key(created_by_user_id) references system_user(system_user_id) on delete set null,
            foreign key(updated_by_user_id) references system_user(system_user_id) on delete set null
        );
        create table if not exists product (
            product_id integer primary key, product_code text not null unique, category_code_id integer not null,
            product_name text not null, cost_price numeric not null default 0, fixed_price numeric not null default 0,
            inventory_management_type_code_id integer not null, inventory_unit_code_id integer,
            stock_quantity numeric not null default 0, safety_stock_quantity numeric not null default 0,
            stock_count_cycle_code_id integer, is_set text not null default 'N', image_path text,
            remarks text, is_active text not null default 'Y', created_at text not null default current_timestamp,
            created_by_user_id integer, updated_at text not null default current_timestamp, updated_by_user_id integer,
            foreign key(category_code_id) references common_code(common_code_id),
            foreign key(inventory_management_type_code_id) references common_code(common_code_id),
            foreign key(inventory_unit_code_id) references common_code(common_code_id),
            foreign key(stock_count_cycle_code_id) references common_code(common_code_id),
            foreign key(created_by_user_id) references system_user(system_user_id) on delete set null,
            foreign key(updated_by_user_id) references system_user(system_user_id) on delete set null
        );
        create table if not exists product_composition (
            product_composition_id integer primary key, parent_product_id integer not null references product(product_id) on delete cascade,
            child_product_id integer not null references product(product_id), standard_quantity numeric not null default 1,
            loss_rate numeric not null default 0, auto_deduct_yn text not null default 'Y', is_optional text not null default 'N',
            remarks text, created_at text not null default current_timestamp, created_by_user_id integer,
            updated_at text not null default current_timestamp, updated_by_user_id integer,
            foreign key(created_by_user_id) references system_user(system_user_id) on delete set null,
            foreign key(updated_by_user_id) references system_user(system_user_id) on delete set null,
            unique(parent_product_id, child_product_id)
        );
        create table if not exists order_header (
            order_header_id integer primary key, order_no text not null unique, ordered_at text not null default current_timestamp,
            requested_delivery_at text, completed_at text, order_step_code_id integer not null references step_code(step_code_id),
            orderer_member_id integer references member(member_id), orderer_group text, orderer_name text not null,
            orderer_mobile_phone text, orderer_telephone text, orderer_email text, account_status_code_id integer not null references account_code(account_code_id),
            account_method_code_id integer references account_code(account_code_id), trade_amount numeric not null default 0,
            settled_amount numeric not null default 0, settlement_due_date text, settled_at text, trader_name text,
            created_at text not null default current_timestamp, created_by_user_id integer, updated_at text not null default current_timestamp, updated_by_user_id integer,
            foreign key(created_by_user_id) references system_user(system_user_id) on delete set null,
            foreign key(updated_by_user_id) references system_user(system_user_id) on delete set null
        );
        create table if not exists order_detail (
            order_detail_id integer primary key, order_header_id integer not null references order_header(order_header_id) on delete cascade,
            requested_delivery_at text not null, completed_at text, current_step_code_id integer not null references step_code(step_code_id),
            product_id integer references product(product_id) on delete set null, product_name text not null, unit_price numeric not null default 0,
            unit_discount numeric not null default 0, quantity numeric not null default 1, total_discount numeric not null default 0,
            total_amount numeric not null default 0, zipcode text, delivery_address text not null, delivery_detail_address text not null default '',
            recipient_member_id integer references member(member_id) on delete set null, recipient_group text, recipient_name text not null,
            recipient_mobile_phone text, recipient_telephone text, recipient_email text, ribbon_congratulation text, ribbon_sender text,
            card_message text, special_requests text, created_at text not null default current_timestamp, created_by_user_id integer,
            updated_at text not null default current_timestamp, updated_by_user_id integer,
            foreign key(created_by_user_id) references system_user(system_user_id) on delete set null,
            foreign key(updated_by_user_id) references system_user(system_user_id) on delete set null
        );
        create table if not exists order_detail_step_history (
            order_detail_step_history_id integer primary key, order_detail_id integer not null references order_detail(order_detail_id) on delete cascade,
            previous_step_code_id integer, current_step_code_id integer not null references step_code(step_code_id), changed_at text not null default current_timestamp,
            changed_by_user_id integer, change_reason text, remarks text, created_at text not null default current_timestamp,
            created_by_user_id integer, updated_at text not null default current_timestamp, updated_by_user_id integer,
            foreign key(changed_by_user_id) references system_user(system_user_id) on delete set null,
            foreign key(created_by_user_id) references system_user(system_user_id) on delete set null,
            foreign key(updated_by_user_id) references system_user(system_user_id) on delete set null
        );
        create table if not exists transaction_header (
            transaction_header_id integer primary key, transaction_no text not null unique, transaction_date text not null,
            order_header_id integer references order_header(order_header_id) on delete set null, transaction_type_code_id integer not null,
            transaction_detail text not null, vendor_name text not null, account_detail_code_id integer not null,
            account_method_code_id integer not null, account_status_code_id integer not null, total_amount numeric not null default 0,
            settled_amount numeric not null default 0, settlement_due_date text, settled_at text, remarks text,
            created_at text not null default current_timestamp, created_by_user_id integer,
            updated_at text not null default current_timestamp, updated_by_user_id integer,
            foreign key(transaction_type_code_id) references common_code(common_code_id),
            foreign key(account_detail_code_id) references account_code(account_code_id),
            foreign key(account_method_code_id) references account_code(account_code_id),
            foreign key(account_status_code_id) references account_code(account_code_id),
            foreign key(created_by_user_id) references system_user(system_user_id) on delete set null,
            foreign key(updated_by_user_id) references system_user(system_user_id) on delete set null
        );
        create table if not exists transaction_item (
            transaction_item_id integer primary key, transaction_header_id integer not null references transaction_header(transaction_header_id) on delete cascade,
            item_date text not null, product_id integer references product(product_id) on delete set null, item_name text not null,
            specification text, unit_quantity numeric not null default 1, unit_code_id integer not null, quantity numeric not null default 1,
            unit_price numeric not null default 0, unit_discount numeric not null default 0, supply_amount numeric not null default 0,
            tax_amount numeric not null default 0, total_discount numeric not null default 0, total_amount numeric not null default 0,
            inventory_reflected_yn text not null default 'N', remarks text, created_at text not null default current_timestamp,
            created_by_user_id integer, updated_at text not null default current_timestamp, updated_by_user_id integer,
            foreign key(unit_code_id) references common_code(common_code_id),
            foreign key(created_by_user_id) references system_user(system_user_id) on delete set null,
            foreign key(updated_by_user_id) references system_user(system_user_id) on delete set null
        );
        create table if not exists transaction_evidence (
            transaction_evidence_id integer primary key, transaction_header_id integer not null references transaction_header(transaction_header_id) on delete cascade,
            evidence_type_code_id integer not null, original_file_name text, stored_file_name text, file_path text not null,
            mime_type text, file_size integer, issued_date text, remarks text, created_at text not null default current_timestamp,
            created_by_user_id integer, updated_at text not null default current_timestamp, updated_by_user_id integer,
            foreign key(evidence_type_code_id) references account_code(account_code_id),
            foreign key(created_by_user_id) references system_user(system_user_id) on delete set null,
            foreign key(updated_by_user_id) references system_user(system_user_id) on delete set null
        );
        create table if not exists inventory_transaction (
            inventory_transaction_id integer primary key, product_id integer not null references product(product_id),
            transaction_item_id integer references transaction_item(transaction_item_id) on delete set null, inventory_type_code_id integer not null,
            quantity numeric not null, unit_code_id integer not null, unit_cost numeric, reference_type text, reference_id integer,
            occurred_at text not null default current_timestamp, balance_after numeric, remarks text,
            created_at text not null default current_timestamp, created_by_user_id integer,
            updated_at text not null default current_timestamp, updated_by_user_id integer,
            foreign key(inventory_type_code_id) references common_code(common_code_id),
            foreign key(unit_code_id) references common_code(common_code_id),
            foreign key(created_by_user_id) references system_user(system_user_id) on delete set null,
            foreign key(updated_by_user_id) references system_user(system_user_id) on delete set null
        );
        create index if not exists idx_order_header_delivery on order_header(requested_delivery_at);
        create index if not exists idx_order_detail_header on order_detail(order_header_id);
        create index if not exists idx_order_detail_step on order_detail(current_step_code_id, requested_delivery_at);
        create index if not exists idx_inventory_product_date on inventory_transaction(product_id, occurred_at);
        create index if not exists idx_product_active_category on product(is_active, category_code_id);
        create index if not exists idx_product_active_name on product(is_active, product_name);
        create index if not exists idx_order_header_status_date on order_header(order_step_code_id, ordered_at);
        create index if not exists idx_order_detail_order_step on order_detail(order_header_id, current_step_code_id);
        create index if not exists idx_transaction_header_date on transaction_header(transaction_date);
        create index if not exists idx_transaction_item_header_date on transaction_item(transaction_header_id, item_date);
        create index if not exists idx_inventory_reference on inventory_transaction(reference_type, reference_id);
        create index if not exists idx_common_code_group_sort on common_code(code_group, sort_order);
        create index if not exists idx_common_code_group_active on common_code(code_group, is_active);
        create index if not exists idx_system_user_role on system_user(role_code_id);
        create index if not exists idx_system_user_locked on system_user(locked_until);
        create index if not exists idx_system_user_active_name on system_user(is_active, user_name);
        create index if not exists idx_step_type on step_code(step_type);
        create index if not exists idx_step_parent on step_code(parent_step_code_id);
        create index if not exists idx_step_type_active_sort on step_code(step_type, is_active, sort_order);
        create index if not exists idx_step_parent_active_sort on step_code(parent_step_code_id, is_active, sort_order);
        create index if not exists idx_account_type on account_code(code_type);
        create index if not exists idx_account_parent on account_code(parent_account_code_id);
        create index if not exists idx_account_type_active_sort on account_code(code_type, is_active, sort_order);
        create index if not exists idx_account_parent_active_sort on account_code(parent_account_code_id, is_active, sort_order);
        create index if not exists idx_member_category on member(member_category_code_id);
        create index if not exists idx_member_group on member(member_group);
        create index if not exists idx_member_name on member(member_name);
        create index if not exists idx_member_mobile on member(mobile_phone);
        create index if not exists idx_member_email on member(email);
        create index if not exists idx_member_active_name on member(is_active, member_name);
        create index if not exists idx_product_category on product(category_code_id);
        create index if not exists idx_product_inventory_type on product(inventory_management_type_code_id);
        create index if not exists idx_product_unit on product(inventory_unit_code_id);
        create index if not exists idx_product_cycle on product(stock_count_cycle_code_id);
        create index if not exists idx_product_name on product(product_name);
        create index if not exists idx_product_set on product(is_set);
        create index if not exists idx_composition_parent on product_composition(parent_product_id);
        create index if not exists idx_composition_child on product_composition(child_product_id);
        create index if not exists idx_order_header_ordered on order_header(ordered_at);
        create index if not exists idx_order_header_completed on order_header(completed_at);
        create index if not exists idx_order_header_step on order_header(order_step_code_id);
        create index if not exists idx_order_header_member on order_header(orderer_member_id);
        create index if not exists idx_order_header_account_status on order_header(account_status_code_id);
        create index if not exists idx_order_header_account_method on order_header(account_method_code_id);
        create index if not exists idx_order_header_due on order_header(settlement_due_date);
        create index if not exists idx_order_header_step_ordered on order_header(order_step_code_id, ordered_at);
        create index if not exists idx_order_header_status_ordered on order_header(account_status_code_id, ordered_at);
        create index if not exists idx_order_header_member_ordered on order_header(orderer_member_id, ordered_at);
        create index if not exists idx_order_detail_step_only on order_detail(current_step_code_id);
        create index if not exists idx_order_detail_product on order_detail(product_id);
        create index if not exists idx_order_detail_recipient on order_detail(recipient_member_id);
        create index if not exists idx_order_detail_delivery on order_detail(requested_delivery_at);
        create index if not exists idx_order_detail_completed on order_detail(completed_at);
        create index if not exists idx_history_previous_step on order_detail_step_history(previous_step_code_id);
        create index if not exists idx_history_current_step on order_detail_step_history(current_step_code_id);
        create index if not exists idx_history_changed_at on order_detail_step_history(changed_at);
        create index if not exists idx_history_changed_by on order_detail_step_history(changed_by_user_id);
        create index if not exists idx_history_detail_changed on order_detail_step_history(order_detail_id, changed_at);
        create index if not exists idx_transaction_order on transaction_header(order_header_id);
        create index if not exists idx_transaction_type on transaction_header(transaction_type_code_id);
        create index if not exists idx_transaction_detail_account on transaction_header(account_detail_code_id);
        create index if not exists idx_transaction_method on transaction_header(account_method_code_id);
        create index if not exists idx_transaction_status on transaction_header(account_status_code_id);
        create index if not exists idx_transaction_vendor on transaction_header(vendor_name);
        create index if not exists idx_transaction_due on transaction_header(settlement_due_date);
        create index if not exists idx_transaction_account_date on transaction_header(account_detail_code_id, transaction_date);
        create index if not exists idx_transaction_vendor_date on transaction_header(vendor_name, transaction_date);
        create index if not exists idx_transaction_item_product on transaction_item(product_id);
        create index if not exists idx_transaction_item_name on transaction_item(item_name);
        create index if not exists idx_transaction_item_unit on transaction_item(unit_code_id);
        create index if not exists idx_transaction_item_date on transaction_item(item_date);
        create index if not exists idx_transaction_item_inventory on transaction_item(inventory_reflected_yn);
        create index if not exists idx_transaction_item_product_date on transaction_item(product_id, item_date);
        create index if not exists idx_transaction_item_name_spec on transaction_item(item_name, specification);
        create index if not exists idx_evidence_header on transaction_evidence(transaction_header_id);
        create index if not exists idx_evidence_type on transaction_evidence(evidence_type_code_id);
        create index if not exists idx_evidence_date on transaction_evidence(issued_date);
        create index if not exists idx_evidence_header_type on transaction_evidence(transaction_header_id, evidence_type_code_id);
        create index if not exists idx_inventory_item on inventory_transaction(transaction_item_id);
        create index if not exists idx_inventory_type on inventory_transaction(inventory_type_code_id);
        create index if not exists idx_inventory_unit on inventory_transaction(unit_code_id);
        """
    )


def seed_reference_data(conn: sqlite3.Connection) -> None:
    codes = [
        (1, 'USER_ROLE', 'ADMIN', '관리자'), (20, 'PRODUCT_CATEGORY', 'FINISHED', '완제품'), (21, 'PRODUCT_CATEGORY', 'FLOWER', '꽃·난'),
        (22, 'PRODUCT_CATEGORY', 'POT', '화분·용기'), (23, 'PRODUCT_CATEGORY', 'MATERIAL', '부자재'), (25, 'PRODUCT_CATEGORY', 'SERVICE', '서비스'),
        (40, 'UNIT', 'EA', '개'), (41, 'UNIT', 'STEM', '본'), (42, 'UNIT', 'POT', '분'),
        (30, 'INVENTORY_MANAGEMENT_TYPE', 'EXACT', '정확 수량관리'), (31, 'INVENTORY_MANAGEMENT_TYPE', 'STANDARD', '표준 수량관리'), (33, 'INVENTORY_MANAGEMENT_TYPE', 'NONE', '수량관리안함'),
    ]
    conn.executemany("insert or ignore into common_code(common_code_id, code_group, code, code_name) values (?, ?, ?, ?)", codes)
    full_codes = [
        (2, 'USER_ROLE', 'MANAGER', 'Manager'), (3, 'USER_ROLE', 'SALES', 'Sales'),
        (4, 'USER_ROLE', 'FLORIST', 'Florist'), (5, 'USER_ROLE', 'DELIVERY', 'Delivery'),
        (6, 'USER_ROLE', 'ACCOUNT', 'Accounting'),
        (10, 'MEMBER_CATEGORY', 'CUSTOMER', 'Customer'), (11, 'MEMBER_CATEGORY', 'COMPANY', 'Company'),
        (12, 'MEMBER_CATEGORY', 'VENDOR', 'Vendor'), (13, 'MEMBER_CATEGORY', 'RECIPIENT', 'Recipient'),
        (24, 'PRODUCT_CATEGORY', 'SOIL', 'Soil'),
        (30, 'INVENTORY_MANAGEMENT_TYPE', 'EXACT', 'Exact'),
        (31, 'INVENTORY_MANAGEMENT_TYPE', 'STANDARD', 'Standard'),
        (32, 'INVENTORY_MANAGEMENT_TYPE', 'PERIODIC', 'Periodic'),
        (43, 'UNIT', 'KG', 'kg'), (44, 'UNIT', 'G', 'g'), (45, 'UNIT', 'L', 'L'),
        (46, 'UNIT', 'M', 'm'), (47, 'UNIT', 'ROLL', 'roll'), (48, 'UNIT', 'BAG', 'bag'),
        (49, 'UNIT', 'BOX', 'box'), (50, 'UNIT', 'BUNDLE', 'bundle'),
        (60, 'STOCK_COUNT_CYCLE', 'DAILY', 'Daily'), (61, 'STOCK_COUNT_CYCLE', 'WEEKLY', 'Weekly'),
        (62, 'STOCK_COUNT_CYCLE', 'MONTHLY', 'Monthly'), (63, 'STOCK_COUNT_CYCLE', 'QUARTERLY', 'Quarterly'),
        (70, 'TRANSACTION_TYPE', 'PURCHASE', 'Purchase'), (71, 'TRANSACTION_TYPE', 'SALE', 'Sale'),
        (72, 'TRANSACTION_TYPE', 'EXPENSE', 'Expense'), (80, 'INVENTORY_TYPE', 'PURCHASE_IN', 'Purchase in'),
        (81, 'INVENTORY_TYPE', 'ORDER_OUT', 'Order out'), (82, 'INVENTORY_TYPE', 'ADJUST_IN', 'Adjustment in'),
        (83, 'INVENTORY_TYPE', 'ADJUST_OUT', 'Adjustment out'), (84, 'INVENTORY_TYPE', 'DISPOSAL', 'Disposal'),
        (85, 'INVENTORY_TYPE', 'RETURN_IN', 'Return in'),
    ]
    conn.executemany("insert or ignore into common_code(common_code_id, code_group, code, code_name) values (?, ?, ?, ?)", full_codes)
    steps = [(1, 'ORDER_RECEIVED', 'ORDER', '주문접수'), (2, 'ORDER_CONFIRMED', 'ORDER', '재고확인'), (3, 'ORDER_PRODUCING', 'ORDER', '제작중'), (4, 'ORDER_DELIVERING', 'ORDER', '배송중'), (5, 'ORDER_COMPLETED', 'ORDER', '배송완료')]
    conn.executemany("insert or ignore into step_code(step_code_id, code, step_type, code_name) values (?, ?, ?, ?)", steps)
    detail_steps = [(10, 'DETAIL_RECEIVED', 'DETAIL', 'Detail received'), (11, 'DETAIL_CONFIRMED', 'DETAIL', 'Detail confirmed'),
                    (12, 'DETAIL_PRODUCING', 'DETAIL', 'Producing'), (13, 'DETAIL_READY', 'DETAIL', 'Ready'),
                    (14, 'DETAIL_DELIVERING', 'DETAIL', 'Delivering'), (15, 'DETAIL_COMPLETED', 'DETAIL', 'Completed'),
                    (16, 'DETAIL_CANCELLED', 'DETAIL', 'Cancelled')]
    conn.executemany("insert or ignore into step_code(step_code_id, code, step_type, code_name) values (?, ?, ?, ?)", detail_steps)
    accounts = [(10, 'CASH', 'METHOD', '현금'), (11, 'CARD', 'METHOD', '카드'), (12, 'BANK_TRANSFER', 'METHOD', '계좌이체'), (20, 'UNPAID', 'STATUS', '미정산'), (22, 'PAID', 'STATUS', '정산완료')]
    conn.executemany("insert or ignore into account_code(account_code_id, code, code_type, code_name) values (?, ?, ?, ?)", accounts)
    full_accounts = [(1, 'PURCHASE_MATERIAL', 'DETAIL', 'Material purchase'), (2, 'PURCHASE_SUPPLY', 'DETAIL', 'Supply purchase'),
                     (3, 'SALES_PRODUCT', 'DETAIL', 'Product sale'), (4, 'DELIVERY_EXPENSE', 'DETAIL', 'Delivery expense'),
                     (21, 'PARTIAL', 'STATUS', 'Partially paid'), (30, 'RECEIPT', 'EVIDENCE', 'Receipt'),
                     (31, 'TAX_INVOICE', 'EVIDENCE', 'Tax invoice'), (32, 'CARD_SLIP', 'EVIDENCE', 'Card slip'),
                     (33, 'BANK_STATEMENT', 'EVIDENCE', 'Bank statement')]
    conn.executemany("insert or ignore into account_code(account_code_id, code, code_type, code_name) values (?, ?, ?, ?)", full_accounts)
    conn.execute("insert or ignore into system_user(system_user_id, login_id, user_name, role_code_id, password_hash) values (1, 'admin', '관리자', 1, 'DEMO_ONLY')")
    conn.execute("update system_user set password_hash=?, password_algorithm='PBKDF2' where login_id='admin' and password_hash='DEMO_ONLY'", (hash_password('admin1234'),))
    initial_users = [
        (2, 'manager01', '운영 매니저', 'manager01@flower.local', '010-1000-0002', 2, 'manager1234'),
        (3, 'sales01', '영업 담당', 'sales01@flower.local', '010-1000-0003', 3, 'sales1234'),
        (4, 'florist01', '플로리스트', 'florist01@flower.local', '010-1000-0004', 4, 'florist1234'),
        (5, 'delivery01', '배송 담당', 'delivery01@flower.local', '010-1000-0005', 5, 'delivery1234'),
        (6, 'user1', '관리자 1', 'user1@flower.local', '010-2000-0001', 1, 'user1234'),
        (7, 'user2', '관리자 2', 'user2@flower.local', '010-2000-0002', 1, 'user1234'),
        (8, 'user3', '관리자 3', 'user3@flower.local', '010-2000-0003', 1, 'user1234'),
        (9, 'user4', '관리자 4', 'user4@flower.local', '010-2000-0004', 1, 'user1234'),
        (10, 'user5', '관리자 5', 'user5@flower.local', '010-2000-0005', 1, 'user1234'),
    ]
    for user_id, login_id, user_name, email, mobile, role_id, password in initial_users:
        conn.execute("insert or ignore into system_user(system_user_id, login_id, user_name, email, mobile_phone, role_code_id, password_hash, password_algorithm) values (?, ?, ?, ?, ?, ?, ?, 'PBKDF2')", (user_id, login_id, user_name, email, mobile, role_id, hash_password(password)))


def seed_dml_data(conn: sqlite3.Connection) -> None:
    if conn.execute("select 1 from product limit 1").fetchone():
        return
    products = [
        (1, 'FG-ORCHID-001', 20, '동양난 기본형', 120000, 180000, 30, 42, 0, 2),
        (2, 'FG-POT-001', 20, '개업 대형화분', 90000, 150000, 30, 40, 0, 1),
        (3, 'FG-BASKET-001', 20, '축하 꽃바구니', 50000, 90000, 30, 40, 0, 2),
        (10, 'FL-ROSE-RED', 21, '빨강 장미', 1800, 3500, 31, 41, 80, 30),
        (11, 'FL-LILY-WHITE', 21, '흰 백합', 2500, 4500, 31, 41, 40, 15),
        (20, 'POT-CERAMIC-M', 22, '세라믹 화분', 15000, 25000, 30, 40, 12, 4),
        (34, 'MAT-CARD', 23, '메시지 카드', 300, 1000, 30, 40, 100, 30),
        (40, 'SVC-DELIVERY', 25, '배송 서비스', 0, 15000, 33, None, 0, 0),
    ]
    conn.executemany("""insert into product(product_id, product_code, category_code_id, product_name, cost_price, fixed_price,
        inventory_management_type_code_id, inventory_unit_code_id, stock_quantity, safety_stock_quantity)
        values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""", products)
    # Complete the product master from db3(DML): the same product can have
    # multiple purchase pack sizes, while product_id remains stable.
    conn.execute("update product set product_code='FL-ORCHID-001', product_name='Orchid', cost_price=25000, fixed_price=35000, inventory_management_type_code_id=30, inventory_unit_code_id=42, stock_quantity=18, safety_stock_quantity=5 where product_id=10")
    conn.execute("update product set product_code='FL-ROSE-RED', product_name='Red rose' where product_id=11")
    conn.executemany("""insert into product(product_id, product_code, category_code_id, product_name, cost_price, fixed_price,
        inventory_management_type_code_id, inventory_unit_code_id, stock_quantity, safety_stock_quantity)
        values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""", [
        (12, 'FL-LILY-WHITE', 21, 'White lily', 2500, 4500, 31, 41, 40, 15),
        (13, 'FL-FOLIAGE-001', 21, 'Foliage', 1200, 2500, 31, 41, 50, 20),
        (21, 'POT-BASKET-M', 22, 'Basket', 8000, 15000, 30, 40, 15, 5),
        (30, 'SOIL-MASA', 24, 'Masa soil', 0, 0, 33, None, 0, 0),
        (31, 'SOIL-POTTING', 24, 'Potting soil', 0, 0, 33, None, 0, 0),
        (32, 'MAT-RIBBON-RED', 23, 'Red ribbon', 0, 0, 32, 46, 0, 0),
        (33, 'MAT-OASIS', 23, 'Oasis foam', 1000, 2000, 30, 40, 30, 10),
        (35, 'MAT-WRAP', 23, 'Wrapping paper', 0, 0, 32, 40, 0, 0),
    ])
    conn.executemany("""insert into product_composition(product_composition_id, parent_product_id, child_product_id,
        standard_quantity, loss_rate, auto_deduct_yn, is_optional, remarks)
        values (?, ?, ?, ?, ?, ?, ?, ?)""", [
        (1, 1, 10, 4, 0, 'Y', 'N', 'Orchid composition'), (2, 1, 20, 1, 0, 'Y', 'N', 'Ceramic pot'),
        (3, 1, 30, 5, 0, 'N', 'N', 'Soil is not auto deducted'), (4, 1, 34, 1, 0, 'Y', 'Y', 'Optional card'),
        (5, 3, 11, 8, 5, 'Y', 'N', 'Red roses'), (6, 3, 12, 4, 5, 'Y', 'N', 'White lilies'),
        (7, 3, 13, 5, 5, 'Y', 'N', 'Foliage'), (8, 3, 21, 1, 0, 'Y', 'N', 'Basket'),
    ])
    members = [(1, 'M000001', '개인', '홍길동', '010-2000-0001'), (2, 'M000002', '개인', '김하늘', '010-2000-0002'), (3, 'M000003', '기업', '나목기업 총무팀', '010-3000-0001'), (8, 'R000001', '수령인', '이승진', '010-5000-0001'), (9, 'R000002', '수령인', '박소연', '010-5000-0002')]
    conn.executemany("insert into member(member_id, member_no, member_group, member_name, mobile_phone) values (?, ?, ?, ?, ?)", members)
    orders = [
        (1, 'OR-20260721-001', '2026-07-21 09:15:00', '2026-07-22 14:00:00', 5, 3, '나목기업', '나목기업 총무팀', '010-3000-0001', 22, 11, 180000, 180000),
        (2, 'OR-20260724-001', '2026-07-24 10:30:00', '2026-07-25 11:00:00', 5, 1, '개인', '홍길동', '010-2000-0001', 22, 11, 90000, 90000),
        (3, 'OR-20260730-001', '2026-07-30 16:20:00', '2026-08-01 10:00:00', 3, 3, '세움건설', '세움건설 인사팀', '010-3000-0002', 20, 12, 300000, 0),
    ]
    conn.executemany("""insert into order_header(order_header_id, order_no, ordered_at, requested_delivery_at, order_step_code_id,
        orderer_member_id, orderer_group, orderer_name, orderer_mobile_phone, account_status_code_id, account_method_code_id, trade_amount, settled_amount)
        values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""", orders)
    details = [
        (1, 1, '2026-07-22 14:00:00', 5, 1, '동양난 기본형', 180000, 1, 180000, '06100', '서울 강남구 테헤란로 100', '10층 대표이사실', 8, '나목기업', '이승진', '010-5000-0001', '취임을 축하드립니다', '나목기업 임직원 일동', '배송 전 담당자 연락'),
        (2, 2, '2026-07-25 11:00:00', 5, 3, '축하 꽃바구니', 90000, 1, 90000, '04000', '서울 마포구 월드컵북로 20', '1층 로비', 9, '개인', '박소연', '010-5000-0002', '개업을 축하합니다', '홍길동', '새 출발을 응원합니다.'),
        (3, 3, '2026-08-01 10:00:00', 3, 2, '개업 대형화분', 150000, 2, 300000, '04500', '서울 중구 세종대로 50', '신관 3층', None, '세움건설', '김현수', '010-6000-0001', '개업을 축하드립니다', '세움건설 대표이사', '화분 2개 각각 리본 부착'),
    ]
    conn.executemany("""insert into order_detail(order_detail_id, order_header_id, requested_delivery_at, current_step_code_id, product_id,
        product_name, unit_price, quantity, total_amount, zipcode, delivery_address, delivery_detail_address, recipient_member_id,
        recipient_group, recipient_name, recipient_mobile_phone, ribbon_congratulation, ribbon_sender, special_requests)
        values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""", details)
    for detail in details:
        conn.execute("insert into order_detail_step_history(order_detail_id, current_step_code_id, changed_at, change_reason) values (?, ?, ?, ?)", (detail[0], detail[3], now_text(), 'DML 초기 데이터'))

    conn.executemany("""insert into transaction_header(transaction_header_id, transaction_no, transaction_date,
        transaction_type_code_id, transaction_detail, vendor_name, account_detail_code_id, account_method_code_id,
        account_status_code_id, total_amount, settled_amount, settlement_due_date, settled_at, remarks)
        values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""", [
        (1, 'TX-20260701-001', '2026-07-01', 70, 'Flower purchase', 'Seoul Flower', 1, 12, 22, 300000, 300000, '2026-07-01', '2026-07-01 14:00:00', None),
        (2, 'TX-20260702-001', '2026-07-02', 70, 'Soil purchase', 'Green Material', 1, 12, 22, 30000, 30000, '2026-07-02', '2026-07-02 15:10:00', None),
        (3, 'TX-20260720-001', '2026-07-20', 72, 'Delivery expense', 'Delivery vendor', 4, 12, 22, 45000, 45000, '2026-07-20', '2026-07-20 18:00:00', None),
    ])
    conn.executemany("""insert into transaction_item(transaction_item_id, transaction_header_id, item_date, product_id,
        item_name, specification, unit_quantity, unit_code_id, quantity, unit_price, supply_amount, total_amount, inventory_reflected_yn)
        values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""", [
        (1, 1, '2026-07-01', 10, 'Orchid', 'Medium', 1, 42, 10, 30000, 300000, 300000, 'Y'),
        (2, 2, '2026-07-02', 30, 'Masa soil', '10kg pack', 10, 43, 3, 10000, 30000, 30000, 'N'),
        (3, 3, '2026-07-20', None, 'Delivery service', 'Gangnam area', 1, 40, 3, 15000, 45000, 45000, 'N'),
    ])
    conn.executemany("""insert into inventory_transaction(inventory_transaction_id, product_id, transaction_item_id,
        inventory_type_code_id, quantity, unit_code_id, unit_cost, reference_type, reference_id, balance_after, remarks)
        values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""", [
        (1, 10, 1, 80, 10, 42, 30000, 'TRANSACTION_ITEM', 1, 28, 'Purchase receipt'),
    ])
    conn.execute("""insert into transaction_evidence(transaction_evidence_id, transaction_header_id, evidence_type_code_id,
        original_file_name, stored_file_name, file_path, mime_type, file_size, issued_date)
        values (1, 1, 31, 'tax_invoice.pdf', 'tx_1_tax_invoice.pdf', '/evidence/2026/07/tx_1_tax_invoice.pdf', 'application/pdf', 182400, '2026-07-01')""")


def validate_seed_data(conn: sqlite3.Connection) -> None:
    """Fail startup if the checked-in seed violates the documented model."""
    violations = conn.execute("pragma foreign_key_check").fetchall()
    if violations:
        raise RuntimeError(f"seed foreign-key validation failed: {violations[:3]}")
    mismatch = conn.execute("""select h.transaction_header_id
        from transaction_header h left join transaction_item i on i.transaction_header_id=h.transaction_header_id
        group by h.transaction_header_id, h.total_amount
        having h.total_amount != coalesce(sum(i.total_amount), 0)""").fetchall()
    if mismatch:
        raise RuntimeError(f"transaction totals do not match items: {mismatch}")


def init_db() -> None:
    with db() as conn:
        # The documented DDL is the sole schema. Legacy order/inventory tables
        # are intentionally removed instead of being carried forward.
        conn.execute("drop table if exists order_status_history")
        conn.execute("drop table if exists order_lines_legacy")
        conn.execute("drop table if exists orders_legacy")
        conn.execute("drop table if exists order_lines")
        conn.execute("drop table if exists orders")
        conn.execute("drop table if exists inventory")
        create_schema(conn)
        seed_reference_data(conn)
        seed_dml_data(conn)
        validate_seed_data(conn)


def status_name(conn: sqlite3.Connection, step_id: int) -> str:
    row = conn.execute("select code_name from step_code where step_code_id = ?", (step_id,)).fetchone()
    return row[0] if row else '주문접수'


def normalize_order(order: dict) -> dict:
    value = order.get('requested_delivery_at') or ''
    parts = value.split()
    order.update({
        'order_id': order['order_no'], 'customer_name': order['orderer_name'], 'customer_phone': order.get('orderer_mobile_phone') or '',
        'status': order['status_name'], 'order_status': order['status_name'], 'price': order['trade_amount'],
        'memo': order.get('special_requests') or '', 'delivery_date': parts[0] if parts else '', 'delivery_time': parts[1] if len(parts) > 1 else '',
    })
    return order


def get_order(order_no: str) -> dict | None:
    with db() as conn:
        order = conn.execute("""select h.*, s.code_name status_name, min(d.product_name) product_name, min(d.recipient_name) recipient_name,
            min(d.recipient_mobile_phone) recipient_phone, min(d.delivery_address || ' ' || d.delivery_detail_address) delivery_address,
            count(d.order_detail_id) item_count, coalesce(sum(d.quantity), 0) item_quantity, coalesce(sum(d.total_amount), h.trade_amount) items_amount,
            min(d.special_requests) special_requests from order_header h join step_code s on s.step_code_id=h.order_step_code_id
            left join order_detail d on d.order_header_id=h.order_header_id where h.order_no=? group by h.order_header_id""", (order_no,)).fetchone()
        if not order:
            return None
        result = normalize_order(row_to_dict(order));
        result['items'] = []
        for item_row in conn.execute("select d.*, p.product_code from order_detail d left join product p on p.product_id=d.product_id where d.order_header_id=? order by d.order_detail_id", (order['order_header_id'],)).fetchall():
            item = row_to_dict(item_row)
            # Keep the small API adapter so the existing production UI can use
            # the new order_detail model without knowing the legacy field names.
            item.update({'sale_amount': item['total_amount'], 'list_amount': item['total_amount'], 'line_request': item['special_requests'] or '', 'line_status': result['status']})
            result['items'].append(item)
        result['lines'] = result['items']
        result['history'] = [row_to_dict(x) for x in conn.execute("""select h.changed_at, ps.code_name previous_status, cs.code_name new_status, h.change_reason
            from order_detail_step_history h left join step_code ps on ps.step_code_id=h.previous_step_code_id join step_code cs on cs.step_code_id=h.current_step_code_id
            join order_detail d on d.order_detail_id=h.order_detail_id where d.order_header_id=? order by h.changed_at desc""", (order['order_header_id'],)).fetchall()]
        result['files'] = []
        return result


def card_html(order: dict) -> str:
    first = order['items'][0] if order['items'] else {}
    return f'''<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>{escape(order['order_no'])} 주문카드</title><link rel="stylesheet" href="/static/styles.css"></head><body class="print-page"><main class="order-card"><section class="card-head"><div><p class="eyebrow">FLOWER ORDER CARD</p><h1>{escape(order['order_no'])}</h1></div><div>{escape(order['status'])}</div></section><section class="card-grid"><div><span>상품</span><strong>{escape(first.get('product_name',''))}</strong></div><div><span>배송</span><strong>{escape(order.get('requested_delivery_at') or '')}</strong></div><div><span>주문자</span><strong>{escape(order['orderer_name'])} {escape(order.get('orderer_mobile_phone') or '')}</strong></div><div><span>받는 분</span><strong>{escape(first.get('recipient_name',''))} {escape(first.get('recipient_mobile_phone') or '')}</strong></div><div class="wide"><span>주소</span><strong>{escape(first.get('delivery_address',''))} {escape(first.get('delivery_detail_address',''))}</strong></div><div class="wide"><span>카드 메시지</span><strong>{escape(first.get('card_message') or '')}</strong></div></section><footer><button onclick="window.print()">인쇄</button></footer></main></body></html>'''


class App(BaseHTTPRequestHandler):
    def send_bytes(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status); self.send_header('Content-Type', content_type); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)

    def send_json(self, status: int, payload: dict | list) -> None:
        self.send_bytes(status, json.dumps(payload, ensure_ascii=False).encode(), 'application/json; charset=utf-8')

    def send_json_with_cookie(self, status: int, payload: dict, cookie: str) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode()
        self.send_response(status); self.send_header('Content-Type', 'application/json; charset=utf-8'); self.send_header('Set-Cookie', cookie); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)

    def send_csv(self, filename: str, rows: list[dict]) -> None:
        fields = ['login_id','user_name','email','mobile_phone','role_code_id','locked_until','password_error_count','password_changed_at','last_login_at','is_active','created_at','updated_at']
        stream = io.StringIO(); writer = csv.DictWriter(stream, fieldnames=fields, extrasaction='ignore'); writer.writeheader(); writer.writerows(rows)
        body = ('\ufeff' + stream.getvalue()).encode('utf-8')
        self.send_response(200); self.send_header('Content-Type', 'text/csv; charset=utf-8'); self.send_header('Content-Disposition', f'attachment; filename="{filename}"'); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)

    def read_json(self) -> dict:
        length = int(self.headers.get('Content-Length', '0')); return json.loads(self.rfile.read(length).decode()) if length else {}

    def current_user(self) -> dict | None:
        raw = self.headers.get('Cookie', '')
        token = next((part.strip().split('=', 1)[1] for part in raw.split(';') if part.strip().startswith('bloom_session=')), '')
        return SESSIONS.get(token)

    def require_auth(self) -> bool:
        if self.current_user(): return True
        self.send_json(401, {'error': '로그인이 필요합니다.'}); return False

    def login(self) -> None:
        payload = self.read_json(); login_id = str(payload.get('login_id', '')).strip(); password = str(payload.get('password', ''))
        with db() as conn:
            row = conn.execute("select u.*, c.code_name role_name from system_user u left join common_code c on c.common_code_id=u.role_code_id where u.login_id=? and u.is_active='Y'", (login_id,)).fetchone()
            if not row or not verify_password(password, row['password_hash']): return self.send_json(401, {'error': '아이디 또는 비밀번호가 올바르지 않습니다.'})
            conn.execute('update system_user set last_login_at=?, updated_at=? where system_user_id=?', (now_text(), now_text(), row['system_user_id']))
        token = secrets.token_urlsafe(32); user = row_to_dict(row); user.pop('password_hash', None); SESSIONS[token] = user
        self.send_json_with_cookie(200, {'user': user}, f'bloom_session={token}; Path=/; HttpOnly; SameSite=Lax; Max-Age=28800')

    def logout(self) -> None:
        raw = self.headers.get('Cookie', '')
        token = next((part.strip().split('=', 1)[1] for part in raw.split(';') if part.strip().startswith('bloom_session=')), '')
        SESSIONS.pop(token, None)
        self.send_json_with_cookie(200, {'ok': True}, 'bloom_session=; Path=/; HttpOnly; Max-Age=0')

    def collection(self, table: str, query: dict | None = None) -> None:
        queries = {'member': "select m.*, c.code_name member_category_name from member m left join common_code c on c.common_code_id=m.member_category_code_id order by m.member_name", 'system_user': "select u.*, c.code_name role_name from system_user u left join common_code c on c.common_code_id=u.role_code_id order by u.user_name", 'transaction_header': 'select * from transaction_header order by transaction_date desc, transaction_header_id desc', 'product': "select p.*, c.code_name category_name, case when exists(select 1 from product_composition pc where pc.parent_product_id=p.product_id) then 'Y' else 'N' end as composed_yn, coalesce((select group_concat(ch.product_name || ' × ' || pc.standard_quantity, ' + ') from product_composition pc join product ch on ch.product_id=pc.child_product_id where pc.parent_product_id=p.product_id), '') as composition_text from product p left join common_code c on c.common_code_id=p.category_code_id order by p.product_name", 'inventory': "select p.product_id,p.product_code,p.product_name,p.stock_quantity,p.safety_stock_quantity,p.inventory_unit_code_id,p.is_active from product p order by p.product_name", 'inventory_history': "select i.*, p.product_code, p.product_name, c.code_name inventory_type_name, ti.item_name, th.transaction_no from inventory_transaction i join product p on p.product_id=i.product_id left join common_code c on c.common_code_id=i.inventory_type_code_id left join transaction_item ti on ti.transaction_item_id=i.transaction_item_id left join transaction_header th on th.transaction_header_id=ti.transaction_header_id order by i.occurred_at desc, i.inventory_transaction_id desc"}
        sql = queries[table]; params=[]; keyword=(query or {}).get('q', [''])[0].strip()
        if keyword and table == 'system_user': sql = "select u.*, c.code_name role_name from system_user u left join common_code c on c.common_code_id=u.role_code_id where u.login_id like ? or u.user_name like ? or coalesce(u.email,'') like ? or coalesce(u.mobile_phone,'') like ? order by u.user_name"; params=[f'%{keyword}%']*4
        if keyword and table == 'member': sql = "select m.*, c.code_name member_category_name from member m left join common_code c on c.common_code_id=m.member_category_code_id where m.member_no like ? or m.member_name like ? or coalesce(m.mobile_phone,'') like ? or coalesce(m.email,'') like ? order by m.member_name"; params=[f'%{keyword}%']*4
        with db() as conn: rows = conn.execute(sql, params).fetchall()
        self.send_json(200, [row_to_dict(x) for x in rows])

    def create_member(self) -> None:
        p = self.read_json(); name = str(p.get('member_name', '')).strip()
        if not name: return self.send_json(400, {'error': '멤버 이름은 필수입니다.'})
        with db() as conn:
            mid = conn.execute('select coalesce(max(member_id),0)+1 from member').fetchone()[0]
            conn.execute("insert into member(member_id, member_no, member_category_code_id, member_group, member_name, mobile_phone, email) values (?, ?, 10, ?, ?, ?, ?)", (mid, f'M{mid:06d}', p.get('member_group') or '개인', name, p.get('mobile_phone',''), p.get('email')))
            row = conn.execute('select * from member where member_id=?', (mid,)).fetchone()
        self.send_json(201, row_to_dict(row))

    def edit_member(self, member_id: int) -> None:
        p = self.read_json(); allowed = {'member_group','member_name','mobile_phone','telephone','email','is_active'}; values = {k:p[k] for k in allowed if k in p}
        if not values: return self.send_json(400, {'error': '수정할 값이 없습니다.'})
        values['updated_at']=now_text(); assignments=', '.join(f'{k}=?' for k in values)
        with db() as conn: conn.execute(f'update member set {assignments} where member_id=?', (*values.values(), member_id))
        self.send_json(200, {'ok': True})

    def export_members(self) -> None:
        fields=['member_no','member_category_code_id','member_group','member_name','mobile_phone','telephone','email','is_active','created_at','updated_at']
        with db() as conn: rows=[row_to_dict(x) for x in conn.execute('select '+','.join(fields)+' from member order by member_name')]
        stream=io.StringIO(); writer=csv.DictWriter(stream,fieldnames=fields); writer.writeheader(); writer.writerows(rows)
        body=('\ufeff'+stream.getvalue()).encode('utf-8'); self.send_response(200); self.send_header('Content-Type','text/csv; charset=utf-8'); self.send_header('Content-Disposition','attachment; filename="members.csv"'); self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body)

    def import_members(self) -> None:
        text=str(self.read_json().get('csv','')).lstrip('\ufeff'); rows=list(csv.DictReader(io.StringIO(text))); imported=0
        with db() as conn:
            for row in rows:
                no=str(row.get('member_no','')).strip(); name=str(row.get('member_name','')).strip()
                if not no or not name: continue
                existing=conn.execute('select member_id from member where member_no=?',(no,)).fetchone()
                if existing: conn.execute("update member set member_group=?,member_name=?,mobile_phone=?,telephone=?,email=?,is_active=?,updated_at=? where member_id=?",(row.get('member_group') or '개인',name,row.get('mobile_phone'),row.get('telephone'),row.get('email'),row.get('is_active') or 'Y',now_text(),existing[0]))
                else:
                    mid=conn.execute('select coalesce(max(member_id),0)+1 from member').fetchone()[0]; conn.execute("insert into member(member_id,member_no,member_category_code_id,member_group,member_name,mobile_phone,telephone,email,is_active) values (?, ?, ?, ?, ?, ?, ?, ?, ?)",(mid,no,int(row.get('member_category_code_id') or 10),row.get('member_group') or '개인',name,row.get('mobile_phone'),row.get('telephone'),row.get('email'),row.get('is_active') or 'Y'))
                imported+=1
        self.send_json(200, {'imported':imported})

    def create_user(self) -> None:
        p = self.read_json(); login = str(p.get('login_id', '')).strip(); name = str(p.get('user_name', login)).strip(); password = str(p.get('password', ''))
        if not login or not password: return self.send_json(400, {'error': '로그인 ID와 비밀번호는 필수입니다.'})
        with db() as conn:
            uid = conn.execute('select coalesce(max(system_user_id),0)+1 from system_user').fetchone()[0]
            conn.execute("insert into system_user(system_user_id, login_id, user_name, email, mobile_phone, role_code_id, password_hash, password_algorithm) values (?, ?, ?, ?, ?, ?, ?, 'PBKDF2')", (uid, login, name, p.get('email'), p.get('mobile_phone'), int(p.get('role_code_id') or 1), hash_password(password)))
            row = conn.execute('select * from system_user where system_user_id=?', (uid,)).fetchone()
        self.send_json(201, row_to_dict(row))

    def edit_user(self, user_id: int) -> None:
        p = self.read_json(); allowed = {'user_name','email','mobile_phone','role_code_id','is_active'}
        values = {k: p[k] for k in allowed if k in p}
        if not values: return self.send_json(400, {'error': '수정할 값이 없습니다.'})
        values['updated_at'] = now_text(); assignments = ', '.join(f'{k}=?' for k in values)
        with db() as conn: conn.execute(f'update system_user set {assignments} where system_user_id=?', (*values.values(), user_id))
        self.send_json(200, {'ok': True})

    def change_user_password(self, user_id: int) -> None:
        password = str(self.read_json().get('password', ''))
        if len(password) < 8: return self.send_json(400, {'error': '비밀번호는 8자 이상이어야 합니다.'})
        with db() as conn: conn.execute("update system_user set password_hash=?, password_algorithm='PBKDF2', password_error_count=0, password_changed_at=?, updated_at=? where system_user_id=?", (hash_password(password), now_text(), now_text(), user_id))
        self.send_json(200, {'ok': True})

    def reset_user_errors(self, user_id: int) -> None:
        with db() as conn: conn.execute("update system_user set password_error_count=0, locked_until=NULL, updated_at=? where system_user_id=?", (now_text(), user_id))
        self.send_json(200, {'ok': True})

    def import_users_csv(self) -> None:
        text = str(self.read_json().get('csv', '')).lstrip('\ufeff')
        if not text.strip(): return self.send_json(400, {'error': 'CSV 파일이 비어 있습니다.'})
        rows = list(csv.DictReader(io.StringIO(text))); imported = 0
        with db() as conn:
            for row in rows:
                login = str(row.get('login_id', '')).strip(); name = str(row.get('user_name', '')).strip()
                if not login or not name: continue
                existing = conn.execute('select system_user_id from system_user where login_id=?', (login,)).fetchone()
                if existing:
                    conn.execute("update system_user set user_name=?, email=?, mobile_phone=?, role_code_id=?, is_active=?, updated_at=? where system_user_id=?", (name, row.get('email') or None, row.get('mobile_phone') or None, int(row.get('role_code_id') or 1), row.get('is_active') or 'Y', now_text(), existing[0]))
                else:
                    uid = conn.execute('select coalesce(max(system_user_id),0)+1 from system_user').fetchone()[0]
                    password = row.get('password')
                    if not password: continue
                    conn.execute("insert into system_user(system_user_id, login_id, user_name, email, mobile_phone, role_code_id, password_hash, password_algorithm) values (?, ?, ?, ?, ?, ?, ?, 'PBKDF2')", (uid, login, name, row.get('email') or None, row.get('mobile_phone') or None, int(row.get('role_code_id') or 1), hash_password(password)))
                imported += 1
        self.send_json(200, {'imported': imported})

    def create_transaction(self) -> None:
        p = self.read_json(); required = ['transaction_date','vendor_name','transaction_detail','total_amount']
        if any(not str(p.get(k, '')).strip() for k in required): return self.send_json(400, {'error': '거래일, 거래처, 내용, 금액을 입력하세요.'})
        with db() as conn:
            tid = conn.execute('select coalesce(max(transaction_header_id),0)+1 from transaction_header').fetchone()[0]
            no = f'TX-{datetime.now():%Y%m%d}-{tid:03d}'; amount = int(p['total_amount'])
            conn.execute("insert into transaction_header(transaction_header_id, transaction_no, transaction_date, transaction_type_code_id, transaction_detail, vendor_name, account_detail_code_id, account_method_code_id, account_status_code_id, total_amount, settled_amount) values (?, ?, ?, 70, ?, ?, 1, 10, 22, ?, ?)", (tid, no, p['transaction_date'], p['transaction_detail'], p['vendor_name'], amount, amount))
            row = conn.execute('select * from transaction_header where transaction_header_id=?', (tid,)).fetchone()
        self.send_json(201, row_to_dict(row))

    def create_transaction(self) -> None:
        p = self.read_json(); items = p.get('items') or []
        required = ['transaction_date', 'vendor_name', 'transaction_detail']
        if any(not str(p.get(k, '')).strip() for k in required):
            return self.send_json(400, {'error': '거래일, 거래처명, 거래 내용을 입력하세요.'})
        if not items: return self.send_json(400, {'error': '거래 아이템을 하나 이상 입력하세요.'})
        with db() as conn:
            tid = conn.execute('select coalesce(max(transaction_header_id),0)+1 from transaction_header').fetchone()[0]
            no = f'TX-{datetime.now():%Y%m%d}-{tid:03d}'
            total = sum(int(float(x.get('total_amount') or ((float(x.get('unit_price') or 0)-float(x.get('unit_discount') or 0))*float(x.get('quantity') or 1)))) for x in items if str(x.get('item_name','')).strip())
            conn.execute("insert into transaction_header(transaction_header_id,transaction_no,transaction_date,order_header_id,transaction_type_code_id,transaction_detail,vendor_name,account_detail_code_id,account_method_code_id,account_status_code_id,total_amount,settled_amount,settlement_due_date,settled_at,remarks) values (?,?,?, ?,?,?,?,?, ?, ?,?,?, ?, ?, ?)", (tid,no,p['transaction_date'],p.get('order_header_id') or None,int(p.get('transaction_type_code_id') or 70),p.get('transaction_detail','').strip(),p['vendor_name'].strip(),int(p.get('account_detail_code_id') or 1),int(p.get('account_method_code_id') or 10),int(p.get('account_status_code_id') or 22),total,float(p.get('settled_amount') or 0),p.get('settlement_due_date') or None,p.get('settled_at') or None,p.get('remarks') or None))
            next_item = conn.execute('select coalesce(max(transaction_item_id),0)+1 from transaction_item').fetchone()[0]
            for offset, x in enumerate(items):
                if not str(x.get('item_name','')).strip(): continue
                qty=float(x.get('quantity') or 1); price=float(x.get('unit_price') or 0); discount=float(x.get('unit_discount') or 0); amount=float(x.get('total_amount') or ((price-discount)*qty)); supply=float(x.get('supply_amount') or amount); tax=float(x.get('tax_amount') or 0)
                conn.execute("insert into transaction_item(transaction_item_id,transaction_header_id,item_date,product_id,item_name,specification,unit_quantity,unit_code_id,quantity,unit_price,unit_discount,supply_amount,tax_amount,total_discount,total_amount,inventory_reflected_yn,remarks) values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (next_item+offset,tid,x.get('item_date') or p['transaction_date'],x.get('product_id') or None,x['item_name'].strip(),x.get('specification') or None,float(x.get('unit_quantity') or 1),int(x.get('unit_code_id') or 40),qty,price,discount,supply,tax,discount*qty,amount,x.get('inventory_reflected_yn') or 'N',x.get('remarks') or None))
            row = conn.execute('select * from transaction_header where transaction_header_id=?', (tid,)).fetchone()
        self.send_json(201, row_to_dict(row))

    def product_detail(self, product_id: int) -> None:
        with db() as conn:
            product = conn.execute("select p.*, c.code_name category_name from product p left join common_code c on c.common_code_id=p.category_code_id where p.product_id=?", (product_id,)).fetchone()
            if not product: return self.send_json(404, {'error': '상품을 찾을 수 없습니다.'})
            result = row_to_dict(product)
            result['compositions'] = [row_to_dict(x) for x in conn.execute("select pc.*, p.product_code child_product_code, p.product_name child_product_name from product_composition pc join product p on p.product_id=pc.child_product_id where pc.parent_product_id=? order by pc.product_composition_id", (product_id,)).fetchall()]
        self.send_json(200, result)

    def save_product(self, product_id: int | None = None) -> None:
        p = self.read_json(); code = str(p.get('product_code','')).strip(); name = str(p.get('product_name','')).strip(); compositions = p.get('compositions') or []
        if not code or not name: return self.send_json(400, {'error': '상품코드와 상품명을 입력하세요.'})
        compositions = [x for x in compositions if str(x.get('child_product_id','')).strip()]
        with db() as conn:
            if product_id is None:
                product_id = conn.execute('select coalesce(max(product_id),0)+1 from product').fetchone()[0]
                if conn.execute('select 1 from product where product_code=?', (code,)).fetchone(): return self.send_json(400, {'error': '이미 사용 중인 상품코드입니다.'})
                conn.execute("insert into product(product_id,product_code,category_code_id,product_name,cost_price,fixed_price,inventory_management_type_code_id,inventory_unit_code_id,stock_quantity,safety_stock_quantity,stock_count_cycle_code_id,is_set,image_path,remarks,is_active) values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (product_id,code,int(p.get('category_code_id') or 20),name,float(p.get('cost_price') or 0),float(p.get('fixed_price') or 0),int(p.get('inventory_management_type_code_id') or 30),int(p.get('inventory_unit_code_id') or 40),float(p.get('stock_quantity') or 0),float(p.get('safety_stock_quantity') or 0),p.get('stock_count_cycle_code_id') or None,'Y' if compositions else (p.get('is_set') or 'N'),p.get('image_path') or None,p.get('remarks') or None,p.get('is_active') or 'Y'))
            else:
                if conn.execute('select 1 from product where product_code=? and product_id<>?', (code,product_id)).fetchone(): return self.send_json(400, {'error': '이미 사용 중인 상품코드입니다.'})
                conn.execute("update product set product_code=?,category_code_id=?,product_name=?,cost_price=?,fixed_price=?,inventory_management_type_code_id=?,inventory_unit_code_id=?,stock_quantity=?,safety_stock_quantity=?,stock_count_cycle_code_id=?,is_set=?,image_path=?,remarks=?,is_active=?,updated_at=? where product_id=?", (code,int(p.get('category_code_id') or 20),name,float(p.get('cost_price') or 0),float(p.get('fixed_price') or 0),int(p.get('inventory_management_type_code_id') or 30),int(p.get('inventory_unit_code_id') or 40),float(p.get('stock_quantity') or 0),float(p.get('safety_stock_quantity') or 0),p.get('stock_count_cycle_code_id') or None,'Y' if compositions else (p.get('is_set') or 'N'),p.get('image_path') or None,p.get('remarks') or None,p.get('is_active') or 'Y',now_text(),product_id))
                conn.execute('delete from product_composition where parent_product_id=?', (product_id,))
            for c in compositions:
                child_id=int(c['child_product_id'])
                if child_id==product_id: continue
                conn.execute("insert into product_composition(product_composition_id,parent_product_id,child_product_id,standard_quantity,loss_rate,auto_deduct_yn,is_optional,remarks) values ((select coalesce(max(product_composition_id),0)+1 from product_composition),?,?,?,?,?,?,?)", (product_id,child_id,float(c.get('standard_quantity') or 1),float(c.get('loss_rate') or 0),c.get('auto_deduct_yn') or 'Y',c.get('is_optional') or 'N',c.get('remarks') or None))
        self.send_json(201 if product_id is not None else 200, {'ok': True, 'product_id': product_id})

    def do_GET(self) -> None:
        parsed = urlparse(self.path); path = unquote(parsed.path)
        if path == '/': return self.serve_file(STATIC_DIR / ('index.html' if self.current_user() else 'login.html'))
        if path.startswith('/static/'): return self.serve_file(BASE_DIR / path.lstrip('/'))
        if path == '/api/me': return self.send_json(200, {'user': self.current_user()}) if self.current_user() else self.send_json(401, {'error': '로그인이 필요합니다.'})
        if path.startswith('/api/') and not self.require_auth(): return
        if path == '/api/orders': return self.list_orders(parse_qs(parsed.query))
        if path == '/api/members': return self.collection('member')
        if path == '/api/members/export': return self.export_members()
        if path == '/api/users/export':
            with db() as conn: return self.send_csv('system_users.csv', [row_to_dict(x) for x in conn.execute('select login_id,user_name,email,mobile_phone,role_code_id,locked_until,password_error_count,password_changed_at,last_login_at,is_active,created_at,updated_at from system_user order by system_user_id')])
        if path == '/api/users': return self.collection('system_user', parse_qs(parsed.query))
        if path == '/api/transactions': return self.collection('transaction_header')
        if path == '/api/products': return self.collection('product', parse_qs(parsed.query))
        if path == '/api/inventory/history': return self.collection('inventory_history', parse_qs(parsed.query))
        if path == '/api/inventory': return self.collection('inventory', parse_qs(parsed.query))
        if path.startswith('/api/products/'):
            return self.product_detail(int(path.rsplit('/',1)[-1]))
        if path.startswith('/api/orders/'): return self.send_json(200, get_order(path.split('/')[-1])) if get_order(path.split('/')[-1]) else self.send_json(404, {'error': '주문을 찾을 수 없습니다.'})
        if path.startswith('/card/'):
            order = get_order(path.split('/')[-1]); return self.send_json(404, {'error': '주문을 찾을 수 없습니다.'}) if not order else self.send_bytes(200, card_html(order).encode(), 'text/html; charset=utf-8')
        self.send_json(404, {'error': 'not found'})

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        if path == '/api/login': return self.login()
        if path == '/api/logout': return self.logout()
        if not self.require_auth(): return
        if path == '/api/orders': return self.create_order()
        if path == '/api/members': return self.create_member()
        if path == '/api/members/import': return self.import_members()
        if path.startswith('/api/members/') and path.endswith('/edit'): return self.edit_member(int(path.split('/')[3]))
        if path == '/api/users': return self.create_user()
        if path == '/api/users/import': return self.import_users_csv()
        if path.startswith('/api/users/') and path.endswith('/password'): return self.change_user_password(int(path.split('/')[3]))
        if path.startswith('/api/users/') and path.endswith('/reset-errors'): return self.reset_user_errors(int(path.split('/')[3]))
        if path.startswith('/api/users/') and path.endswith('/edit'): return self.edit_user(int(path.split('/')[3]))
        if path == '/api/transactions': return self.create_transaction()
        if path == '/api/products': return self.save_product()
        if path.startswith('/api/products/') and path.endswith('/edit'): return self.save_product(int(path.split('/')[3]))
        if path.endswith('/status') and path.startswith('/api/orders/'): return self.update_status(path.split('/')[-2])
        self.send_json(404, {'error': 'not found'})

    def do_DELETE(self) -> None:
        path = urlparse(self.path).path
        if not self.require_auth(): return
        if path.startswith('/api/members/'):
            member_id = int(path.rsplit('/', 1)[-1])
            with db() as conn: conn.execute('delete from member where member_id=?', (member_id,))
            return self.send_json(200, {'ok': True})
        self.send_json(404, {'error': 'not found'})

    def serve_file(self, path: Path) -> None:
        if not path.exists() or not path.is_file(): return self.send_json(404, {'error': 'file not found'})
        self.send_bytes(200, path.read_bytes(), mimetypes.guess_type(str(path))[0] or 'application/octet-stream')

    def list_orders(self, query: dict) -> None:
        keyword = query.get('q', [''])[0].strip(); params = []; where = ''
        if keyword:
            like = f'%{keyword}%'; params = [like] * 5; where = "where h.order_no like ? or h.orderer_name like ? or d.recipient_name like ? or d.product_name like ? or d.delivery_address like ?"
        with db() as conn:
            rows = conn.execute(f"""select h.*, s.code_name status_name, min(d.product_name) product_name, min(d.recipient_name) recipient_name,
                min(d.recipient_mobile_phone) recipient_phone, min(d.delivery_address || ' ' || d.delivery_detail_address) delivery_address,
                count(d.order_detail_id) item_count, coalesce(sum(d.quantity),0) item_quantity, coalesce(sum(d.total_amount),h.trade_amount) items_amount
                from order_header h join step_code s on s.step_code_id=h.order_step_code_id left join order_detail d on d.order_header_id=h.order_header_id {where}
                group by h.order_header_id order by h.requested_delivery_at, h.order_no""", params).fetchall()
        self.send_json(200, [normalize_order(row_to_dict(row)) for row in rows])

    def create_order(self) -> None:
        payload = self.read_json(); required = ['customer_name', 'recipient_name', 'product_name', 'delivery_address', 'delivery_date']; missing = [x for x in required if not str(payload.get(x, '')).strip()]
        if missing: return self.send_json(400, {'error': f"필수값 누락: {', '.join(missing)}"})
        with db() as conn:
            member = conn.execute("select member_id from member where member_id=? or mobile_phone=? or (member_name=? and member_group='개인') limit 1", (int(payload.get('orderer_member_id') or 0), payload.get('customer_phone','').strip(), payload['customer_name'].strip())).fetchone()
            if member:
                member_id = member['member_id']
            else:
                member_id = conn.execute('select coalesce(max(member_id),0)+1 from member').fetchone()[0]
                conn.execute("insert into member(member_id, member_no, member_category_code_id, member_group, member_name, mobile_phone, email) values (?, ?, 10, '개인', ?, ?, ?)", (member_id, f'M{member_id:06d}', payload['customer_name'].strip(), payload.get('customer_phone','').strip(), payload.get('customer_email')))
            next_id = conn.execute('select coalesce(max(order_header_id),0)+1 from order_header').fetchone()[0]; order_no = f"OR-{datetime.now():%Y%m%d}-{next_id:03d}"; now = now_text(); delivery = f"{payload['delivery_date']} {payload.get('delivery_time') or '00:00'}"; amount = int(payload.get('price') or 0)
            conn.execute("insert into order_header(order_header_id, order_no, ordered_at, requested_delivery_at, order_step_code_id, orderer_member_id, orderer_name, orderer_mobile_phone, orderer_email, account_status_code_id, trade_amount, settled_amount) values (?, ?, ?, ?, 1, ?, ?, ?, ?, 10, ?, 0)", (next_id, order_no, now, delivery, member_id, payload['customer_name'].strip(), payload.get('customer_phone','').strip(), payload.get('customer_email'), amount))
            conn.execute("insert into order_detail(order_detail_id, order_header_id, requested_delivery_at, current_step_code_id, product_name, unit_price, quantity, total_amount, delivery_address, recipient_name, recipient_mobile_phone, card_message, special_requests) values (?, ?, ?, 1, ?, ?, 1, ?, ?, ?, ?, ?, ?)", (next_id, next_id, delivery, payload['product_name'].strip(), amount, amount, payload['delivery_address'].strip(), payload['recipient_name'].strip(), payload.get('recipient_phone','').strip(), payload.get('message','').strip(), payload.get('memo','').strip()))
            conn.execute("insert into order_detail_step_history(order_detail_id, current_step_code_id, changed_at, change_reason) values (?, 1, ?, '주문 등록')", (next_id, now))
        self.send_json(201, get_order(order_no))

    def create_order(self) -> None:
        payload = self.read_json(); details = payload.get('details') or []
        if not details: details = [{'product_name': payload.get('product_name'), 'quantity': payload.get('quantity') or 1, 'price': payload.get('price') or 0, 'recipient_name': payload.get('recipient_name'), 'recipient_phone': payload.get('recipient_phone'), 'delivery_address': payload.get('delivery_address'), 'message': payload.get('message')}]
        required = ['customer_name']
        if any(not str(payload.get(k, '')).strip() for k in required): return self.send_json(400, {'error': '주문자와 배송일은 필수입니다.'})
        details = [d for d in details if str(d.get('product_name','')).strip()]
        if not details: return self.send_json(400, {'error': '최소 한 개의 주문 상품을 입력하세요.'})
        with db() as conn:
            member = conn.execute("select member_id from member where mobile_phone=? or (member_name=? and member_group='개인') limit 1", (payload.get('customer_phone','').strip(), payload['customer_name'].strip())).fetchone()
            if payload.get('orderer_member_id'):
                selected_member = conn.execute('select member_id from member where member_id=?', (int(payload['orderer_member_id']),)).fetchone()
                if selected_member: member = selected_member
            if payload.get('orderer_member_id'):
                selected_member = conn.execute('select member_id from member where member_id=?', (int(payload['orderer_member_id']),)).fetchone()
                if selected_member: member = selected_member
            if member: member_id = member['member_id']
            else:
                member_id = conn.execute('select coalesce(max(member_id),0)+1 from member').fetchone()[0]
                conn.execute("insert into member(member_id, member_no, member_category_code_id, member_group, member_name, mobile_phone, email) values (?, ?, 10, '개인', ?, ?, ?)", (member_id, f'M{member_id:06d}', payload['customer_name'].strip(), payload.get('customer_phone','').strip(), payload.get('customer_email')))
            header_id = conn.execute('select coalesce(max(order_header_id),0)+1 from order_header').fetchone()[0]; order_no=f"OR-{datetime.now():%Y%m%d}-{header_id:03d}"; now=now_text(); ordered_at=f"{payload.get('order_date') or now[:10]} 00:00:00"; first_delivery=payload.get('requested_delivery_date') or details[0].get('delivery_date') or now[:10]; delivery=f"{first_delivery} {details[0].get('delivery_time') or '00:00'}"; total=sum((int(d.get('price') or 0)-int(d.get('discount') or 0))*int(d.get('quantity') or 1) for d in details)
            conn.execute("insert into order_header(order_header_id,order_no,ordered_at,requested_delivery_at,order_step_code_id,orderer_member_id,orderer_group,orderer_name,orderer_mobile_phone,orderer_telephone,orderer_email,account_status_code_id,account_method_code_id,trade_amount,settled_amount) values (?, ?, ?, ?, 1, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)",(header_id,order_no,ordered_at,delivery,member_id,payload.get('orderer_group'),payload['customer_name'].strip(),payload.get('customer_phone','').strip(),payload.get('orderer_telephone'),payload.get('customer_email'),int(payload.get('account_status_code_id') or 20),int(payload.get('account_method_code_id') or 10),total))
            next_detail=conn.execute('select coalesce(max(order_detail_id),0)+1 from order_detail').fetchone()[0]
            for offset,d in enumerate(details):
                qty=int(d.get('quantity') or 1); price=int(d.get('price') or 0); detail_id=next_detail+offset; detail_delivery=f"{d.get('delivery_date') or first_delivery} {d.get('delivery_time') or '00:00'}"
                discount=int(d.get('discount') or 0); conn.execute("insert into order_detail(order_detail_id,order_header_id,requested_delivery_at,current_step_code_id,product_name,unit_price,unit_discount,quantity,total_discount,total_amount,zipcode,delivery_address,delivery_detail_address,recipient_group,recipient_name,recipient_mobile_phone,recipient_telephone,recipient_email,ribbon_congratulation,ribbon_sender,card_message,special_requests) values (?, ?, ?, 1, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",(detail_id,header_id,detail_delivery,str(d.get('product_name','')).strip(),price,discount,qty,discount*qty,(price-discount)*qty,d.get('zipcode'),d.get('delivery_address') or payload.get('delivery_address',''),d.get('delivery_detail_address') or '',d.get('recipient_group'),d.get('recipient_name') or '',d.get('recipient_phone') or '',d.get('recipient_telephone') or '',d.get('recipient_email') or '',d.get('ribbon_congratulation') or '',d.get('ribbon_sender') or '',d.get('message') or '',d.get('memo') or ''))
                conn.execute("insert into order_detail_step_history(order_detail_id,current_step_code_id,changed_at,change_reason) values (?,1,?,?)",(detail_id,now,'주문 등록'))
        self.send_json(201, get_order(order_no))

    def update_status(self, order_no: str) -> None:
        payload = self.read_json(); new_status = payload.get('status')
        if new_status not in STATUSES: return self.send_json(400, {'error': '허용되지 않는 상태입니다.'})
        with db() as conn:
            row = conn.execute("select h.order_header_id, h.order_step_code_id, d.order_detail_id from order_header h join order_detail d on d.order_header_id=h.order_header_id where h.order_no=? limit 1", (order_no,)).fetchone()
            if not row: return self.send_json(404, {'error': '주문을 찾을 수 없습니다.'})
            now = now_text(); step_id = {'주문접수': 1, '재고확인': 2, '구매필요': 2, '제작중': 3, '제작완료': 3, '배송준비': 4, '배송중': 4, '배송완료': 5}[new_status]
            conn.execute("update order_header set order_step_code_id=?, completed_at=case when ?='배송완료' then ? else completed_at end, updated_at=? where order_header_id=?", (step_id, new_status, now, now, row['order_header_id']))
            conn.execute("update order_detail set current_step_code_id=?, completed_at=case when ?='배송완료' then ? else completed_at end, updated_at=? where order_header_id=?", (step_id, new_status, now, now, row['order_header_id']))
            conn.execute("insert into order_detail_step_history(order_detail_id, previous_step_code_id, current_step_code_id, changed_at, change_reason) values (?, ?, ?, ?, ?)", (row['order_detail_id'], row['order_step_code_id'], step_id, now, payload.get('changed_by', 'shop')))
        self.send_json(200, get_order(order_no))


def main() -> None:
    init_db(); print(f'Project Bloom running at http://{HOST}:{PORT}'); ThreadingHTTPServer((HOST, PORT), App).serve_forever()


if __name__ == '__main__':
    main()
