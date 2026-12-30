import os
import re
import html
import random
from datetime import datetime
from urllib.parse import quote

import streamlit as st
import streamlit.components.v1 as components

try:
    from google import genai
    from google.genai import types
    GENAI_AVAILABLE = True
except ImportError:
    genai = None
    types = None
    GENAI_AVAILABLE = False

try:
    from supabase import create_client
    SUPABASE_AVAILABLE = True
except ImportError:
    create_client = None
    SUPABASE_AVAILABLE = False


# =========================================================
# CẤU HÌNH
# =========================================================
GEMINI_MODEL = "gemini-3.5-flash-lite"
DEFAULT_OWNER_PIN = "2anhzai"  # Chủ quán có thể đổi trong Secrets: OWNER_PIN

st.set_page_config(
    page_title="Cây Cà-Lem Của 2 Anh Zai",
    page_icon="🍦",
    layout="wide",
    initial_sidebar_state="collapsed",
)

CATEGORIES = [
    "Tất cả", "Kem Gelato Ý", "Kem Trái Cây",
    "Kem Ly Đặc Biệt", "Bánh Kem Lạnh", "Topping",
]

PRODUCTS = [
    {"id": 1, "name": "Kem Dâu Tây Đà Lạt", "category": "Kem Trái Cây", "desc": "Dâu tây tươi Đà Lạt, chua ngọt dịu nhẹ.", "price1": 35000, "price2": 59000, "rating": 4.9, "reviews": "2.1k", "image": "https://images.unsplash.com/photo-1557142046-c704a3adf364?auto=format&fit=crop&w=600&q=80", "badge": "Best Seller"},
    {"id": 2, "name": "Gelato Matcha Nhật Bản", "category": "Kem Gelato Ý", "desc": "Matcha Uji mịn béo, hậu vị thanh mát.", "price1": 38000, "price2": 65000, "rating": 4.8, "reviews": "1.5k", "image": "https://images.unsplash.com/photo-1515823662972-da6a2e4d3002?auto=format&fit=crop&w=600&q=80", "badge": "Yêu thích"},
    {"id": 3, "name": "Kem Bơ Sầu Riêng Đặc Biệt", "category": "Kem Ly Đặc Biệt", "desc": "Bơ Đắk Lắk sánh mịn quyện sầu riêng Ri6.", "price1": 45000, "price2": 75000, "rating": 5.0, "reviews": "3.4k", "image": "https://images.unsplash.com/photo-1570197788417-0e82375c9371?auto=format&fit=crop&w=600&q=80", "badge": "Signature"},
    {"id": 4, "name": "Chocolate Bỉ Phô Mai", "category": "Kem Gelato Ý", "desc": "Cacao Bỉ 70% đắng nhẹ cùng phô mai béo.", "price1": 39000, "price2": 67000, "rating": 4.9, "reviews": "1.8k", "image": "https://images.unsplash.com/photo-1563805042-7684c019e1cb?auto=format&fit=crop&w=600&q=80", "badge": "Hot"},
    {"id": 5, "name": "Kem Xoài Cát Hòa Lộc", "category": "Kem Trái Cây", "desc": "Xoài chín cây xay nhuyễn, mát lạnh sảng khoái.", "price1": 36000, "price2": 62000, "rating": 4.8, "reviews": "980", "image": "https://images.unsplash.com/photo-1501443762994-82bd5dace89a?auto=format&fit=crop&w=600&q=80", "badge": "Mới"},
    {"id": 6, "name": "Kem Sữa Chua Việt Quất", "category": "Kem Ly Đặc Biệt", "desc": "Sữa chua lên men kết hợp sốt việt quất chua thanh.", "price1": 37000, "price2": 64000, "rating": 4.9, "reviews": "1.2k", "image": "https://images.unsplash.com/photo-1488900128323-21503983a07e?auto=format&fit=crop&w=600&q=80", "badge": ""},
    {"id": 7, "name": "Bánh Kem Lạnh Tiramisu", "category": "Bánh Kem Lạnh", "desc": "Kem mascarpone mát lạnh, hương espresso dịu.", "price1": 49000, "price2": 89000, "rating": 4.9, "reviews": "850", "image": "https://images.unsplash.com/photo-1571877227200-a0d98ea607e9?auto=format&fit=crop&w=600&q=80", "badge": "Hot"},
    {"id": 8, "name": "Combo Topping Trái Cây", "category": "Topping", "desc": "Dâu tươi, việt quất, hạnh nhân rang mật ong.", "price1": 25000, "price2": 42000, "rating": 4.7, "reviews": "620", "image": "https://images.unsplash.com/photo-1497034825429-c343d7c6a68f?auto=format&fit=crop&w=600&q=80", "badge": ""},
]

# Danh sách 10 vị topping để khách chọn kèm khi bấm vào sản phẩm
TOPPING_OPTIONS = [
    {"name": "Trân Châu Đường Đen", "price": 12000},
    {"name": "Trân Châu Phô Mai Tươi", "price": 15000},
    {"name": "Bánh Quy Oreo Vụn", "price": 10000},
    {"name": "Hạnh Nhân Rang Mật Ong", "price": 14000},
    {"name": "Sốt Caramel Muối Biển", "price": 12000},
    {"name": "Sốt Chocolate Bỉ", "price": 13000},
    {"name": "Dừa Khô Rang Giòn", "price": 10000},
    {"name": "Marshmallow Nướng", "price": 14000},
    {"name": "Cốm Xanh Làng Vòng", "price": 15000},
    {"name": "Thạch Dừa Non", "price": 11000},
]

# Tùy chọn đá (có thể sửa price nếu muốn tính phụ phí)
ICE_OPTIONS = [
    {"label": "Không chọn đá", "price": 0},
    {"label": "Ít đá", "price": 0},
    {"label": "Đá riêng", "price": 0},
    {"label": "Nhiều đá", "price": 0},
]

# Mã giảm giá (bao gồm mã từ vòng quay may mắn)
PROMO_CODES = {
    "2ANHZAI": 0.15,
    "KEM29K": 0.15,
    "QUAY10": 0.10,
    "QUAY20": 0.20,
    "QUAY50": 0.50,
}

# Danh sách phần quà trên Vòng quay may mắn
WHEEL_PRIZES = [
    {"label": "Giảm 10%", "code": "QUAY10", "color": "#FF6B9D", "desc": "Mã giảm 10% tổng hóa đơn: QUAY10"},
    {"label": "Topping Free", "code": "", "color": "#FFB84D", "desc": "Tặng 1 phần Topping bất kỳ tại quầy!"},
    {"label": "Giảm 20%", "code": "QUAY20", "color": "#38BDF8", "desc": "Mã giảm 20% tổng hóa đơn: QUAY20"},
    {"label": "Chúc may mắn", "code": "", "color": "#A78BFA", "desc": "Chúc bạn may mắn lần sau nhé!"},
    {"label": "Giảm 15%", "code": "2ANHZAI", "color": "#34D399", "desc": "Mã giảm 15% tổng hóa đơn: 2ANHZAI"},
    {"label": "Freeship", "code": "", "color": "#F472B6", "desc": "Miễn phí giao hàng cho đơn hôm nay!"},
    {"label": "Giảm 50%", "code": "QUAY50", "color": "#FB7185", "desc": "SIÊU GIẢI! Mã giảm 50%: QUAY50"},
    {"label": "1 Kem Dâu", "code": "", "color": "#FBBF24", "desc": "Tặng 1 viên Kem Dâu Tây Đà Lạt!"},
]

GALAXY_CHIPS = [
    "Gợi ý vị kem ít ngọt",
    "Món nào hợp giờ vàng 29K?",
    "Thêm 1 Kem Dâu Tây Đà Lạt",
    "Cách áp mã giảm 15%",
]


# =========================================================
# TIỆN ÍCH & SECRETS
# =========================================================
def get_secret(name: str, default: str = "") -> str:
    val = os.getenv(name, "").strip()
    if val:
        return val
    try:
        return str(st.secrets.get(name, default)).strip()
    except Exception:
        return default


def format_vnd(amount):
    return f"{int(amount):,}đ".replace(",", ".")


def build_vietqr_url(amount: int, order_code: str) -> str:
    """
    Tạo URL mã QR thanh toán đúng số tiền.
    - Nếu quán đã cấu hình BANK_ID & BANK_ACCOUNT trong Secrets -> tạo VietQR ngân hàng thật.
    - Nếu chưa cấu hình -> tạo mã QR động chứa đúng số tiền & mã đơn để khách quét thử ngay.
    """
    bank_id = get_secret("BANK_ID")
    account_no = get_secret("BANK_ACCOUNT")
    account_name = get_secret("BANK_NAME")
    amt = max(0, int(amount))
    if bank_id and account_no:
        params = f"amount={amt}&addInfo={quote(order_code)}"
        if account_name:
            params += f"&accountName={quote(account_name)}"
        return f"https://img.vietqr.io/image/{quote(bank_id)}-{quote(account_no)}-compact2.png?{params}"

    # Fallback QR động luôn hiển thị đúng số tiền khi chưa điền BANK_ID/BANK_ACCOUNT
    qr_payload = f"THANH TOAN 2 ANH ZAI | MA DON: {order_code} | SO TIEN: {amt} VND"
    return f"https://api.qrserver.com/v1/create-qr-code/?size=280x280&data={quote(qr_payload)}"


def is_demo_qr() -> bool:
    return not (get_secret("BANK_ID") and get_secret("BANK_ACCOUNT"))


def size_labels(category):
    if category == "Topping":
        return "Phần nhỏ", "Phần lớn"
    if category == "Bánh Kem Lạnh":
        return "1 lát", "2 lát"
    return "1 viên", "2 viên"


def gen_order_code():
    return f"ZAI-{datetime.now().strftime('%m%d-%H%M%S')}-{os.urandom(2).hex().upper()}"


def get_supabase_key() -> str:
    return (
        get_secret("SUPABASE_KEY")
        or get_secret("SUPABASE_ANON_KEY")
        or get_secret("SUPABASE_PUBLISHABLE_KEY")
    )


@st.cache_resource
def get_supabase_client():
    if not SUPABASE_AVAILABLE:
        return None

    url = get_secret("SUPABASE_URL").rstrip("/")
    key = get_supabase_key()

    if not url or not key:
        return None

    if not url.startswith(("https://", "http://")):
        raise ValueError("SUPABASE_URL không hợp lệ. Hãy nhập URL dạng https://....supabase.co")

    return create_client(url, key)


def save_order_to_supabase(order: dict) -> tuple[bool, str]:
    sb = get_supabase_client()
    if sb is None:
        return False, "Chưa nối Supabase (đơn chỉ lưu tạm trên phiên này)."
    try:
        promo_val = order.get("promo") or None
        res = sb.table("orders").insert({
            "order_code": order["code"],
            "customer_name": order["customer"],
            "dining_mode": order["mode"],
            "address": order["address"],
            "phone": order["phone"],
            "subtotal": int(order["subtotal"]),
            "promo_code": promo_val,
            "discount": int(order["discount"]),
            "total": int(order["total"]),
            "status": "pending",
        }).execute()
        if not res.data:
            return False, "Không lưu được đơn lên Supabase."

        order_id = res.data[0]["id"]
        items_payload = [
            {
                "order_id": order_id,
                "product_id": item.get("id"),
                "product_name": item["name"],
                "size_label": item["size"],
                "unit_price": int(item["price"]),
                "qty": int(item["qty"]),
                "image_url": item.get("image", ""),
            }
            for item in order.get("items", [])
        ]
        if items_payload:
            sb.table("order_items").insert(items_payload).execute()
        return True, "Đã lưu đơn vào Supabase."
    except Exception as e:
        return False, f"Lỗi lưu Supabase: {str(e)[:350]}"


def fetch_owner_orders_from_supabase(limit: int = 100) -> tuple[list[dict], str]:
    sb = get_supabase_client()
    if sb is None:
        return [], "Chưa cấu hình SUPABASE_URL / SUPABASE_KEY (hoặc SUPABASE_ANON_KEY) trong Streamlit Secrets."
    try:
        res = (
            sb.table("orders")
            .select("*, order_items(*)")
            .order("ordered_at", desc=True)
            .limit(limit)
            .execute()
        )
        formatted = []
        for r in (res.data or []):
            items = [
                {
                    "id": it.get("product_id"),
                    "name": it.get("product_name", "Sản phẩm"),
                    "size": it.get("size_label", ""),
                    "price": int(it.get("unit_price", 0)),
                    "qty": int(it.get("qty", 1)),
                    "image": it.get("image_url", ""),
                }
                for it in (r.get("order_items") or [])
            ]
            formatted.append({
                "code": r.get("order_code", ""),
                "customer": r.get("customer_name", "Khách lẻ"),
                "mode": r.get("dining_mode", ""),
                "address": r.get("address", ""),
                "phone": r.get("phone", ""),
                "items": items,
                "subtotal": int(r.get("subtotal", 0)),
                "promo": r.get("promo_code") or "",
                "discount": int(r.get("discount", 0)),
                "total": int(r.get("total", 0)),
                "status": r.get("status", "pending"),
                "time": str(r.get("ordered_at", ""))[:16].replace("T", " "),
            })
        return formatted, ""
    except Exception as e:
        return [], f"Lỗi tải đơn: {str(e)[:350]}"


def supabase_setup_message() -> str:
    if not SUPABASE_AVAILABLE:
        return "Thiếu thư viện supabase. Hãy cài requirements.txt rồi khởi động lại ứng dụng."
    if not get_secret("SUPABASE_URL"):
        return "Chưa tìm thấy SUPABASE_URL trong Streamlit Secrets."
    if not get_supabase_key():
        return "Chưa tìm thấy SUPABASE_KEY (hoặc SUPABASE_ANON_KEY) trong Streamlit Secrets."
    try:
        get_supabase_client()
    except Exception as e:
        return f"Không khởi tạo được Supabase: {str(e)[:250]}"
    return ""


def save_chat_message_supabase(session_id: str, role: str, content: str):
    sb = get_supabase_client()
    if sb is None:
        return
    try:
        sb.table("chat_messages").insert({
            "session_id": session_id,
            "role": role,
            "content": content,
        }).execute()
    except Exception:
        pass


def add_to_cart(product, size_choice, price, toppings=None, ice_option=None):
    toppings = toppings or []
    parts = [size_choice]
    if toppings:
        parts.append(", ".join(t["name"] for t in toppings))
    if ice_option and ice_option.get("label") != "Không chọn đá":
        parts.append(ice_option["label"])
    size_label = " + ".join(parts)

    for item in st.session_state.cart:
        if item["id"] == product["id"] and item["size"] == size_label:
            item["qty"] += 1
            return
    st.session_state.cart.append({
        "id": product["id"],
        "name": product["name"],
        "size": size_label,
        "price": int(price),
        "qty": 1,
        "image": product["image"],
    })


def build_store_context():
    menu = "\n".join(
        f"- {p['name']} ({p['category']}): {format_vnd(p['price1'])} / {format_vnd(p['price2'])}"
        for p in PRODUCTS
    )
    topping_list = "\n".join(f"- {t['name']}: +{format_vnd(t['price'])}" for t in TOPPING_OPTIONS)
    cart = "\n".join(f"- {c['name']} ({c['size']}) x{c['qty']}" for c in st.session_state.cart) or "- Trống"
    return f"""
Bạn là Galaxy AI của quán Cây Cà-Lem Của 2 Anh Zai. Trả lời ngắn gọn, tự nhiên, tiếng Việt.
Chỉ tư vấn dựa trên menu và thông tin dưới đây. Mã giảm 15%: 2ANHZAI, KEM29K. Giờ vàng 29K: 14:00–17:00.
MENU:
{menu}
TOPPING CHỌN THÊM:
{topping_list}
GIỎ HÀNG:
{cart}
""".strip()


def ask_gemini(prompt: str, api_key: str) -> str:
    if not GENAI_AVAILABLE:
        raise RuntimeError("Chưa cài google-genai.")
    client = genai.Client(api_key=api_key)
    contents = [
        types.Content(
            role="user" if m["role"] == "user" else "model",
            parts=[types.Part.from_text(text=m["content"])],
        )
        for m in st.session_state.chat_messages[-8:]
    ]
    contents.append(types.Content(role="user", parts=[types.Part.from_text(text=prompt)]))
    res = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=contents,
        config=types.GenerateContentConfig(
            system_instruction=build_store_context(),
            temperature=0.7,
            max_output_tokens=700,
        ),
    )
    return res.text or "Mình chưa tạo được câu trả lời."


def try_auto_add(user_text: str):
    lower = user_text.lower()
    if not any(w in lower for w in ["thêm", "đặt", "cho mình", "lấy"]):
        return None
    for product in PRODUCTS:
        name = product["name"].lower()
        keywords = [w for w in name.split() if len(w) > 3]
        if name in lower or any(w in lower for w in keywords):
            is_large = bool(re.search(r"\b(2\s*(viên|lát)|phần\s*lớn|size\s*lớn)\b", lower))
            small_label, large_label = size_labels(product["category"])
            chosen = large_label if is_large else small_label
            price = product["price2"] if is_large else product["price1"]
            add_to_cart(product, chosen, price)
            return f"Đã thêm **{product['name']}** ({chosen}) vào giỏ hàng."
    return None


def render_receipt(order):
    rows = []
    for item in order.get("items", []):
        qty = max(1, int(item.get("qty", 1)))
        unit_price = int(item.get("price", 0))
        rows.append(
            '<div class="receipt-item">'
            f'<img src="{html.escape(str(item.get("image", "")), quote=True)}" loading="lazy">'
            '<div class="receipt-item-info">'
            f'<b>{html.escape(str(item.get("name", "Sản phẩm")))}</b>'
            f'<small>{html.escape(str(item.get("size", "")))} · x{qty} · {format_vnd(unit_price)}</small>'
            '</div>'
            f'<strong>{format_vnd(unit_price * qty)}</strong>'
            '</div>'
        )

    qr_url = order.get("payment_qr", "")
    payment_method = order.get("payment_method", "Chưa chọn")
    if qr_url:
        qr_note = (
            "<small><i>(Mã QR xem trước đúng số tiền. Thêm BANK_ID & BANK_ACCOUNT vào Secrets để dùng VietQR ngân hàng thật.)</i></small>"
            if is_demo_qr()
            else "<small>Đơn hàng sẽ được quán xác nhận sau khi nhận được tiền chuyển khoản.</small>"
        )
        payment_block = (
            '<div class="receipt-box qr-payment">'
            '<h4>📲 QUÉT MÃ QR ĐỂ THANH TOÁN</h4>'
            f'<img class="payment-qr" src="{html.escape(qr_url, quote=True)}" alt="Mã QR thanh toán">'
            f'<p><b>Số tiền cần thanh toán:</b> <span style="color:#9D174D;font-size:17px;">{format_vnd(order.get("total", 0))}</span></p>'
            f'<p><b>Nội dung chuyển khoản:</b> {html.escape(str(order.get("code", "")))}</p>'
            f'{qr_note}'
            '</div>'
        )
    elif payment_method == "Tiền mặt":
        payment_block = '<div class="receipt-box"><b>Thanh toán:</b> Tiền mặt khi nhận hàng / tại quầy.</div>'
    else:
        payment_block = '<div class="receipt-box"><b>Thanh toán:</b> Chưa tạo được mã QR. Vui lòng thanh toán trực tiếp tại quán.</div>'

    st.html(
        '<div class="receipt-wrap"><div class="receipt-head">'
        '<div>🧾 HÓA ĐƠN ĐIỆN TỬ · 2 ANH ZAI</div>'
        '<h3>Đặt hàng thành công!</h3>'
        f'<small>Mã đơn: <b>{html.escape(str(order.get("code", "")))}</b> · {html.escape(str(order.get("time", "")))}</small>'
        '</div><div class="receipt-box">'
        f'<div><b>Khách:</b> {html.escape(str(order.get("customer", "Khách lẻ")))}</div>'
        f'<div><b>Hình thức:</b> {html.escape(str(order.get("mode", "")))}</div>'
        f'<div><b>Thanh toán:</b> {html.escape(str(payment_method))}</div>'
        f'<div><b>Địa chỉ:</b> {html.escape(str(order.get("address", "")))}</div>'
        f'<div><b>SĐT:</b> {html.escape(str(order.get("phone", "") or "Không có"))}</div>'
        '</div><div class="receipt-box"><b>Món đã đặt</b>'
        f'{"".join(rows)}</div><div class="receipt-box totals">'
        f'<div><span>Tạm tính</span><b>{format_vnd(order.get("subtotal", 0))}</b></div>'
        f'<div><span>Giảm giá ({html.escape(str(order.get("promo") or "Không"))})</span><b>-{format_vnd(order.get("discount", 0))}</b></div>'
        '<hr>'
        f'<div class="grand-total"><span>Tổng thanh toán</span><b>{format_vnd(order.get("total", 0))}</b></div>'
        '</div>'
        + payment_block
        + '</div>'
    )


# =========================================================
# VÒNG QUAY PHẦN THƯỞNG (TIẾNG VIỆT)
# =========================================================
def render_lucky_wheel():
    prizes_js = str([
        {"label": p["label"], "color": p["color"], "desc": p["desc"], "code": p["code"]}
        for p in WHEEL_PRIZES
    ])
    wheel_html = f"""
    <!DOCTYPE html>
    <html lang="vi">
    <head>
      <meta charset="UTF-8">
      <style>
        body {{
          font-family: system-ui, -apple-system, sans-serif;
          background: transparent;
          display: flex;
          flex-direction: column;
          align-items: center;
          margin: 0;
          padding: 10px 0 18px;
          color: #4A2530;
        }}
        .wheel-wrap {{
          position: relative;
          width: 320px;
          height: 320px;
          margin: 12px auto;
        }}
        .pointer {{
          position: absolute;
          top: -12px;
          left: 50%;
          transform: translateX(-50%);
          width: 0;
          height: 0;
          border-left: 16px solid transparent;
          border-right: 16px solid transparent;
          border-top: 28px solid #BE123C;
          z-index: 10;
          filter: drop-shadow(0 2px 4px rgba(0,0,0,0.25));
        }}
        canvas {{
          width: 320px;
          height: 320px;
          border-radius: 50%;
          border: 6px solid #fff;
          box-shadow: 0 10px 26px rgba(107, 29, 59, 0.22);
        }}
        .spin-btn {{
          background: linear-gradient(90deg, #F97316, #DB2777);
          color: #fff;
          border: none;
          padding: 12px 32px;
          font-size: 16px;
          font-weight: 800;
          border-radius: 999px;
          cursor: pointer;
          box-shadow: 0 6px 16px rgba(219, 39, 119, 0.35);
          transition: transform 0.15s ease;
        }}
        .spin-btn:hover {{ transform: scale(1.04); }}
        .spin-btn:disabled {{ opacity: 0.6; cursor: not-allowed; }}
        .result-box {{
          margin-top: 14px;
          padding: 12px 20px;
          border-radius: 16px;
          background: #FFF3F7;
          border: 2px solid #F6BBD0;
          text-align: center;
          min-height: 44px;
          max-width: 360px;
          font-weight: 700;
          font-size: 15px;
          color: #9D174D;
        }}
      </style>
    </head>
    <body>
      <div class="wheel-wrap">
        <div class="pointer"></div>
        <canvas id="wheel" width="360" height="360"></canvas>
      </div>
      <button class="spin-btn" id="spinBtn" onclick="spinWheel()">🎯 QUAY NGAY</button>
      <div class="result-box" id="resultBox">Nhấn <b>QUAY NGAY</b> để rinh quà từ 2 Anh Zai!</div>

      <script>
        const prizes = {prizes_js};
        const canvas = document.getElementById('wheel');
        const ctx = canvas.getContext('2d');
        const numSlices = prizes.length;
        const arc = (2 * Math.PI) / numSlices;
        let currentAngle = 0;
        let spinning = false;

        function drawWheel() {{
          const cx = canvas.width / 2;
          const cy = canvas.height / 2;
          const radius = cx - 4;
          ctx.clearRect(0, 0, canvas.width, canvas.height);

          for (let i = 0; i < numSlices; i++) {{
            const angle = currentAngle + i * arc;
            ctx.beginPath();
            ctx.fillStyle = prizes[i].color;
            ctx.moveTo(cx, cy);
            ctx.arc(cx, cy, radius, angle, angle + arc);
            ctx.closePath();
            ctx.fill();
            ctx.lineWidth = 2;
            ctx.strokeStyle = '#ffffff';
            ctx.stroke();

            ctx.save();
            ctx.translate(cx, cy);
            ctx.rotate(angle + arc / 2);
            ctx.textAlign = 'right';
            ctx.fillStyle = '#ffffff';
            ctx.font = 'bold 16px system-ui, sans-serif';
            ctx.shadowColor = 'rgba(0,0,0,0.35)';
            ctx.shadowBlur = 3;
            ctx.fillText(prizes[i].label, radius - 18, 6);
            ctx.restore();
          }}

          // Tâm vòng quay
          ctx.beginPath();
          ctx.arc(cx, cy, 26, 0, 2 * Math.PI);
          ctx.fillStyle = '#ffffff';
          ctx.fill();
          ctx.lineWidth = 4;
          ctx.strokeStyle = '#DB2777';
          ctx.stroke();

          ctx.fillStyle = '#6B1D3B';
          ctx.font = 'bold 13px system-ui, sans-serif';
          ctx.textAlign = 'center';
          ctx.fillText('2AZ', cx, cy + 5);
        }}

        function spinWheel() {{
          if (spinning) return;
          spinning = true;
          document.getElementById('spinBtn').disabled = true;
          document.getElementById('resultBox').innerHTML = '🎡 Đang quay... hồi hộp quá!';

          const spinDuration = 3800;
          const startAngle = currentAngle;
          const extraTurns = (5 + Math.random() * 4) * 2 * Math.PI;
          const startTime = performance.now();

          function animate(now) {{
            const elapsed = now - startTime;
            const progress = Math.min(elapsed / spinDuration, 1);
            const easeOut = 1 - Math.pow(1 - progress, 3);
            currentAngle = startAngle + extraTurns * easeOut;
            drawWheel();

            if (progress < 1) {{
              requestAnimationFrame(animate);
            }} else {{
              spinning = false;
              document.getElementById('spinBtn').disabled = false;
              const normalized = (currentAngle % (2 * Math.PI) + 2 * Math.PI) % (2 * Math.PI);
              // Kim chỉ ở góc trên (-pi/2)
              const pointerAngle = (1.5 * Math.PI - normalized + 2 * Math.PI) % (2 * Math.PI);
              const winningIndex = Math.floor(pointerAngle / arc) % numSlices;
              const prize = prizes[winningIndex];
              document.getElementById('resultBox').innerHTML =
                `🎉 Chúc mừng! Bạn trúng: <b>${{prize.label}}</b><br><span style="font-size:13px;color:#4A2530;">${{prize.desc}}</span>`;
            }}
          }}
          requestAnimationFrame(animate);
        }}

        drawWheel();
      </script>
    </body>
    </html>
    """
    components.html(wheel_html, height=455)


@st.dialog("🎡 Vòng Quay Phần Thưởng 2 Anh Zai", width="medium")
def show_wheel_dialog():
    st.caption("Quay mỗi ngày để nhận mã giảm giá, topping miễn phí hoặc kem dâu tặng kèm!")
    render_lucky_wheel()
    st.divider()
    st.markdown("**Áp nhanh mã giảm giá từ vòng quay:**")
    q_cols = st.columns(4)
    for idx, (label, code) in enumerate([("Giảm 10%", "QUAY10"), ("Giảm 15%", "2ANHZAI"), ("Giảm 20%", "QUAY20"), ("Giảm 50%", "QUAY50")]):
        if q_cols[idx].button(f"{label}\n({code})", key=f"apply_wheel_{code}", use_container_width=True):
            st.session_state.promo_code = code
            st.toast(f"Đã áp mã {code} vào giỏ hàng!")
            st.rerun()


# =========================================================
# HỘP THOẠI CHI TIẾT SẢN PHẨM, CHỌN TOPPING & ĐÁ
# =========================================================
@st.dialog("Chi tiết sản phẩm & Chọn topping", width="large")
def show_product_detail(product):
    col_img, col_info = st.columns([1.05, 1.25], gap="large")
    with col_img:
        st.image(product["image"], use_container_width=True)
        meta_parts = [f"⭐ {product['rating']:.1f} ({product['reviews']} đánh giá)"]
        if product.get("badge"):
            meta_parts.insert(0, f"🏷️ {product['badge']}")
        st.caption(" · ".join(meta_parts))

    with col_info:
        st.markdown(f"### {product['name']}")
        st.caption(f"Danh mục: {product['category']}")
        st.write(product["desc"])

        s_lbl, l_lbl = size_labels(product["category"])
        chosen_size = st.radio(
            "Chọn quy cách",
            [s_lbl, l_lbl],
            horizontal=True,
            key=f"dlg_sz_{product['id']}",
        )
        base_price = product["price1"] if chosen_size == s_lbl else product["price2"]

        selected_toppings = []
        topping_total = 0
        if product["category"] != "Topping":
            st.markdown("**Chọn thêm topping (tùy chọn)**")
            t_col1, t_col2 = st.columns(2)
            for idx, top in enumerate(TOPPING_OPTIONS):
                target_col = t_col1 if idx % 2 == 0 else t_col2
                checked = target_col.checkbox(
                    f"{top['name']} (+{format_vnd(top['price'])})",
                    key=f"dlg_top_{product['id']}_{idx}",
                )
                if checked:
                    selected_toppings.append(top)
                    topping_total += top["price"]

        # Mục riêng ở dưới: Cho thêm đá
        ice_choice = None
        ice_total = 0
        if product["category"] != "Topping":
            st.markdown("**Cho thêm đá (tùy chọn)**")
            ice_labels = [
                opt["label"] if opt["price"] == 0 else f"{opt['label']} (+{format_vnd(opt['price'])})"
                for opt in ICE_OPTIONS
            ]
            chosen_ice_label = st.radio(
                "Tùy chọn đá",
                ice_labels,
                horizontal=True,
                key=f"dlg_ice_{product['id']}",
                label_visibility="collapsed",
            )
            chosen_idx = ice_labels.index(chosen_ice_label)
            ice_choice = ICE_OPTIONS[chosen_idx]
            ice_total = ice_choice["price"]

        final_price = base_price + topping_total + ice_total
        st.divider()
        st.markdown(f"#### Tổng tạm tính: **{format_vnd(final_price)}**")
        summary_bits = []
        if selected_toppings:
            summary_bits.append("Topping: " + ", ".join(t["name"] for t in selected_toppings))
        if ice_choice and ice_choice["label"] != "Không chọn đá":
            summary_bits.append("Đá: " + ice_choice["label"])
        if summary_bits:
            st.caption(" · ".join(summary_bits))

        if st.button(
            f"🛒 Thêm vào giỏ hàng · {format_vnd(final_price)}",
            type="primary",
            use_container_width=True,
            key=f"dlg_add_{product['id']}",
        ):
            add_to_cart(product, chosen_size, final_price, selected_toppings, ice_choice)
            st.toast(f"Đã thêm {product['name']} vào giỏ hàng!")
            st.session_state.selected_product_id = None
            st.rerun()


# =========================================================
# SESSION STATE
# =========================================================
defaults = {
    "session_id": os.urandom(6).hex(),
    "active_category": "Tất cả",
    "cart": [],
    "promo_code": "",
    "latest_receipt": None,
    "chat_open": False,
    "owner_authed": False,
    "owner_orders": [],
    "owner_error": "",
    "selected_product_id": None,
    "chat_messages": [{
        "role": "assistant",
        "content": "Xin chào! Mình là **Galaxy AI** của quán. Bạn cần hỏi vị kem hay đặt món nào?",
    }],
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

# Hỗ trợ mở popup khi người dùng nhấn trực tiếp vào thẻ <a> bọc hình ảnh sản phẩm
qp_prod = st.query_params.get("product")
if qp_prod is not None:
    try:
        pid = int(qp_prod)
        if any(p["id"] == pid for p in PRODUCTS):
            st.session_state.selected_product_id = pid
    except ValueError:
        pass
    st.query_params.clear()


# =========================================================
# CSS (KHÔNG DÙNG FIXED ĐÈ Ô NHẬP CHAT)
# =========================================================
st.markdown("""
<style>
[data-testid="stSidebar"], [data-testid="collapsedControl"] {display:none !important;}
.stApp, [data-testid="stHeader"] {
    background: linear-gradient(180deg,#FFF3F7 0%,#FFFBF4 52%,#ECF9F3 100%) !important;
}
.stApp {color:#4A2530 !important;}
.hero-full-banner {
    width:100%; min-height:280px; border-radius:26px; overflow:hidden;
    display:flex; align-items:center; justify-content:center; text-align:center;
    padding:28px 18px; margin-bottom:14px; border:2px solid #F6BBD0;
    background-image:linear-gradient(180deg,rgba(255,241,246,.72),rgba(232,250,242,.72)),
    url("https://images.unsplash.com/photo-1501443762994-82bd5dace89a?auto=format&fit=crop&w=1600&q=85");
    background-size:cover; background-position:center;
}
.hero-glass {
    max-width:760px; background:rgba(255,253,250,.86); backdrop-filter:blur(10px);
    border:2px solid #fff; border-radius:22px; padding:20px 26px;
}
.shop-name {font-size:clamp(1.6rem,4vw,2.4rem);font-weight:900;color:#6B1D3B!important;margin:0 0 6px;}
.hero-subtitle {overflow:hidden;white-space:nowrap;max-width:100%;color:#7D4E5D;font-weight:650;padding:5px 0;}
.hero-subtitle span {display:inline-block;padding-left:100%;animation:hero-marquee 18s linear infinite;}
.hero-subtitle:hover span {animation-play-state:paused;}
@keyframes hero-marquee {0% {transform:translateX(0);} 100% {transform:translateX(-100%);}}
.payment-qr {display:block;width:min(100%,260px);height:auto;margin:10px auto;border-radius:12px;border:2px solid #F3B5CD;padding:4px;background:#fff;}
.qr-payment {text-align:center;background:#FFF8FC;border:1.5px solid #F3B5CD;}
.qr-payment h4 {color:#9D174D;margin:2px 0 8px;}
.qr-payment p {margin:4px 0;}
.promo-strip {background:linear-gradient(90deg,#E6F7F1,#FFF3D9,#FFEAF1);border:1.5px solid #99F6E4;color:#0F766E!important;border-radius:16px;padding:10px 14px;text-align:center;font-weight:800;margin:12px 0 16px;}
.menu-card {background:#fff;border:1.5px solid #F5C7D8;border-radius:20px;padding:12px;display:flex;flex-direction:column;height:385px;margin-bottom:6px;transition:transform .15s ease,box-shadow .15s ease;}
.menu-card:hover {transform:translateY(-2px);box-shadow:0 8px 20px rgba(107,29,59,.10);}
.menu-img-link {display:block;position:relative;border-radius:14px;overflow:hidden;text-decoration:none;}
.menu-img {width:100%;height:165px;object-fit:cover;border-radius:14px;display:block;cursor:pointer;}
.menu-img-hint {position:absolute;bottom:8px;right:8px;background:rgba(107,29,59,.82);color:#fff!important;font-size:11px;font-weight:700;padding:3px 8px;border-radius:999px;}
.menu-meta {display:flex;justify-content:space-between;margin-top:8px;font-size:12px;font-weight:700;}
.menu-name {font-size:15.5px;font-weight:800;color:#6B1D3B!important;margin-top:4px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}
.menu-desc {font-size:12.5px;color:#7D4E5D!important;min-height:34px;margin-top:3px;}
.menu-price {margin-top:auto;font-size:17px;font-weight:900;color:#0F766E!important;}
.galaxy-box {
    background: linear-gradient(145deg,#FFFFFF,#F5F0FF);
    border: 2px solid #C084FC; border-radius: 22px;
    padding: 16px 18px; margin: 12px 0 16px;
}
.galaxy-badge {
    display:inline-block;
    background: linear-gradient(90deg,#6D28D9,#DB2777,#0D9488);
    color:#fff!important; font-weight:800; font-size:12px;
    padding:5px 12px; border-radius:999px;
}
.receipt-wrap {max-width:460px;margin:14px auto 22px;background:#FFF9F5;border:2px solid #FDBA74;border-radius:28px;padding:16px;}
.receipt-head {background:linear-gradient(90deg,#F97316,#DB2777);border-radius:18px;padding:14px 16px;margin-bottom:12px;color:#fff!important;}
.receipt-head * {color:#fff!important;}
.receipt-box {background:#fff;border:1px solid #FED7AA;border-radius:16px;padding:12px 14px;margin-bottom:10px;font-size:13px;}
.receipt-item {display:flex;gap:10px;align-items:center;padding:8px 0;border-bottom:1px dashed #F3E8E2;}
.receipt-item img {width:52px;height:52px;object-fit:cover;border-radius:10px;}
.receipt-item-info {flex:1;display:flex;flex-direction:column;}
.totals > div {display:flex;justify-content:space-between;}
.grand-total {font-size:16px;font-weight:900;color:#9D174D!important;}
</style>
""", unsafe_allow_html=True)


# =========================================================
# BANNER & THANH CHỨC NĂNG (KHÁCH CHỈ CẦN ĐẶT MÓN)
# =========================================================
st.markdown("""
<div class="hero-full-banner">
  <div class="hero-glass">
    <div class="shop-name">🍦 CÂY CÀ-LEM CỦA 2 ANH ZAI</div>
    <div class="hero-subtitle"><span>Gelato trái cây tươi · Ít ngọt · Giao đá khô 15 phút · Hotline: 1900 6789 · Ngọt lành mỗi ngày cùng 2 Anh Zai 🍦</span></div>
  </div>
</div>
""", unsafe_allow_html=True)

cart_count = sum(item["qty"] for item in st.session_state.cart)
c_search, c_wheel, c_cart, c_ai, c_owner = st.columns([2.2, 1.0, 1.05, 0.95, 1.15], vertical_alignment="center")
with c_search:
    search_q = st.text_input("Tìm kem", placeholder="Tìm vị kem... (Dâu, Matcha, Sầu riêng)", label_visibility="collapsed")
with c_wheel:
    if st.button("🎡 Vòng quay", use_container_width=True, type="secondary"):
        show_wheel_dialog()
with c_cart:
    cart_pop = st.popover(f"🛒 Giỏ hàng ({cart_count})", use_container_width=True)
with c_ai:
    ai_label = "✖ Đóng AI" if st.session_state.chat_open else "✦ Galaxy AI"
    if st.button(ai_label, use_container_width=True):
        st.session_state.chat_open = not st.session_state.chat_open
        st.rerun()
with c_owner:
    owner_label = "📊 Quản lý (Đã mở)" if st.session_state.owner_authed else "🔐 Chủ quán"
    owner_pop = st.popover(owner_label, use_container_width=True)


# =========================================================
# GIỎ HÀNG KHÁCH (ĐẶT MÓN, HIỆN QR ĐÚNG SỐ TIỀN & LƯU SUPABASE)
# =========================================================
with cart_pop:
    st.markdown("#### Giỏ hàng & Đặt món")
    customer_name = st.text_input("Tên khách", placeholder="VD: Minh Anh")
    dining_mode = st.radio("Hình thức", ["Ăn tại đây", "Mang đi ship"], horizontal=True)
    ship_address = st.text_area("Địa chỉ nhận hàng *", height=75) if dining_mode == "Mang đi ship" else ""
    receiver_phone = st.text_input("Số điện thoại *", placeholder="09xxxxxxxx") if dining_mode == "Mang đi ship" else ""
    payment_method = st.radio(
        "Phương thức thanh toán",
        ["Thanh toán bằng thẻ / QR", "Tiền mặt"],
        horizontal=True,
        key="payment_method_choice",
    )

    subtotal = 0
    for idx, item in enumerate(list(st.session_state.cart)):
        line_total = item["price"] * item["qty"]
        subtotal += line_total
        c1, c2, c3, c4 = st.columns([3.4, 0.7, 0.7, 0.7])
        c1.write(f"**{item['name']}** ({item['size']})")
        c1.caption(format_vnd(line_total))
        if c2.button("−", key=f"m_{idx}"):
            if item["qty"] > 1:
                st.session_state.cart[idx]["qty"] -= 1
            else:
                st.session_state.cart.pop(idx)
            st.rerun()
        c3.write(str(item["qty"]))
        if c4.button("+", key=f"p_{idx}"):
            st.session_state.cart[idx]["qty"] += 1
            st.rerun()

    promo_input = st.text_input("Mã giảm giá", value=st.session_state.promo_code, placeholder="2ANHZAI / KEM29K / QUAY10").strip().upper()
    if st.button("Áp mã", use_container_width=True):
        st.session_state.promo_code = promo_input if promo_input in PROMO_CODES else ""
        st.rerun()

    rate = PROMO_CODES.get(st.session_state.promo_code, 0)
    discount = int(round(subtotal * rate))
    total = subtotal - discount
    st.write(f"Tổng thanh toán: **{format_vnd(total)}**")

    # Khi khách chọn "Thanh toán bằng thẻ / QR" và giỏ hàng có món -> hiện ngay mã QR đúng số tiền
    if payment_method == "Thanh toán bằng thẻ / QR" and total > 0:
        preview_qr_url = build_vietqr_url(total, "TAM-TINH-2ANHZAI")
        st.markdown(
            f"""
            <div class="qr-payment" style="padding:10px;border-radius:14px;margin:8px 0;">
              <h4 style="font-size:14px;margin:0 0 6px;">📲 Quét mã QR thanh toán ({format_vnd(total)})</h4>
              <img class="payment-qr" src="{html.escape(preview_qr_url, quote=True)}" style="width:190px;margin:6px auto;">
              <div style="font-size:12px;color:#6B1D3B;">Số tiền trên mã QR: <b>{format_vnd(total)}</b></div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if is_demo_qr():
            st.caption("ℹ️ Đang hiển thị QR xem trước đúng số tiền. Thêm BANK_ID & BANK_ACCOUNT vào Secrets để dùng QR ngân hàng thật.")

    if st.button("Xác nhận đặt hàng", type="primary", use_container_width=True, disabled=not st.session_state.cart):
        if dining_mode == "Mang đi ship" and (not ship_address.strip() or not receiver_phone.strip()):
            st.warning("Vui lòng nhập địa chỉ và số điện thoại.")
        else:
            order_code = gen_order_code()
            new_order = {
                "code": order_code,
                "customer": customer_name.strip() or "Khách lẻ",
                "mode": dining_mode,
                "address": ship_address.strip() if dining_mode == "Mang đi ship" else "Tại quán",
                "phone": receiver_phone.strip(),
                "items": [dict(i) for i in st.session_state.cart],
                "subtotal": subtotal,
                "promo": st.session_state.promo_code,
                "discount": discount,
                "total": total,
                "payment_method": payment_method,
                "payment_qr": build_vietqr_url(total, order_code) if payment_method == "Thanh toán bằng thẻ / QR" else "",
                "time": datetime.now().strftime("%d/%m/%Y %H:%M"),
            }
            ok, msg = save_order_to_supabase(new_order)
            st.session_state.latest_receipt = new_order
            st.session_state.cart = []
            st.session_state.promo_code = ""
            st.toast(msg)
            if st.session_state.owner_authed and ok:
                st.session_state.owner_orders, _ = fetch_owner_orders_from_supabase()
            st.rerun()


# =========================================================
# ĐĂNG NHẬP CHỦ QUÁN (DOANH THU + LỊCH SỬ + MÓN ĐÃ BÁN)
# =========================================================
with owner_pop:
    st.markdown("#### 🔐 Đăng nhập chủ quán")
    expected_pin = get_secret("OWNER_PIN", DEFAULT_OWNER_PIN)
    setup_msg = supabase_setup_message()
    if setup_msg:
        st.warning(setup_msg)

    if not st.session_state.owner_authed:
        st.caption("Khách hàng không cần đăng nhập. Chỉ chủ quán mới xem được doanh thu & lịch sử.")
        pin_input = st.text_input("Mã PIN chủ quán", type="password", placeholder="Mặc định: 2anhzai", key="owner_pin_input")
        if st.button("Đăng nhập", type="primary", use_container_width=True):
            if pin_input == expected_pin:
                st.session_state.owner_authed = True
                orders, err = fetch_owner_orders_from_supabase()
                st.session_state.owner_orders = orders
                st.session_state.owner_error = err
                st.rerun()
            else:
                st.error("Sai mã PIN.")
    else:
        col_r, col_l = st.columns(2)
        if col_r.button("Tải lại", use_container_width=True):
            orders, err = fetch_owner_orders_from_supabase()
            st.session_state.owner_orders = orders
            st.session_state.owner_error = err
            st.rerun()
        if col_l.button("Đăng xuất", use_container_width=True):
            st.session_state.owner_authed = False
            st.session_state.owner_orders = []
            st.rerun()

        if st.session_state.owner_error:
            st.warning(st.session_state.owner_error)

        orders = st.session_state.owner_orders
        total_revenue = sum(o["total"] for o in orders)
        st.metric("Tổng doanh thu", format_vnd(total_revenue))
        st.metric("Số đơn hàng", len(orders))

        dish_counts = {}
        for o in orders:
            for it in o.get("items", []):
                dish_counts[it["name"]] = dish_counts.get(it["name"], 0) + int(it.get("qty", 1))
        if dish_counts:
            st.markdown("**Món ăn đã bán**")
            for name, qty in sorted(dish_counts.items(), key=lambda x: x[1], reverse=True):
                st.caption(f"• {name}: {qty} phần")

        st.markdown("**Đơn gần đây**")
        for idx, o in enumerate(orders[:20]):
            st.write(f"**{o['code']}** · {o['customer']} · {format_vnd(o['total'])}")
            st.caption(f"{o['mode']} · {o['phone'] or 'Không SĐT'} · {o['time']}")
            if st.button("Xem hóa đơn", key=f"own_rec_{idx}", use_container_width=True):
                st.session_state.latest_receipt = o
                st.rerun()


# =========================================================
# CHATBOX GALAXY AI (KHÔNG BỊ CHE, GÕ TRỰC TIẾP ĐƯỢC)
# =========================================================
def handle_ai_prompt(user_prompt: str):
    st.session_state.chat_messages.append({"role": "user", "content": user_prompt})
    save_chat_message_supabase(st.session_state.session_id, "user", user_prompt)
    auto_msg = try_auto_add(user_prompt)
    api_key = get_secret("GEMINI_API_KEY")
    if not api_key:
        reply = "Chưa có `GEMINI_API_KEY` trong Secrets."
    else:
        try:
            ai_reply = ask_gemini(user_prompt, api_key)
            reply = (auto_msg + "\n\n" if auto_msg else "") + ai_reply
        except Exception as e:
            reply = f"Lỗi AI: `{str(e)[:200]}`"
    st.session_state.chat_messages.append({"role": "assistant", "content": reply})
    save_chat_message_supabase(st.session_state.session_id, "assistant", reply)

if st.session_state.chat_open:
    st.markdown('<div class="galaxy-box"><span class="galaxy-badge">✦ Galaxy AI · Tư vấn & Đặt món</span></div>', unsafe_allow_html=True)
    chip_cols = st.columns(len(GALAXY_CHIPS))
    for i, chip in enumerate(GALAXY_CHIPS):
        if chip_cols[i].button(chip, key=f"chip_{i}", use_container_width=True):
            handle_ai_prompt(chip)
            st.rerun()

    for m in st.session_state.chat_messages[-6:]:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])

    with st.form("galaxy_ai_form", clear_on_submit=True):
        f_col1, f_col2 = st.columns([5, 1])
        q_text = f_col1.text_input("Câu hỏi cho AI", placeholder="Nhập câu hỏi... VD: Gợi ý kem ít ngọt hoặc thêm 1 Kem Dâu", label_visibility="collapsed")
        submitted = f_col2.form_submit_button("Gửi", use_container_width=True)
        if submitted and q_text.strip():
            handle_ai_prompt(q_text.strip())
            st.rerun()


# =========================================================
# HÓA ĐƠN & MENU
# =========================================================
if st.session_state.latest_receipt:
    render_receipt(st.session_state.latest_receipt)
    if st.button("Đóng hóa đơn"):
        st.session_state.latest_receipt = None
        st.rerun()

st.markdown('<div class="promo-strip">🍦 ĐỒNG GIÁ 29K · 14:00–17:00 · Mã <b>2ANHZAI</b> giảm 15% · Nhấn <b>🎡 Vòng quay</b> để rinh quà miễn phí!</div>', unsafe_allow_html=True)

cat_cols = st.columns(len(CATEGORIES))
for i, cat in enumerate(CATEGORIES):
    if cat_cols[i].button(cat, key=f"cat_{i}", type="primary" if st.session_state.active_category == cat else "secondary", use_container_width=True):
        st.session_state.active_category = cat
        st.rerun()

q = search_q.strip().lower()
filtered = [
    p for p in PRODUCTS
    if (st.session_state.active_category == "Tất cả" or p["category"] == st.session_state.active_category)
    and (not q or q in p["name"].lower() or q in p["desc"].lower() or q in p["category"].lower())
]

for start in range(0, len(filtered), 4):
    cols = st.columns(4)
    for i, p in enumerate(filtered[start:start + 4]):
        with cols[i]:
            s_lbl, l_lbl = size_labels(p["category"])
            st.markdown(f"""
            <div class="menu-card">
                <a class="menu-img-link" href="?product={p['id']}" target="_self" title="Nhấn để xem mô tả, chọn topping & đá">
                    <img class="menu-img" src="{html.escape(p['image'])}">
                    <span class="menu-img-hint">🔍 Xem & chọn topping</span>
                </a>
                <div class="menu-meta"><span>{html.escape(p['badge'])}</span><span>⭐ {p['rating']:.1f}</span></div>
                <div class="menu-name">{html.escape(p['name'])}</div>
                <div class="menu-desc">{html.escape(p['desc'])}</div>
                <div class="menu-price">{format_vnd(p['price1'])} – {format_vnd(p['price2'])}</div>
            </div>
            """, unsafe_allow_html=True)
            chosen_size = st.radio("Quy cách", [s_lbl, l_lbl], horizontal=True, key=f"sz_{p['id']}", label_visibility="collapsed")
            price = p["price1"] if chosen_size == s_lbl else p["price2"]
            b1, b2 = st.columns([1.2, 1.0])
            if b1.button(f"Thêm · {format_vnd(price)}", key=f"add_{p['id']}", type="primary", use_container_width=True):
                add_to_cart(p, chosen_size, price)
                st.toast(f"Đã thêm {p['name']} ({chosen_size})")
                st.rerun()
            if b2.button("Topping", key=f"det_{p['id']}", use_container_width=True):
                st.session_state.selected_product_id = p["id"]
                st.rerun()

# Mở popup chi tiết sản phẩm nếu khách vừa nhấn vào hình hoặc nút Topping
if st.session_state.selected_product_id is not None:
    target_product = next((p for p in PRODUCTS if p["id"] == st.session_state.selected_product_id), None)
    if target_product:
        show_product_detail(target_product)
