import os
import re
import html
from datetime import datetime

import streamlit as st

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
    "Tất cả",
    "Kem Gelato Ý",
    "Kem Trái Cây",
    "Kem Ly Đặc Biệt",
    "Bánh Kem Lạnh",
    "Topping",
]

PRODUCTS = [
    {
        "id": 1, "name": "Kem Dâu Tây Đà Lạt", "category": "Kem Trái Cây",
        "desc": "Dâu tây tươi Đà Lạt, chua ngọt dịu nhẹ.",
        "price1": 35000, "price2": 59000, "rating": 4.9, "reviews": "2.1k",
        "image": "https://images.unsplash.com/photo-1557142046-c704a3adf364?auto=format&fit=crop&w=600&q=80",
        "badge": "Best Seller",
    },
    {
        "id": 2, "name": "Gelato Matcha Nhật Bản", "category": "Kem Gelato Ý",
        "desc": "Matcha Uji mịn béo, hậu vị thanh mát.",
        "price1": 38000, "price2": 65000, "rating": 4.8, "reviews": "1.5k",
        "image": "https://images.unsplash.com/photo-1515823662972-da6a2e4d3002?auto=format&fit=crop&w=600&q=80",
        "badge": "Yêu thích",
    },
    {
        "id": 3, "name": "Kem Bơ Sầu Riêng Đặc Biệt", "category": "Kem Ly Đặc Biệt",
        "desc": "Bơ Đắk Lắk sánh mịn quyện sầu riêng Ri6.",
        "price1": 45000, "price2": 75000, "rating": 5.0, "reviews": "3.4k",
        "image": "https://images.unsplash.com/photo-1570197788417-0e82375c9371?auto=format&fit=crop&w=600&q=80",
        "badge": "Signature",
    },
    {
        "id": 4, "name": "Chocolate Bỉ Phô Mai", "category": "Kem Gelato Ý",
        "desc": "Cacao Bỉ 70% đắng nhẹ cùng phô mai béo.",
        "price1": 39000, "price2": 67000, "rating": 4.9, "reviews": "1.8k",
        "image": "https://images.unsplash.com/photo-1563805042-7684c019e1cb?auto=format&fit=crop&w=600&q=80",
        "badge": "Hot",
    },
    {
        "id": 5, "name": "Kem Xoài Cát Hòa Lộc", "category": "Kem Trái Cây",
        "desc": "Xoài chín cây xay nhuyễn, mát lạnh sảng khoái.",
        "price1": 36000, "price2": 62000, "rating": 4.8, "reviews": "980",
        "image": "https://images.unsplash.com/photo-1501443762994-82bd5dace89a?auto=format&fit=crop&w=600&q=80",
        "badge": "Mới",
    },
    {
        "id": 6, "name": "Kem Sữa Chua Việt Quất", "category": "Kem Ly Đặc Biệt",
        "desc": "Sữa chua lên men kết hợp sốt việt quất chua thanh.",
        "price1": 37000, "price2": 64000, "rating": 4.9, "reviews": "1.2k",
        "image": "https://images.unsplash.com/photo-1488900128323-21503983a07e?auto=format&fit=crop&w=600&q=80",
        "badge": "",
    },
    {
        "id": 7, "name": "Bánh Kem Lạnh Tiramisu", "category": "Bánh Kem Lạnh",
        "desc": "Kem mascarpone mát lạnh, hương espresso dịu.",
        "price1": 49000, "price2": 89000, "rating": 4.9, "reviews": "850",
        "image": "https://images.unsplash.com/photo-1571877227200-a0d98ea607e9?auto=format&fit=crop&w=600&q=80",
        "badge": "Hot",
    },
    {
        "id": 8, "name": "Combo Topping Trái Cây", "category": "Topping",
        "desc": "Dâu tươi, việt quất, hạnh nhân rang mật ong.",
        "price1": 25000, "price2": 42000, "rating": 4.7, "reviews": "620",
        "image": "https://images.unsplash.com/photo-1497034825429-c343d7c6a68f?auto=format&fit=crop&w=600&q=80",
        "badge": "",
    },
]

PROMO_CODES = {"2ANHZAI": 0.15, "KEM29K": 0.15}
GALAXY_CHIPS = [
    "Gợi ý vị kem ít ngọt",
    "Món nào hợp giờ vàng 29K?",
    "Thêm 1 Kem Dâu Tây Đà Lạt",
    "Cách áp mã giảm 15%",
]

SUPABASE_URL_NAMES = (
    "SUPABASE_URL",
    "NEXT_PUBLIC_SUPABASE_URL",
)
SUPABASE_KEY_NAMES = (
    "SUPABASE_ANON_KEY",
    "SUPABASE_PUBLISHABLE_KEY",
    "SUPABASE_KEY",
    "NEXT_PUBLIC_SUPABASE_ANON_KEY",
    "NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY",
)


# =========================================================
# HÀM ĐỌC SECRETS & KẾT NỐI SUPABASE
# =========================================================
def _clean_val(value) -> str:
    s = str(value or "").strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in ('"', "'"):
        s = s[1:-1].strip()
    return s


def _lookup_config(name: str) -> str:
    # 1. Tìm trong biến môi trường
    val = os.getenv(name, "")
    if _clean_val(val):
        return _clean_val(val)

    env_lower = {str(k).strip().lower(): v for k, v in os.environ.items()}
    if name.lower() in env_lower and _clean_val(env_lower[name.lower()]):
        return _clean_val(env_lower[name.lower()])

    # 2. Tìm trong st.secrets (không phân biệt hoa/thường)
    try:
        if name in st.secrets and _clean_val(st.secrets[name]):
            return _clean_val(st.secrets[name])
        secret_lower = {str(k).strip().lower(): v for k, v in st.secrets.items()}
        if name.lower() in secret_lower and _clean_val(secret_lower[name.lower()]):
            return _clean_val(secret_lower[name.lower()])
    except Exception:
        pass

    return ""


def get_secret(name: str, default: str = "") -> str:
    val = _lookup_config(name)
    return val if val else default


def get_supabase_config() -> tuple[str, str, str]:
    url = ""
    for k in SUPABASE_URL_NAMES:
        val = _lookup_config(k)
        if val:
            url = val.rstrip("/")
            break

    for k in SUPABASE_KEY_NAMES:
        val = _lookup_config(k)
        if val:
            return url, val, k

    return url, "", ""


@st.cache_resource
def get_supabase_client():
    if not SUPABASE_AVAILABLE:
        return None
    url, key, _ = get_supabase_config()
    if not url or not key:
        return None
    client = create_client(url, key)
    try:
        client.postgrest.auth(key)
    except Exception:
        pass
    return client


def save_order_to_supabase(order: dict) -> tuple[bool, str]:
    sb = get_supabase_client()
    if sb is None:
        return False, "Chưa kết nối Supabase (đơn lưu tạm trên phiên này)."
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
        return False, f"Lỗi lưu Supabase: {str(e)[:220]}"


def fetch_owner_orders_from_supabase(limit: int = 100) -> tuple[list[dict], str]:
    url, key, _ = get_supabase_config()
    if not SUPABASE_AVAILABLE:
        return [], "Chưa cài thư viện supabase (thêm supabase>=2.0.0 vào requirements.txt)."
    if not url or not key:
        return [], "Chưa cấu hình SUPABASE_URL / SUPABASE_KEY (hoặc SUPABASE_ANON_KEY)."

    sb = get_supabase_client()
    if sb is None:
        return [], "Không khởi tạo được Supabase client."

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
        return [], f"Lỗi tải đơn: {str(e)[:220]}"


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


# =========================================================
# HÀM TIỆN ÍCH CỬA HÀNG & AI
# =========================================================
def format_vnd(amount):
    return f"{int(amount):,}đ".replace(",", ".")


def size_labels(category):
    if category == "Topping":
        return "Phần nhỏ", "Phần lớn"
    if category == "Bánh Kem Lạnh":
        return "1 lát", "2 lát"
    return "1 viên", "2 viên"


def gen_order_code():
    return f"ZAI-{datetime.now().strftime('%m%d-%H%M%S')}-{os.urandom(2).hex().upper()}"


def add_to_cart(product, size_choice, price):
    for item in st.session_state.cart:
        if item["id"] == product["id"] and item["size"] == size_choice:
            item["qty"] += 1
            return
    st.session_state.cart.append({
        "id": product["id"],
        "name": product["name"],
        "size": size_choice,
        "price": int(price),
        "qty": 1,
        "image": product["image"],
    })


def build_store_context():
    menu = "\n".join(
        f"- {p['name']} ({p['category']}): {format_vnd(p['price1'])} / {format_vnd(p['price2'])}"
        for p in PRODUCTS
    )
    cart = "\n".join(
        f"- {c['name']} ({c['size']}) x{c['qty']}"
        for c in st.session_state.cart
    ) or "- Trống"

    return f"""
Bạn là Galaxy AI tư vấn thân thiện của quán Cây Cà-Lem Của 2 Anh Zai.
Hãy trả lời bằng tiếng Việt, ngắn gọn, dễ hiểu, lịch sự và tự nhiên.
Chỉ tư vấn dựa trên menu và thông tin được cung cấp; không tự tạo món hoặc giá.
Mã giảm giá 15%: 2ANHZAI và KEM29K.
Chương trình giờ vàng 29K áp dụng từ 14:00 đến 17:00.

MENU:
{menu}

GIỎ HÀNG HIỆN TẠI:
{cart}
""".strip()


def ask_gemini(prompt: str, api_key: str) -> str:
    if not GENAI_AVAILABLE:
        raise RuntimeError("Chưa cài thư viện google-genai.")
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
    st.html(
        '<div class="receipt-wrap"><div class="receipt-head">'
        '<div>🧾 HÓA ĐƠN ĐIỆN TỬ · 2 ANH ZAI</div>'
        '<h3>Đặt hàng thành công!</h3>'
        f'<small>Mã đơn: <b>{html.escape(str(order.get("code", "")))}</b> · {html.escape(str(order.get("time", "")))}</small>'
        '</div><div class="receipt-box">'
        f'<div><b>Khách:</b> {html.escape(str(order.get("customer", "Khách lẻ")))}</div>'
        f'<div><b>Hình thức:</b> {html.escape(str(order.get("mode", "")))}</div>'
        f'<div><b>Địa chỉ:</b> {html.escape(str(order.get("address", "")))}</div>'
        f'<div><b>SĐT:</b> {html.escape(str(order.get("phone", "") or "Không có"))}</div>'
        '</div><div class="receipt-box"><b>Món đã đặt</b>'
        f'{"".join(rows)}</div><div class="receipt-box totals">'
        f'<div><span>Tạm tính</span><b>{format_vnd(order.get("subtotal", 0))}</b></div>'
        f'<div><span>Giảm giá ({html.escape(str(order.get("promo") or "Không"))})</span><b>-{format_vnd(order.get("discount", 0))}</b></div>'
        '<hr>'
        f'<div class="grand-total"><span>Tổng thanh toán</span><b>{format_vnd(order.get("total", 0))}</b></div>'
        '</div></div>'
    )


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
    "chat_messages": [{
        "role": "assistant",
        "content": "Xin chào! Mình là **Galaxy AI** của quán. Bạn cần hỏi vị kem hay đặt món nào?",
    }],
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v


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
.promo-strip {background:linear-gradient(90deg,#E6F7F1,#FFF3D9,#FFEAF1);border:1.5px solid #99F6E4;color:#0F766E!important;border-radius:16px;padding:10px 14px;text-align:center;font-weight:800;margin:12px 0 16px;}
.menu-card {background:#fff;border:1.5px solid #F5C7D8;border-radius:20px;padding:12px;display:flex;flex-direction:column;height:385px;margin-bottom:6px;}
.menu-img {width:100%;height:165px;object-fit:cover;border-radius:14px;}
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
# BANNER & THANH CHỨC NĂNG
# =========================================================
st.markdown("""
<div class="hero-full-banner">
  <div class="hero-glass">
    <div class="shop-name">🍦 CÂY CÀ-LEM CỦA 2 ANH ZAI</div>
    <div>Gelato trái cây tươi · Ít ngọt · Giao đá khô 15 phút · Hotline: <b>1900 6789</b></div>
  </div>
</div>
""", unsafe_allow_html=True)

cart_count = sum(item["qty"] for item in st.session_state.cart)
c_search, c_cart, c_ai, c_owner = st.columns([2.6, 1.1, 1.0, 1.2], vertical_alignment="center")
with c_search:
    search_q = st.text_input("Tìm kem", placeholder="Tìm vị kem... (Dâu, Matcha, Sầu riêng)", label_visibility="collapsed")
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
# GIỎ HÀNG KHÁCH (ĐẶT MÓN & LƯU SUPABASE)
# =========================================================
with cart_pop:
    st.markdown("#### Giỏ hàng & Đặt món")
    customer_name = st.text_input("Tên khách", placeholder="VD: Minh Anh")
    dining_mode = st.radio("Hình thức", ["Ăn tại đây", "Mang đi ship"], horizontal=True)
    ship_address = st.text_area("Địa chỉ nhận hàng *", height=75) if dining_mode == "Mang đi ship" else ""
    receiver_phone = st.text_input("Số điện thoại *", placeholder="09xxxxxxxx") if dining_mode == "Mang đi ship" else ""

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

    promo_input = st.text_input("Mã giảm giá", value=st.session_state.promo_code, placeholder="2ANHZAI / KEM29K").strip().upper()
    if st.button("Áp mã", use_container_width=True):
        st.session_state.promo_code = promo_input if promo_input in PROMO_CODES else ""
        st.rerun()

    rate = PROMO_CODES.get(st.session_state.promo_code, 0)
    discount = int(round(subtotal * rate))
    total = subtotal - discount
    st.write(f"Tổng: **{format_vnd(total)}**")

    if st.button("Xác nhận đặt hàng", type="primary", use_container_width=True, disabled=not st.session_state.cart):
        if dining_mode == "Mang đi ship" and (not ship_address.strip() or not receiver_phone.strip()):
            st.warning("Vui lòng nhập địa chỉ và số điện thoại.")
        else:
            new_order = {
                "code": gen_order_code(),
                "customer": customer_name.strip() or "Khách lẻ",
                "mode": dining_mode,
                "address": ship_address.strip() if dining_mode == "Mang đi ship" else "Tại quán",
                "phone": receiver_phone.strip(),
                "items": [dict(i) for i in st.session_state.cart],
                "subtotal": subtotal,
                "promo": st.session_state.promo_code,
                "discount": discount,
                "total": total,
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
# ĐĂNG NHẬP CHỦ QUÁN (DOANH THU + MÓN ĐÃ BÁN + LỊCH SỬ)
# =========================================================
with owner_pop:
    st.markdown("#### 🔐 Đăng nhập chủ quán")
    expected_pin = get_secret("OWNER_PIN", DEFAULT_OWNER_PIN)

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
            get_supabase_client.clear()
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
            u, k, src = get_supabase_config()
            st.caption(f"Đang dùng: `{src or 'none'}` · prefix: `{k[:14]}...` (dài {len(k)}) · url: `{u}`")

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

st.markdown('<div class="promo-strip">🍦 ĐỒNG GIÁ 29K · 14:00–17:00 · Mã <b>2ANHZAI</b> giảm 15%</div>', unsafe_allow_html=True)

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
                <img class="menu-img" src="{html.escape(p['image'])}">
                <div class="menu-meta"><span>{html.escape(p['badge'])}</span><span>⭐ {p['rating']:.1f}</span></div>
                <div class="menu-name">{html.escape(p['name'])}</div>
                <div class="menu-desc">{html.escape(p['desc'])}</div>
                <div class="menu-price">{format_vnd(p['price1'])} – {format_vnd(p['price2'])}</div>
            </div>
            """, unsafe_allow_html=True)
            chosen_size = st.radio("Quy cách", [s_lbl, l_lbl], horizontal=True, key=f"sz_{p['id']}", label_visibility="collapsed")
            price = p["price1"] if chosen_size == s_lbl else p["price2"]
            if st.button(f"Thêm · {format_vnd(price)}", key=f"add_{p['id']}", type="primary", use_container_width=True):
                add_to_cart(p, chosen_size, price)
                st.toast(f"Đã thêm {p['name']} ({chosen_size})")
                st.rerun()
