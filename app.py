import os
import re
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

GEMINI_MODEL = "gemini-3.5-flash-lite"
FALLBACK_MODELS = [GEMINI_MODEL, "gemini-2.5-flash-lite", "gemini-2.5-flash"]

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
        "id": 1,
        "name": "Kem Dâu Tây Đà Lạt",
        "category": "Kem Trái Cây",
        "desc": "Dâu tây tươi Đà Lạt, chua ngọt dịu nhẹ.",
        "price1": 35000,
        "price2": 59000,
        "rating": 4.9,
        "reviews": "2.1k",
        "image": "https://images.unsplash.com/photo-1557142046-c704a3adf364?auto=format&fit=crop&w=600&q=80",
        "badge": "Best Seller",
    },
    {
        "id": 2,
        "name": "Gelato Matcha Nhật Bản",
        "category": "Kem Gelato Ý",
        "desc": "Matcha Uji mịn béo, hậu vị thanh mát.",
        "price1": 38000,
        "price2": 65000,
        "rating": 4.8,
        "reviews": "1.5k",
        "image": "https://images.unsplash.com/photo-1515823662972-da6a2e4d3002?auto=format&fit=crop&w=600&q=80",
        "badge": "Yêu thích",
    },
    {
        "id": 3,
        "name": "Kem Bơ Sầu Riêng Đặc Biệt",
        "category": "Kem Ly Đặc Biệt",
        "desc": "Bơ Đắk Lắk sánh mịn quyện sầu riêng Ri6.",
        "price1": 45000,
        "price2": 75000,
        "rating": 5.0,
        "reviews": "3.4k",
        "image": "https://images.unsplash.com/photo-1570197788417-0e82375c9371?auto=format&fit=crop&w=600&q=80",
        "badge": "Signature",
    },
    {
        "id": 4,
        "name": "Chocolate Bỉ Phô Mai",
        "category": "Kem Gelato Ý",
        "desc": "Cacao Bỉ 70% đắng nhẹ cùng phô mai béo.",
        "price1": 39000,
        "price2": 67000,
        "rating": 4.9,
        "reviews": "1.8k",
        "image": "https://images.unsplash.com/photo-1563805042-7684c019e1cb?auto=format&fit=crop&w=600&q=80",
        "badge": "Hot",
    },
    {
        "id": 5,
        "name": "Kem Xoài Cát Hòa Lộc",
        "category": "Kem Trái Cây",
        "desc": "Xoài chín cây xay nhuyễn, mát lạnh sảng khoái.",
        "price1": 36000,
        "price2": 62000,
        "rating": 4.8,
        "reviews": "980",
        "image": "https://images.unsplash.com/photo-1501443762994-82bd5dace89a?auto=format&fit=crop&w=600&q=80",
        "badge": "Mới",
    },
    {
        "id": 6,
        "name": "Kem Sữa Chua Việt Quất",
        "category": "Kem Ly Đặc Biệt",
        "desc": "Sữa chua lên men kết hợp sốt việt quất chua thanh.",
        "price1": 37000,
        "price2": 64000,
        "rating": 4.9,
        "reviews": "1.2k",
        "image": "https://images.unsplash.com/photo-1488900128323-21503983a07e?auto=format&fit=crop&w=600&q=80",
        "badge": "",
    },
    {
        "id": 7,
        "name": "Bánh Kem Lạnh Tiramisu",
        "category": "Bánh Kem Lạnh",
        "desc": "Kem mascarpone mát lạnh, hương espresso dịu.",
        "price1": 49000,
        "price2": 89000,
        "rating": 4.9,
        "reviews": "850",
        "image": "https://images.unsplash.com/photo-1571877227200-a0d98ea607e9?auto=format&fit=crop&w=600&q=80",
        "badge": "Hot",
    },
    {
        "id": 8,
        "name": "Combo Topping Trái Cây",
        "category": "Topping",
        "desc": "Dâu tươi, việt quất, hạnh nhân rang mật ong.",
        "price1": 25000,
        "price2": 42000,
        "rating": 4.7,
        "reviews": "620",
        "image": "https://images.unsplash.com/photo-1497034825429-c343d7c6a68f?auto=format&fit=crop&w=600&q=80",
        "badge": "",
    },
]

PROMO_CODES = {"2ANHZAI": 0.15, "KEM29K": 0.15}


def format_vnd(amount: int) -> str:
    return f"{int(amount):,.0f}đ".replace(",", ".")


def size_labels(category: str) -> tuple[str, str]:
    if category == "Topping":
        return "Phần nhỏ", "Phần lớn"
    if category == "Bánh Kem Lạnh":
        return "1 lát", "2 lát"
    return "1 viên", "2 viên"


def gen_order_code() -> str:
    return f"ZAI-{datetime.now().strftime('%m%d-%H%M%S')}"


def get_gemini_api_key() -> str:
    env_key = os.getenv("GEMINI_API_KEY", "").strip()
    if env_key:
        return env_key
    try:
        return str(st.secrets.get("GEMINI_API_KEY", "")).strip()
    except Exception:
        return ""


st.session_state.setdefault("active_category", "Tất cả")
st.session_state.setdefault("cart", [])
st.session_state.setdefault("promo_code", "")
st.session_state.setdefault("orders", [])
st.session_state.setdefault("draft_order_code", gen_order_code())
st.session_state.setdefault("latest_receipt", None)
st.session_state.setdefault("chat_open", False)
st.session_state.setdefault(
    "chat_messages",
    [
        {
            "role": "assistant",
            "content": "Chào bạn! Mình là bot AI của **Cây Cà-Lem Của 2 Anh Zai**. Hỏi vị kem hoặc gõ *thêm kem dâu* nhé!",
        }
    ],
)

st.markdown(
    """
    <style>
        [data-testid="stSidebar"], [data-testid="collapsedControl"] {
            display: none !important;
        }
        /* Nền & chữ tông Hồng Đào - Kem Vani - Nâu Mận (KHÔNG DÙNG ĐEN) */
        .stApp, .stApp p, .stApp span, .stApp label, .stApp div,
        [data-testid="stMarkdownContainer"], [data-testid="stWidgetLabel"] {
            color: #4A2530 !important;
        }
        .stApp, [data-testid="stHeader"] {
            background: linear-gradient(180deg, #FFF3F7 0%, #FFFBF4 50%, #ECF9F3 100%) !important;
        }
        /* Ép toàn bộ ô input / wrapper / alert / code KHÔNG BAO GIỜ MÀU ĐEN */
        [data-testid="stTextInput"] > div,
        [data-testid="stTextInput"] > div > div,
        div[data-baseweb="input"],
        div[data-baseweb="input"] > div,
        div[data-baseweb="base-input"] {
            background-color: #FFFFFF !important;
            color: #4A2530 !important;
            border: 1.5px solid #F3B6CA !important;
            border-radius: 999px !important;
        }
        [data-testid="stTextInput"] input {
            background-color: #FFFFFF !important;
            color: #4A2530 !important;
            -webkit-text-fill-color: #4A2530 !important;
        }
        [data-testid="stTextInput"] input::placeholder {
            color: #A46B7A !important;
            -webkit-text-fill-color: #A46B7A !important;
        }
        [data-testid="stAlert"] {
            background-color: #EEF8F4 !important;
            color: #115E59 !important;
            border: 1.5px solid #99F6E4 !important;
            border-radius: 16px !important;
        }
        code, pre {
            background-color: #FFEAF1 !important;
            color: #9D174D !important;
            border: 1px solid #F9A8D4 !important;
            border-radius: 8px !important;
            padding: 2px 6px !important;
        }
        /* Popover Giỏ hàng & Đơn */
        [data-testid="stPopover"] > div,
        [data-testid="stPopover"] > button {
            background: linear-gradient(135deg, #FFE4EE 0%, #FFF6F9 100%) !important;
            color: #9D174D !important;
            border: 1.5px solid #F2A7C1 !important;
            border-radius: 999px !important;
            font-weight: 800 !important;
        }
        [data-testid="stPopoverBody"],
        div[data-baseweb="popover"] > div,
        div[data-baseweb="popover"] ul {
            background-color: #FFFDFB !important;
            color: #4A2530 !important;
            border: 1.5px solid #F2A7C1 !important;
            border-radius: 20px !important;
        }
        /* Radio Ăn tại đây / Mang đi ship & Quy cách */
        [data-testid="stRadio"] label span {
            color: #4A2530 !important;
            font-weight: 700 !important;
        }
        /* Nút bấm */
        div.stButton > button[kind="secondary"] {
            background: #FFFDFB !important;
            color: #6B273E !important;
            border: 1.5px solid #F2B5C9 !important;
            border-radius: 999px !important;
            font-weight: 800 !important;
        }
        div.stButton > button[kind="secondary"]:hover {
            background: #FFE5EE !important;
            color: #9D174D !important;
        }
        div.stButton > button[kind="primary"] {
            background: linear-gradient(135deg, #0D9488 0%, #0F766E 100%) !important;
            color: #FFFFFF !important;
            -webkit-text-fill-color: #FFFFFF !important;
            border: none !important;
            border-radius: 999px !important;
            font-weight: 800 !important;
        }
        /* Chat input ở đáy trang: tông kem & hồng đào */
        [data-testid="stBottom"],
        [data-testid="stBottom"] > div,
        [data-testid="stChatInput"],
        [data-testid="stChatInput"] > div,
        [data-testid="stChatInput"] textarea {
            background-color: #FFF6F9 !important;
            color: #4A2530 !important;
            -webkit-text-fill-color: #4A2530 !important;
            border-color: #F2A7C1 !important;
        }
        [data-testid="stChatInput"] button {
            background: linear-gradient(135deg, #FF7AA2 0%, #DB2777 100%) !important;
            color: #FFFFFF !important;
            border-radius: 999px !important;
        }
        /* BANNER PHÓNG TO - ẢNH LỒNG Ở GIỮA MỜ MỜ */
        .hero-full-banner {
            position: relative;
            width: 100%;
            min-height: 370px;
            border-radius: 30px;
            overflow: hidden;
            display: flex;
            align-items: center;
            justify-content: center;
            text-align: center;
            padding: 46px 24px;
            margin-bottom: 18px;
            border: 2px solid #F6BBD0;
            box-shadow: 0 16px 36px rgba(219, 39, 119, 0.14);
            background-image:
                linear-gradient(180deg, rgba(255, 241, 246, 0.68) 0%, rgba(255, 250, 243, 0.56) 50%, rgba(232, 250, 242, 0.74) 100%),
                url("https://images.unsplash.com/photo-1501443762994-82bd5dace89a?auto=format&fit=crop&w=1600&q=85");
            background-size: cover;
            background-position: center;
        }
        .hero-glass {
            max-width: 780px;
            background: rgba(255, 253, 250, 0.72);
            backdrop-filter: blur(8px);
            -webkit-backdrop-filter: blur(8px);
            border: 2px solid #FFFFFF;
            border-radius: 26px;
            padding: 28px 34px;
        }
        .shop-kicker {
            display: inline-block;
            background: #FFF0F6;
            color: #9D174D !important;
            border: 1px solid #F9A8D4;
            padding: 5px 14px;
            border-radius: 999px;
            font-size: 12px;
            font-weight: 800;
        }
        .shop-name {
            font-size: 2.5rem;
            font-weight: 900;
            color: #6B1D3B !important;
            margin: 10px 0 6px 0;
            line-height: 1.15;
        }
        .shop-tagline {
            font-size: 1.12rem;
            font-weight: 800;
            color: #0F766E !important;
            margin-bottom: 10px;
        }
        .shop-desc {
            font-size: 1rem;
            color: #4A2530 !important;
            line-height: 1.55;
            margin-bottom: 14px;
        }
        .badge-chip {
            background: #FFF0F6;
            color: #9D174D !important;
            border: 1px solid #FBCFE8;
            padding: 4px 11px;
            border-radius: 999px;
            font-size: 12px;
            font-weight: 700;
            display: inline-block;
            margin: 2px;
        }
        .promo-strip {
            background: linear-gradient(90deg, #E6F7F1 0%, #FFF3D9 50%, #FFEAF1 100%);
            border: 1.5px solid #99F6E4;
            color: #0F766E !important;
            border-radius: 16px;
            padding: 11px 16px;
            text-align: center;
            font-weight: 800;
            margin: 12px 0 18px 0;
        }
        /* Menu đều kích thước */
        .menu-card {
            background: #FFFFFF;
            border: 1.5px solid #F5C7D8;
            border-radius: 20px;
            padding: 12px;
            display: flex;
            flex-direction: column;
            height: 395px;
            margin-bottom: 6px;
        }
        .menu-img {
            width: 100%;
            height: 165px;
            object-fit: cover;
            border-radius: 14px;
            flex-shrink: 0;
        }
        .menu-meta {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-top: 8px;
            font-size: 12px;
            font-weight: 700;
            min-height: 22px;
        }
        .menu-name {
            font-size: 15.5px;
            font-weight: 800;
            color: #6B1D3B !important;
            margin-top: 4px;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }
        .menu-desc {
            font-size: 12.5px;
            color: #7D4E5D !important;
            display: -webkit-box;
            -webkit-line-clamp: 2;
            -webkit-box-orient: vertical;
            overflow: hidden;
            min-height: 34px;
            margin-top: 3px;
        }
        .menu-price {
            margin-top: auto;
            font-size: 17px;
            font-weight: 900;
            color: #0F766E !important;
            padding-top: 6px;
        }
        /* Hóa đơn kiểu Shopee */
        .shopee-phone-wrap {
            max-width: 440px;
            margin: 14px auto 22px auto;
            background: #FFF9F5;
            border: 2px solid #FDBA74;
            border-radius: 28px;
            padding: 16px;
        }
        .shopee-header {
            background: linear-gradient(90deg, #F97316 0%, #DB2777 100%);
            border-radius: 18px;
            padding: 14px 16px;
            margin-bottom: 12px;
        }
        .shopee-header, .shopee-header * {
            color: #FFFFFF !important;
            -webkit-text-fill-color: #FFFFFF !important;
        }
        .shopee-box {
            background: #FFFFFF;
            border: 1px solid #FED7AA;
            border-radius: 16px;
            padding: 12px 14px;
            margin-bottom: 10px;
        }
        .shopee-item {
            display: flex;
            gap: 10px;
            align-items: center;
            padding: 8px 0;
            border-bottom: 1px dashed #F3E8E2;
        }
        .shopee-item:last-child { border-bottom: none; }
        .shopee-thumb {
            width: 56px;
            height: 56px;
            border-radius: 12px;
            object-fit: cover;
            flex-shrink: 0;
        }
        /* Nút tròn robot cầm kem cố định góc trái dưới */
        .robot-float-anchor {
            position: fixed;
            left: 22px;
            bottom: 22px;
            z-index: 999;
        }
        .robot-btn-wrap div.stButton > button {
            width: 72px !important;
            height: 72px !important;
            border-radius: 50% !important;
            background: linear-gradient(135deg, #FF7AA2 0%, #A855F7 100%) !important;
            color: #FFFFFF !important;
            -webkit-text-fill-color: #FFFFFF !important;
            border: 3px solid #FFFFFF !important;
            box-shadow: 0 12px 26px rgba(168, 85, 247, 0.35) !important;
            font-size: 26px !important;
            padding: 0 !important;
        }
        .chat-panel {
            background: #FFFDFB;
            border: 1.5px solid #F2A7C1;
            border-radius: 22px;
            padding: 16px 20px;
            margin: 14px 0 18px 0;
        }
        [data-testid="stChatMessage"] {
            background: #FFF2F7 !important;
            border: 1px solid #F5C7D8 !important;
            border-radius: 16px !important;
            padding: 8px 12px !important;
        }
        .footer-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
            gap: 18px;
            background: #FFF0F6;
            border: 1.5px solid #F5C7D8;
            border-radius: 22px;
            padding: 24px;
            margin-top: 24px;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


def add_to_cart(product: dict, size_choice: str, price: int) -> None:
    for item in st.session_state.cart:
        if item["id"] == product["id"] and item["size"] == size_choice:
            item["qty"] += 1
            return
    st.session_state.cart.append(
        {
            "id": product["id"],
            "name": product["name"],
            "size": size_choice,
            "price": price,
            "qty": 1,
            "image": product["image"],
        }
    )


def build_store_context() -> str:
    menu = "\n".join(
        f"- {p['name']} ({p['category']}): {format_vnd(p['price1'])} / {format_vnd(p['price2'])}"
        for p in PRODUCTS
    )
    cart = "\n".join(
        f"- {c['name']} ({c['size']}) x{c['qty']}" for c in st.session_state.cart
    ) or "- Trống"
    return (
        "Bạn là nhân viên quán 'Cây Cà-Lem Của 2 Anh Zai'. Trả lời ngắn gọn, dễ đọc bằng tiếng Việt. "
        "Mã giảm 15%: 2ANHZAI, KEM29K. Giờ vàng 29K: 14:00-17:00.\n"
        f"MENU:\n{menu}\nGIỎ:\n{cart}"
    )


def ask_gemini(prompt: str, api_key: str) -> tuple[str, str]:
    client = genai.Client(api_key=api_key)
    history = [
        types.Content(
            role="user" if m["role"] == "user" else "model",
            parts=[types.Part.from_text(text=m["content"])],
        )
        for m in st.session_state.chat_messages[-8:]
    ]
    history.append(types.Content(role="user", parts=[types.Part.from_text(text=prompt)]))

    last_err = None
    for model_name in FALLBACK_MODELS:
        for attempt in range(2):
            try:
                resp = client.models.generate_content(
                    model=model_name,
                    contents=history,
                    config=types.GenerateContentConfig(
                        system_instruction=build_store_context(),
                        temperature=0.7,
                    ),
                )
                return (resp.text or "Bạn thử hỏi lại nhé!"), model_name
            except Exception as exc:
                last_err = exc
                msg = str(exc)
                if "503" in msg or "UNAVAILABLE" in msg or "429" in msg:
                    time.sleep(0.6)
                    continue
                break
    raise RuntimeError(str(last_err))


def try_auto_add(user_text: str) -> str | None:
    lower = user_text.lower()
    if not any(k in lower for k in ["thêm", "đặt", "cho mình", "lấy"]):
        return None
    for p in PRODUCTS:
        keys = [w for w in p["name"].lower().split() if len(w) > 3]
        if p["name"].lower() in lower or any(k in lower for k in keys):
            is_two = bool(re.search(r"\b(2\s*viên|2\s*lát|phần\s*lớn)\b", lower))
            l1, l2 = size_labels(p["category"])
            chosen = l2 if is_two else l1
            price = p["price2"] if is_two else p["price1"]
            add_to_cart(p, chosen, price)
            return f"Đã thêm **{p['name']}** ({chosen}) vào giỏ!"
    return None


def render_shopee_receipt(order: dict) -> None:
    items_html = ""
    for item in order.get("items", []):
        line_price = int(item.get("price", 0)) * int(item.get("qty", 1))
        items_html += (
            f'<div class="shopee-item">'
            f'<img class="shopee-thumb" src="{item.get("image", "")}" alt="{item.get("name", "")}">'
            f'<div style="flex:1;min-width:0;">'
            f'<div style="font-weight:800;font-size:14px;color:#6B1D3B;">{item.get("name", "")}</div>'
            f'<div style="font-size:12px;color:#7D4E5D;">Quy cách: {item.get("size", "")} · x{item.get("qty", 1)}</div>'
            f'</div>'
            f'<div style="font-weight:800;color:#0F766E;font-size:13.5px;">{format_vnd(line_price)}</div>'
            f'</div>'
        )

    st.markdown(
        f"""
        <div class="shopee-phone-wrap">
            <div class="shopee-header">
                <div style="font-size:12px;font-weight:700;">🧾 HÓA ĐƠN ĐIỆN TỬ · 2 ANH ZAI EXPRESS</div>
                <div style="font-size:19px;font-weight:900;margin-top:2px;">Đặt hàng thành công!</div>
                <div style="font-size:12.5px;margin-top:4px;">Mã đơn: <b>{order.get("code", "")}</b> · {order.get("time", "")}</div>
            </div>
            <div class="shopee-box">
                <div style="font-size:13px;"><b>Khách hàng:</b> {order.get("customer", "Khách lẻ")}</div>
                <div style="font-size:13px;margin-top:4px;"><b>Hình thức:</b> {order.get("mode", "Ăn tại đây")}</div>
                <div style="font-size:13px;margin-top:4px;"><b>Địa chỉ:</b> {order.get("address", "Tại quán")}</div>
            </div>
            <div class="shopee-box">
                <div style="font-size:13px;font-weight:800;margin-bottom:4px;">Sản phẩm đã đặt</div>
                {items_html}
            </div>
            <div class="shopee-box">
                <div style="display:flex;justify-content:space-between;font-size:13px;">
                    <span>Tạm tính</span><b>{format_vnd(order.get("subtotal", 0))}</b>
                </div>
                <div style="display:flex;justify-content:space-between;font-size:13px;color:#0F766E;margin-top:4px;">
                    <span>Giảm giá ({order.get("promo") or "Không"})</span><b>-{format_vnd(order.get("discount", 0))}</b>
                </div>
                <hr style="border:none;border-top:1px dashed #FED7AA;margin:8px 0;">
                <div style="display:flex;justify-content:space-between;font-size:16px;font-weight:900;color:#9D174D;">
                    <span>Tổng thanh toán</span><span>{format_vnd(order.get("total", 0))}</span>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ==================== BANNER PHÓNG TO ====================
st.markdown(
    """
    <div class="hero-full-banner">
        <div class="hero-glass">
            <span class="shop-kicker">✨ ARTISANAL GELATO &amp; SWEETS</span>
            <div class="shop-name">🍦 CÂY CÀ-LEM CỦA 2 ANH ZAI</div>
            <div class="shop-tagline">Ngọt ngào từng muỗng · Mát lạnh từng giây</div>
            <div class="shop-desc">
                Gelato thủ công từ trái cây tươi nguyên chất, ít ngọt, đóng gói đá khô 15 phút.
                Phục vụ <b>Ăn tại đây</b> &amp; <b>Mang đi ship</b> · Hotline: <b>1900 6789</b>.
            </div>
            <div>
                <span class="badge-chip">🍓 24+ vị tươi</span>
                <span class="badge-chip">🎟️ Mã 2ANHZAI -15%</span>
                <span class="badge-chip">⏰ Giờ vàng 29K (14h–17h)</span>
            </div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ==================== THANH TÌM KIẾM & NÚT CHỨC NĂNG ====================
cart_count = sum(i["qty"] for i in st.session_state.cart)
b1, b2, b3, b4 = st.columns([2.2, 1, 0.9, 0.9], vertical_alignment="center")
with b1:
    search_q = st.text_input("Tìm kem", placeholder="Tìm vị kem... (Dâu, Matcha, Sầu riêng)", label_visibility="collapsed")
with b2:
    cart_pop = st.popover(f"🛒 Giỏ hàng ({cart_count})", use_container_width=True)
with b3:
    orders_pop = st.popover(f"📦 Đơn ({len(st.session_state.orders)})", use_container_width=True)
with b4:
    if st.button("🤖🍦 Hỏi AI", use_container_width=True):
        st.session_state.chat_open = not st.session_state.chat_open
        st.rerun()

with cart_pop:
    st.markdown("#### Giỏ hàng & Đặt món")
    customer_name = st.text_input("Tên khách", placeholder="VD: Minh Anh")
    order_code = st.text_input("Mã đơn", value=st.session_state.draft_order_code)
    dining_mode = st.radio("Hình thức", ["Ăn tại đây", "Mang đi ship"], horizontal=True)
    ship_address = ""
    if dining_mode == "Mang đi ship":
        ship_address = st.text_input("Địa chỉ ship", placeholder="Số nhà, đường, phường/quận...")

    subtotal = 0
    if not st.session_state.cart:
        st.info("Giỏ hàng đang trống.")
    else:
        for idx, item in enumerate(list(st.session_state.cart)):
            line = item["price"] * item["qty"]
            subtotal += line
            c_n, c_minus, c_qty, c_plus = st.columns([3, 1, 1, 1])
            c_n.write(f"**{item['name']}** ({item['size']}) · {format_vnd(line)}")
            if c_minus.button("−", key=f"m_{idx}"):
                if item["qty"] > 1:
                    st.session_state.cart[idx]["qty"] -= 1
                else:
                    st.session_state.cart.pop(idx)
                st.rerun()
            c_qty.write(str(item["qty"]))
            if c_plus.button("+", key=f"p_{idx}"):
                st.session_state.cart[idx]["qty"] += 1
                st.rerun()

    code_in = st.text_input("Mã giảm giá", value=st.session_state.promo_code, placeholder="2ANHZAI / KEM29K").strip().upper()
    if st.button("Áp mã", use_container_width=True):
        st.session_state.promo_code = code_in if code_in in PROMO_CODES else ""
        st.rerun()

    rate = PROMO_CODES.get(st.session_state.promo_code, 0.0)
    discount = int(round(subtotal * rate))
    total = subtotal - discount
    st.write(f"Tạm tính: **{format_vnd(subtotal)}** | Giảm: **-{format_vnd(discount)}**")
    st.markdown(f"### Tổng: {format_vnd(total)}")

    if st.button("Xác nhận đặt hàng", type="primary", use_container_width=True, disabled=not st.session_state.cart):
        if dining_mode == "Mang đi ship" and not ship_address.strip():
            st.warning("Vui lòng nhập địa chỉ ship.")
        else:
            final_code = order_code.strip() or gen_order_code()
            new_order = {
                "code": final_code,
                "customer": customer_name.strip() or "Khách lẻ",
                "mode": dining_mode,
                "address": ship_address.strip() if dining_mode == "Mang đi ship" else "Tại quán",
                "items": [dict(i) for i in st.session_state.cart],
                "subtotal": subtotal,
                "promo": st.session_state.promo_code,
                "discount": discount,
                "total": total,
                "time": datetime.now().strftime("%d/%m %H:%M"),
            }
            st.session_state.orders.insert(0, new_order)
            st.session_state.latest_receipt = new_order
            st.session_state.cart = []
            st.session_state.promo_code = ""
            st.session_state.draft_order_code = gen_order_code()
            st.rerun()

with orders_pop:
    st.markdown("#### Đơn đã tạo")
    if not st.session_state.orders:
        st.caption("Chưa có đơn hàng nào.")
    for idx, o in enumerate(st.session_state.orders[:8]):
        st.write(
            f"**{o.get('code', f'DON-{idx+1}')}** · {o.get('customer', 'Khách lẻ')} · "
            f"{o.get('mode', 'Ăn tại đây')} · {format_vnd(o.get('total', 0))}"
        )
        st.caption(o.get("address", "Tại quán"))
        if st.button("Xem hóa đơn", key=f"view_inv_{idx}", use_container_width=True):
            st.session_state.latest_receipt = o
            st.rerun()

# ==================== HÓA ĐƠN KIỂU SHOPEE ====================
if st.session_state.latest_receipt:
    render_shopee_receipt(st.session_state.latest_receipt)
    _, c_btn, _ = st.columns([2, 1.4, 2])
    with c_btn:
        if st.button("Đóng hóa đơn", use_container_width=True):
            st.session_state.latest_receipt = None
            st.rerun()

st.markdown(
    '<div class="promo-strip">🍦 ĐỒNG GIÁ 29K · 14:00 – 17:00 · Áp mã <b>2ANHZAI</b> giảm 15%</div>',
    unsafe_allow_html=True,
)

# ==================== LỌC DANH MỤC ====================
cat_cols = st.columns(len(CATEGORIES))
for i, cat in enumerate(CATEGORIES):
    with cat_cols[i]:
        if st.button(cat, key=f"cat_{cat}", type="primary" if st.session_state.active_category == cat else "secondary", use_container_width=True):
            st.session_state.active_category = cat
            st.rerun()

# ==================== MENU ĐỀU KÍCH THƯỚC ====================
q = search_q.strip().lower()
filtered = [
    p for p in PRODUCTS
    if (st.session_state.active_category == "Tất cả" or p["category"] == st.session_state.active_category)
    and (not q or q in p["name"].lower() or q in p["desc"].lower() or q in p["category"].lower())
]

for start in range(0, len(filtered), 4):
    cols = st.columns(4)
    for i, p in enumerate(filtered[start : start + 4]):
        with cols[i]:
            l1, l2 = size_labels(p["category"])
            badge = f'<span class="badge-chip">{p["badge"]}</span>' if p["badge"] else "<span></span>"
            st.markdown(
                f"""
                <div class="menu-card">
                    <img class="menu-img" src="{p['image']}" alt="{p['name']}">
                    <div class="menu-meta">{badge}<span>⭐ {p['rating']:.1f} ({p['reviews']})</span></div>
                    <div class="menu-name">{p['name']}</div>
                    <div class="menu-desc">{p['desc']}</div>
                    <div class="menu-price">{format_vnd(p['price1'])} – {format_vnd(p['price2'])}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            choice = st.radio("Quy cách", [l1, l2], horizontal=True, key=f"sz_{p['id']}", label_visibility="collapsed")
            price = p["price1"] if choice == l1 else p["price2"]
            if st.button(f"Thêm · {format_vnd(price)}", key=f"add_{p['id']}", type="primary", use_container_width=True):
                add_to_cart(p, choice, price)
                st.toast(f"Đã thêm {p['name']} ({choice})")
                st.rerun()

# ==================== CHATBOT GEMINI AI ====================
if st.session_state.chat_open:
    st.markdown('<div class="chat-panel">', unsafe_allow_html=True)
    c_title, c_close = st.columns([6, 1])
    c_title.markdown(f"#### 🤖🍦 Chatbot Gemini AI · **{GEMINI_MODEL}**")
    if c_close.button("Đóng", key="close_ai"):
        st.session_state.chat_open = False
        st.rerun()

    for m in st.session_state.chat_messages[-6:]:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])

    prompt = st.chat_input("Đặt câu hỏi về vị kem, combo, hoặc gõ 'thêm kem dâu'...")
    if prompt:
        st.session_state.chat_messages.append({"role": "user", "content": prompt})
        auto_msg = try_auto_add(prompt)
        api_key = get_gemini_api_key()
        if not GENAI_AVAILABLE or not api_key:
            reply = (auto_msg + "\n\n" if auto_msg else "") + "Chưa cấu hình GEMINI_API_KEY trong Secrets/env."
        else:
            try:
                ai_reply, used_model = ask_gemini(prompt, api_key)
                note = f" *(model: {used_model})*" if used_model != GEMINI_MODEL else ""
                reply = (auto_msg + "\n\n" if auto_msg else "") + ai_reply + note
            except Exception as exc:
                reply = f"Tạm thời quá tải ({exc}). Bạn thử lại sau vài giây nhé!"
        st.session_state.chat_messages.append({"role": "assistant", "content": reply})
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)

# Nút tròn robot cầm kem cố định góc trái dưới
st.markdown('<div class="robot-float-anchor"><div class="robot-btn-wrap">', unsafe_allow_html=True)
if st.button("🤖🍦", key="fab_robot", help="Mở Chatbot Gemini AI"):
    st.session_state.chat_open = not st.session_state.chat_open
    st.rerun()
st.markdown("</div></div>", unsafe_allow_html=True)

# ==================== FOOTER ====================
st.markdown(
    """
    <div class="footer-grid">
        <div>
            <b>🍦 CÂY CÀ-LEM CỦA 2 ANH ZAI</b><br>
            Gelato trái cây tươi, ít ngọt, giao đá khô 15 phút.
        </div>
        <div>
            <b>Chi nhánh</b><br>
            CN 1: 125 Nguyễn Huệ, Q.1<br>
            CN 2: 48 Phan Xích Long, Phú Nhuận<br>
            CN 3: 88 Phạm Văn Thuận, Biên Hòa
        </div>
        <div>
            <b>Giờ mở cửa</b><br>
            T2–T6: 09:00–22:30 · T7–CN: 08:30–23:00<br>
            Giờ vàng 29K: 14:00–17:00
        </div>
        <div>
            <b>Liên hệ</b><br>
            Hotline: <b>1900 6789</b><br>
            Mã ưu đãi: <b>2ANHZAI</b> (-15%)
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)
