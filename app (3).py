import os
import re
import html
import time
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


# =========================================================
# CẤU HÌNH
# =========================================================
GEMINI_MODEL = "gemini-3.5-flash-lite"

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


# =========================================================
# HÀM TIỆN ÍCH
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


def get_gemini_api_key():
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if key:
        return key
    try:
        return str(st.secrets.get("GEMINI_API_KEY", "")).strip()
    except Exception:
        return ""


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
Bạn là nhân viên tư vấn thân thiện của quán Cây Cà-Lem Của 2 Anh Zai.
Hãy trả lời bằng tiếng Việt, ngắn gọn, dễ hiểu, lịch sự và tự nhiên.
Chỉ tư vấn dựa trên menu và thông tin được cung cấp; không tự tạo món hoặc giá.
Nếu khách muốn đặt món, hướng dẫn họ chọn quy cách và bấm nút Thêm vào giỏ,
hoặc có thể nhận diện yêu cầu thêm món đơn giản trong ứng dụng.
Mã giảm giá 15%: 2ANHZAI và KEM29K.
Chương trình giờ vàng 29K áp dụng từ 14:00 đến 17:00; khách nên xác nhận món áp dụng tại quán.
MENU:
{menu}

GIỎ HÀNG HIỆN TẠI:
{cart}
""".strip()


def ask_gemini(prompt, api_key):
    if not GENAI_AVAILABLE:
        raise RuntimeError("Chưa cài thư viện google-genai. Hãy chạy pip install -r requirements.txt.")
    client = genai.Client(api_key=api_key)

    contents = []
    for message in st.session_state.chat_messages[-8:]:
        role = "user" if message["role"] == "user" else "model"
        contents.append(
            types.Content(
                role=role,
                parts=[types.Part.from_text(text=message["content"])],
            )
        )
    contents.append(
        types.Content(role="user", parts=[types.Part.from_text(text=prompt)])
    )

    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=contents,
        config=types.GenerateContentConfig(
            system_instruction=build_store_context(),
            temperature=0.7,
            max_output_tokens=700,
        ),
    )
    return response.text or "Mình chưa tạo được câu trả lời. Bạn thử hỏi lại nhé!"


def try_auto_add(user_text):
    lower = user_text.lower()
    if not any(word in lower for word in ["thêm", "đặt", "cho mình", "lấy"]):
        return None

    for product in PRODUCTS:
        name = product["name"].lower()
        keywords = [word for word in name.split() if len(word) > 3]
        if name in lower or any(word in lower for word in keywords):
            is_large = bool(re.search(r"\b(2\s*(viên|lát)|phần\s*lớn|size\s*lớn)\b", lower))
            small_label, large_label = size_labels(product["category"])
            chosen = large_label if is_large else small_label
            price = product["price2"] if is_large else product["price1"]
            add_to_cart(product, chosen, price)
            return f"Đã thêm **{product['name']}** ({chosen}) vào giỏ hàng."
    return None


def render_receipt(order):
    """Hiển thị hóa đơn bằng HTML trực tiếp, không qua Markdown parser.

    Trước đây dùng st.markdown() với HTML thụt lề nhiều dòng nên Streamlit
    có thể hiểu nội dung là code block và in nguyên thẻ <div> ra hóa đơn.
    st.html() render HTML trực tiếp, khắc phục lỗi đó.
    """
    rows = []
    for item in order.get("items", []):
        qty = max(1, int(item.get("qty", 1)))
        unit_price = int(item.get("price", 0))
        line_total = unit_price * qty
        image_url = html.escape(str(item.get("image", "")), quote=True)
        item_name = html.escape(str(item.get("name", "Sản phẩm")))
        item_size = html.escape(str(item.get("size", "Không xác định")))
        rows.append(
            '<div class="receipt-item">'
            f'<img src="{image_url}" alt="{item_name}" loading="lazy">'
            '<div class="receipt-item-info">'
            f'<b>{item_name}</b>'
            f'<small>Quy cách: {item_size}</small>'
            f'<small>Số lượng: x{qty}</small>'
            f'<small>Đơn giá: {format_vnd(unit_price)}</small>'
            '</div>'
            f'<strong>{format_vnd(line_total)}</strong>'
            '</div>'
        )

    code = html.escape(str(order.get("code", "")))
    order_time = html.escape(str(order.get("time", "")))
    customer = html.escape(str(order.get("customer", "Khách lẻ")))
    mode = html.escape(str(order.get("mode", "Ăn tại đây")))
    address = html.escape(str(order.get("address", "Tại quán")))
    phone = html.escape(str(order.get("phone", "Không có") or "Không có"))
    promo = html.escape(str(order.get("promo") or "Không"))

    receipt_html = (
        '<div class="receipt-wrap">'
        '<div class="receipt-head">'
        '<div>🧾 HÓA ĐƠN ĐIỆN TỬ · 2 ANH ZAI EXPRESS</div>'
        '<h3>Đặt hàng thành công!</h3>'
        f'<small>Mã đơn: <b>{code}</b> · {order_time}</small>'
        '</div>'
        '<div class="receipt-box">'
        f'<div><b>Khách hàng:</b> {customer}</div>'
        f'<div><b>Hình thức:</b> {mode}</div>'
        f'<div><b>Địa chỉ nhận hàng:</b> {address}</div>'
        f'<div><b>Số điện thoại:</b> {phone}</div>'
        '</div>'
        '<div class="receipt-box">'
        '<b>Sản phẩm đã đặt</b>'
        f'{"".join(rows) if rows else "<p>Không có sản phẩm trong đơn.</p>"}'
        '</div>'
        '<div class="receipt-box totals">'
        f'<div><span>Tạm tính</span><b>{format_vnd(order.get("subtotal", 0))}</b></div>'
        f'<div><span>Giảm giá ({promo})</span><b>-{format_vnd(order.get("discount", 0))}</b></div>'
        '<hr>'
        f'<div class="grand-total"><span>Tổng thanh toán</span><b>{format_vnd(order.get("total", 0))}</b></div>'
        '</div>'
        '</div>'
    )
    st.html(receipt_html)


# =========================================================
# SESSION STATE
# =========================================================
defaults = {
    "active_category": "Tất cả",
    "cart": [],
    "promo_code": "",
    "orders": [],
    "draft_order_code": gen_order_code(),
    "latest_receipt": None,
    "chat_open": False,
    "chat_messages": [{
        "role": "assistant",
        "content": "Chào bạn! Mình là chatbot AI của **Cây Cà-Lem Của 2 Anh Zai** 🍦. Bạn muốn tìm vị kem nào hôm nay?",
    }],
}
for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# =========================================================
# GIAO DIỆN CSS
# =========================================================
st.markdown("""
<style>
[data-testid="stSidebar"], [data-testid="collapsedControl"] {display:none !important;}
.stApp, [data-testid="stHeader"] {
    background: linear-gradient(180deg,#FFF3F7 0%,#FFFBF4 52%,#ECF9F3 100%) !important;
}
.stApp { color:#4A2530 !important; }
.stApp p, .stApp label, .stApp [data-testid="stMarkdownContainer"],
.stApp [data-testid="stWidgetLabel"] { color:#4A2530; }
/* Không áp màu chữ đại trà lên mọi div/span: tránh đè màu của nút và hóa đơn. */
[data-testid="stPopoverBody"], [data-testid="stPopoverBody"] *,
[data-testid="stChatMessage"], [data-testid="stChatMessage"] *,
.receipt-box, .receipt-box *, .menu-card { color:#4A2530; }
.receipt-head, .receipt-head * { color:#FFFFFF !important; }
.receipt-item-info small { color:#7D4E5D !important; }
.receipt-item strong, .menu-price { color:#0F766E !important; }
.grand-total, .grand-total * { color:#9D174D !important; }
[data-testid="stTextInput"] input, [data-testid="stTextArea"] textarea,
[data-testid="stChatInput"] textarea, [data-baseweb="select"] > div,
[data-baseweb="input"] > div {
    background:#fff !important; color:#4A2530 !important;
    -webkit-text-fill-color:#4A2530 !important;
    border:1.5px solid #F3B6CA !important; border-radius:14px !important;
}
[data-testid="stTextInput"] input::placeholder,
[data-testid="stTextArea"] textarea::placeholder,
[data-testid="stChatInput"] textarea::placeholder {
    color:#A46B7A !important; -webkit-text-fill-color:#A46B7A !important;
}
[data-testid="stPopover"] button {
    background:linear-gradient(135deg,#FFE4EE,#FFF6F9) !important;
    color:#9D174D !important; border:1.5px solid #F2A7C1 !important;
    border-radius:999px !important; font-weight:800 !important;
}
[data-testid="stPopoverBody"], div[data-baseweb="popover"] > div {
    background:#FFFDFB !important; color:#4A2530 !important; border-radius:18px !important;
}
[data-testid="stRadio"] label, [data-testid="stCheckbox"] label,
[data-testid="stSelectbox"] label { color:#4A2530 !important; }
[data-testid="stRadio"] p { color:#4A2530 !important; }
div.stButton > button {
    border-radius:999px !important; font-weight:800 !important;
    border:1.5px solid #F2B5C9 !important;
}
div.stButton > button[kind="secondary"] {
    background:#FFFDFB !important; color:#6B273E !important;
}
div.stButton > button[kind="primary"] {
    background:linear-gradient(135deg,#0D9488,#0F766E) !important;
    color:#fff !important; border:0 !important;
}
.hero-full-banner {
    width:100%; min-height:370px; border-radius:30px; overflow:hidden;
    display:flex; align-items:center; justify-content:center; text-align:center;
    padding:40px 22px; margin-bottom:18px; border:2px solid #F6BBD0;
    box-shadow:0 16px 36px rgba(219,39,119,.14);
    background-image:linear-gradient(180deg,rgba(255,241,246,.70),rgba(255,250,243,.58),rgba(232,250,242,.72)),
    url("https://images.unsplash.com/photo-1501443762994-82bd5dace89a?auto=format&fit=crop&w=1600&q=85");
    background-size:cover; background-position:center;
}
.hero-glass {
    max-width:800px; background:rgba(255,253,250,.78); backdrop-filter:blur(8px);
    border:2px solid #fff; border-radius:26px; padding:26px 32px;
}
.shop-kicker {display:inline-block;background:#FFF0F6;color:#9D174D!important;
    border:1px solid #F9A8D4;padding:5px 14px;border-radius:999px;font-size:12px;font-weight:800;}
.shop-name {font-size:clamp(1.7rem,4vw,2.6rem);font-weight:900;color:#6B1D3B!important;margin:10px 0 6px;line-height:1.2;}
.shop-tagline {font-size:1.1rem;font-weight:800;color:#0F766E!important;margin-bottom:10px;}
.shop-desc {font-size:1rem;color:#4A2530!important;line-height:1.55;margin-bottom:14px;}
.badge-chip {background:#FFF0F6;color:#9D174D!important;border:1px solid #FBCFE8;
    padding:4px 11px;border-radius:999px;font-size:12px;font-weight:700;display:inline-block;margin:3px;}
.promo-strip {background:linear-gradient(90deg,#E6F7F1,#FFF3D9,#FFEAF1);
    border:1.5px solid #99F6E4;color:#0F766E!important;border-radius:16px;
    padding:11px 16px;text-align:center;font-weight:800;margin:12px 0 18px;}
.menu-card {background:#fff;border:1.5px solid #F5C7D8;border-radius:20px;padding:12px;
    display:flex;flex-direction:column;height:395px;margin-bottom:6px;}
.menu-img {width:100%;height:165px;object-fit:cover;border-radius:14px;flex-shrink:0;}
.menu-meta {display:flex;justify-content:space-between;align-items:center;margin-top:8px;font-size:12px;font-weight:700;min-height:22px;}
.menu-name {font-size:15.5px;font-weight:800;color:#6B1D3B!important;margin-top:4px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}
.menu-desc {font-size:12.5px;color:#7D4E5D!important;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;min-height:34px;margin-top:3px;}
.menu-price {margin-top:auto;font-size:17px;font-weight:900;color:#0F766E!important;padding-top:6px;}
.receipt-wrap {max-width:460px;margin:16px auto 24px;background:#FFF9F5;border:2px solid #FDBA74;border-radius:28px;padding:16px;}
.receipt-head {background:linear-gradient(90deg,#F97316,#DB2777);border-radius:18px;padding:14px 16px;margin-bottom:12px;color:#fff!important;}
.receipt-head * {color:#fff!important;}
.receipt-head h3 {margin:5px 0;font-size:20px;}
.receipt-box {background:#fff;border:1px solid #FED7AA;border-radius:16px;padding:12px 14px;margin-bottom:10px;font-size:13px;}
.receipt-box > div {margin:4px 0;}
.receipt-item {display:flex;gap:10px;align-items:center;padding:9px 0;border-bottom:1px dashed #F3E8E2;}
.receipt-item:last-child {border-bottom:0;}
.receipt-item img {width:54px;height:54px;object-fit:cover;border-radius:10px;}
.receipt-item-info {flex:1;min-width:0;display:flex;flex-direction:column;}
.receipt-item-info small {color:#7D4E5D!important;}
.receipt-item strong {color:#0F766E!important;white-space:nowrap;}
.totals > div {display:flex;justify-content:space-between;gap:10px;}
.totals hr {border:0;border-top:1px dashed #FED7AA;margin:9px 0;}
.grand-total {font-size:16px;font-weight:900;color:#9D174D!important;}
.chat-panel {background:#FFFDFB;border:1.5px solid #F2A7C1;border-radius:22px;padding:16px 20px;margin:14px 0 18px;}
[data-testid="stChatMessage"] {background:#FFF2F7!important;border:1px solid #F5C7D8!important;border-radius:16px!important;}
.footer-grid {display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:18px;
    background:#FFF0F6;border:1.5px solid #F5C7D8;border-radius:22px;padding:24px;margin-top:24px;}
/* Nút AI cố định góc phải màn hình */
.st-key-floating_ai_container {
    position:fixed !important; right:18px !important; bottom:20px !important;
    z-index:100000 !important; width:auto !important;
    display:flex !important; flex-direction:row !important;
    align-items:center !important; gap:10px !important;
    background:transparent !important;
}
.st-key-floating_ai_container [data-testid="stMarkdownContainer"] { margin:0 !important; }
.ai-float-label {
    display:inline-block; background:#FFFFFF !important;
    border:1.5px solid #E879A5; border-radius:999px;
    padding:8px 13px; color:#8F174B !important;
    font-weight:900; white-space:nowrap;
    box-shadow:0 5px 18px rgba(219,39,119,.20);
    animation:aiBlink 1.15s infinite;
}
@keyframes aiBlink {0%,100%{opacity:1}50%{opacity:.45}}
.st-key-floating_ai_container div.stButton > button {
    width:64px !important; height:64px !important; min-height:64px !important;
    padding:0 !important; border-radius:50% !important;
    background:linear-gradient(135deg,#E94F91,#9254D1) !important;
    color:#FFFFFF !important; -webkit-text-fill-color:#FFFFFF !important;
    border:3px solid #FFFFFF !important; font-size:24px !important;
    box-shadow:0 8px 24px rgba(115,55,130,.30) !important;
}
.st-key-floating_ai_container div.stButton > button p,
.st-key-floating_ai_container div.stButton > button span {
    color:#FFFFFF !important; -webkit-text-fill-color:#FFFFFF !important;
}
[data-testid="stBottom"], [data-testid="stChatInput"] {background:#FFF6F9!important;}
[data-testid="stChatInput"] button {background:linear-gradient(135deg,#FF7AA2,#DB2777)!important;color:#fff!important;border-radius:999px!important;}
@media(max-width:650px){
    .hero-full-banner{min-height:320px;padding:22px 12px}
    .hero-glass{padding:20px 16px}
    .st-key-floating_ai_container{right:10px!important;bottom:12px!important;gap:7px!important}
    .ai-float-label{font-size:11px;padding:7px 9px}
    .st-key-floating_ai_container div.stButton > button{width:56px!important;height:56px!important;min-height:56px!important}
}
</style>
""", unsafe_allow_html=True)


# =========================================================
# BANNER
# =========================================================
st.markdown("""
<div class="hero-full-banner">
  <div class="hero-glass">
    <span class="shop-kicker">✨ ARTISANAL GELATO &amp; SWEETS</span>
    <div class="shop-name">🍦 CÂY CÀ-LEM CỦA 2 ANH ZAI</div>
    <div class="shop-tagline">Ngọt ngào từng muỗng · Mát lạnh từng giây</div>
    <div class="shop-desc">
      Gelato thủ công từ trái cây tươi nguyên chất, ít ngọt, đóng gói đá khô 15 phút.
      Phục vụ <b>Ăn tại đây</b> &amp; <b>Mang đi ship</b> · Hotline: <b>1900 6789</b>.
    </div>
    <span class="badge-chip">🍓 24+ vị tươi</span>
    <span class="badge-chip">🎟️ Mã 2ANHZAI -15%</span>
    <span class="badge-chip">⏰ Giờ vàng 29K (14h–17h)</span>
  </div>
</div>
""", unsafe_allow_html=True)


# =========================================================
# THANH TÌM KIẾM VÀ CÁC NÚT
# =========================================================
cart_count = sum(item["qty"] for item in st.session_state.cart)
col_search, col_cart, col_orders = st.columns([3, 1.15, 1], vertical_alignment="center")

with col_search:
    search_q = st.text_input(
        "Tìm kem",
        placeholder="Tìm vị kem... (Dâu, Matcha, Sầu riêng)",
        label_visibility="collapsed",
        key="product_search",
    )
with col_cart:
    cart_pop = st.popover(f"🛒 Giỏ hàng ({cart_count})", use_container_width=True)
with col_orders:
    orders_pop = st.popover(f"📦 Đơn ({len(st.session_state.orders)})", use_container_width=True)


# =========================================================
# GIỎ HÀNG VÀ ĐẶT HÀNG
# =========================================================
with cart_pop:
    st.markdown("#### Giỏ hàng & Đặt món")
    customer_name = st.text_input("Tên khách", placeholder="VD: Minh Anh", key="customer_name")
    st.info("🧾 Mã đơn hàng sẽ được hệ thống tự động tạo khi bạn xác nhận.")
    dining_mode = st.radio("Hình thức", ["Ăn tại đây", "Mang đi ship"], horizontal=True, key="dining_mode")

    ship_address = ""
    if dining_mode == "Mang đi ship":
        ship_address = st.text_area(
            "Địa chỉ nhận hàng *",
            placeholder="Nhập số nhà, tên đường, phường/xã, quận/huyện, tỉnh/thành phố...",
            height=85,
            key="ship_address",
        )
        receiver_phone = st.text_input(
            "Số điện thoại nhận hàng *",
            placeholder="VD: 09xxxxxxxx",
            key="receiver_phone",
        )
    else:
        receiver_phone = ""

    subtotal = 0
    if not st.session_state.cart:
        st.info("Giỏ hàng đang trống.")
    else:
        for idx, item in enumerate(list(st.session_state.cart)):
            line_total = item["price"] * item["qty"]
            subtotal += line_total
            row_name, row_minus, row_qty, row_plus = st.columns([3.4, 0.7, 0.7, 0.7])
            row_name.write(f"**{item['name']}** ({item['size']})")
            row_name.caption(format_vnd(line_total))
            if row_minus.button("−", key=f"minus_{idx}"):
                if item["qty"] > 1:
                    st.session_state.cart[idx]["qty"] -= 1
                else:
                    st.session_state.cart.pop(idx)
                st.rerun()
            row_qty.write(str(item["qty"]))
            if row_plus.button("+", key=f"plus_{idx}"):
                st.session_state.cart[idx]["qty"] += 1
                st.rerun()

    promo_input = st.text_input(
        "Mã giảm giá",
        value=st.session_state.promo_code,
        placeholder="2ANHZAI / KEM29K",
        key="promo_input",
    ).strip().upper()

    if st.button("Áp mã", use_container_width=True, key="apply_promo"):
        if promo_input in PROMO_CODES:
            st.session_state.promo_code = promo_input
            st.success("Áp dụng mã giảm giá thành công!")
        else:
            st.session_state.promo_code = ""
            st.warning("Mã giảm giá không hợp lệ.")
        st.rerun()

    discount_rate = PROMO_CODES.get(st.session_state.promo_code, 0)
    discount = int(round(subtotal * discount_rate))
    total = subtotal - discount
    st.write(f"Tạm tính: **{format_vnd(subtotal)}**")
    st.write(f"Giảm giá: **-{format_vnd(discount)}**")
    st.markdown(f"### Tổng thanh toán: {format_vnd(total)}")

    can_order = bool(st.session_state.cart)
    if st.button("Xác nhận đặt hàng", type="primary", use_container_width=True, disabled=not can_order):
        if dining_mode == "Mang đi ship" and not ship_address.strip():
            st.warning("Bạn vui lòng nhập địa chỉ nhận hàng.")
        elif dining_mode == "Mang đi ship" and not receiver_phone.strip():
            st.warning("Bạn vui lòng nhập số điện thoại nhận hàng.")
        else:
            new_order = {
                "code": gen_order_code(),
                "customer": customer_name.strip() or "Khách lẻ",
                "mode": dining_mode,
                "address": ship_address.strip() if dining_mode == "Mang đi ship" else "Tại quán",
                "phone": receiver_phone.strip(),
                "items": [dict(item) for item in st.session_state.cart],
                "subtotal": subtotal,
                "promo": st.session_state.promo_code,
                "discount": discount,
                "total": total,
                "time": datetime.now().strftime("%d/%m/%Y %H:%M"),
            }
            st.session_state.orders.insert(0, new_order)
            st.session_state.latest_receipt = new_order
            st.session_state.cart = []
            st.session_state.promo_code = ""
            st.session_state.draft_order_code = gen_order_code()
            st.rerun()


# =========================================================
# LỊCH SỬ ĐƠN HÀNG
# =========================================================
with orders_pop:
    st.markdown("#### Đơn đã tạo")
    if not st.session_state.orders:
        st.caption("Chưa có đơn hàng nào.")
    for idx, order in enumerate(st.session_state.orders[:10]):
        st.write(
            f"**{order.get('code', f'DON-{idx+1}')}** · "
            f"{order.get('customer', 'Khách lẻ')} · {format_vnd(order.get('total', 0))}"
        )
        st.caption(f"{order.get('mode', '')} · {order.get('time', '')}")
        if st.button("Xem hóa đơn", key=f"view_receipt_{idx}", use_container_width=True):
            st.session_state.latest_receipt = order
            st.rerun()


# =========================================================
# HIỂN THỊ HÓA ĐƠN
# =========================================================
if st.session_state.latest_receipt:
    render_receipt(st.session_state.latest_receipt)
    _, receipt_button_col, _ = st.columns([2, 1.4, 2])
    with receipt_button_col:
        if st.button("Đóng hóa đơn", use_container_width=True):
            st.session_state.latest_receipt = None
            st.rerun()


st.markdown(
    '<div class="promo-strip">🍦 ĐỒNG GIÁ 29K · 14:00 – 17:00 · Áp mã <b>2ANHZAI</b> giảm 15%</div>',
    unsafe_allow_html=True,
)


# =========================================================
# LỌC DANH MỤC
# =========================================================
category_columns = st.columns(len(CATEGORIES))
for index, category in enumerate(CATEGORIES):
    with category_columns[index]:
        if st.button(
            category,
            key=f"category_{index}",
            type="primary" if st.session_state.active_category == category else "secondary",
            use_container_width=True,
        ):
            st.session_state.active_category = category
            st.rerun()


# =========================================================
# MENU SẢN PHẨM
# =========================================================
query = search_q.strip().lower()
filtered_products = [
    product for product in PRODUCTS
    if (
        st.session_state.active_category == "Tất cả"
        or product["category"] == st.session_state.active_category
    )
    and (
        not query
        or query in product["name"].lower()
        or query in product["desc"].lower()
        or query in product["category"].lower()
    )
]

if not filtered_products:
    st.info("Không tìm thấy món phù hợp. Bạn thử từ khóa khác nhé.")

for start in range(0, len(filtered_products), 4):
    product_columns = st.columns(4)
    for index, product in enumerate(filtered_products[start:start + 4]):
        with product_columns[index]:
            small_label, large_label = size_labels(product["category"])
            badge_html = (
                f'<span class="badge-chip">{html.escape(product["badge"])}</span>'
                if product["badge"] else "<span></span>"
            )
            st.markdown(f"""
            <div class="menu-card">
                <img class="menu-img" src="{html.escape(product['image'])}" alt="{html.escape(product['name'])}">
                <div class="menu-meta">
                    {badge_html}
                    <span>⭐ {product['rating']:.1f} ({html.escape(product['reviews'])})</span>
                </div>
                <div class="menu-name">{html.escape(product['name'])}</div>
                <div class="menu-desc">{html.escape(product['desc'])}</div>
                <div class="menu-price">{format_vnd(product['price1'])} – {format_vnd(product['price2'])}</div>
            </div>
            """, unsafe_allow_html=True)

            selected_size = st.radio(
                "Quy cách",
                [small_label, large_label],
                horizontal=True,
                key=f"size_{product['id']}",
                label_visibility="collapsed",
            )
            selected_price = product["price1"] if selected_size == small_label else product["price2"]
            if st.button(
                f"Thêm · {format_vnd(selected_price)}",
                key=f"add_product_{product['id']}",
                type="primary",
                use_container_width=True,
            ):
                add_to_cart(product, selected_size, selected_price)
                st.toast(f"Đã thêm {product['name']} ({selected_size})")
                st.rerun()


# =========================================================
# CHATBOT GEMINI
# =========================================================
if st.session_state.chat_open:
    st.markdown('<div class="chat-panel">', unsafe_allow_html=True)
    title_col, close_col = st.columns([6, 1])
    title_col.markdown(f"#### 🤖🍦 Chatbot Gemini AI · `{GEMINI_MODEL}`")
    if close_col.button("Đóng", key="close_chat"):
        st.session_state.chat_open = False
        st.rerun()

    for message in st.session_state.chat_messages[-8:]:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    prompt = st.chat_input("Hỏi về vị kem, giá, khuyến mãi hoặc cách đặt hàng...")
    if prompt:
        st.session_state.chat_messages.append({"role": "user", "content": prompt})
        auto_message = try_auto_add(prompt)
        api_key = get_gemini_api_key()

        if not GENAI_AVAILABLE:
            reply = "Ứng dụng chưa cài thư viện google-genai. Hãy chạy: `pip install -r requirements.txt`."
        elif not api_key:
            reply = "Chưa tìm thấy GEMINI_API_KEY. Bạn hãy thêm API key vào file `.streamlit/secrets.toml` hoặc biến môi trường."
        else:
            try:
                ai_reply = ask_gemini(prompt, api_key)
                reply = (auto_message + "\n\n" if auto_message else "") + ai_reply
            except Exception as error:
                reply = (
                    f"{auto_message + chr(10) + chr(10) if auto_message else ''}"
                    f"Gemini hiện chưa phản hồi được. Chi tiết lỗi: `{str(error)[:500]}`"
                )

        st.session_state.chat_messages.append({"role": "assistant", "content": reply})
        st.rerun()


# Nút AI nổi phía bên phải. Nhãn “Hỏi AI” nhấp nháy bằng CSS.
with st.container(key="floating_ai_container"):
    st.markdown('<div class="ai-float-label">✨ HỎI AI</div>', unsafe_allow_html=True)
    if st.button("🤖🍦", key="floating_ai_button", help="Mở chatbot Gemini AI"):
        st.session_state.chat_open = not st.session_state.chat_open
        st.rerun()


# =========================================================
# FOOTER
# =========================================================
st.markdown("""
<div class="footer-grid">
  <div><b>🍦 CÂY CÀ-LEM CỦA 2 ANH ZAI</b><br>Gelato trái cây tươi, ít ngọt, giao đá khô 15 phút.</div>
  <div><b>Chi nhánh</b><br>CN 1: 125 Nguyễn Huệ, Q.1<br>CN 2: 48 Phan Xích Long, Phú Nhuận<br>CN 3: 88 Phạm Văn Thuận, Biên Hòa</div>
  <div><b>Giờ mở cửa</b><br>T2–T6: 09:00–22:30 · T7–CN: 08:30–23:00<br>Giờ vàng 29K: 14:00–17:00</div>
  <div><b>Liên hệ</b><br>Hotline: <b>1900 6789</b><br>Mã ưu đãi: <b>2ANHZAI</b> (-15%)</div>
</div>
""", unsafe_allow_html=True)
