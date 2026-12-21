import os
import re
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
        .stApp, .stApp p, .stApp span, .stApp label, .stApp div {
            color: #1F1614;
        }
        .stApp {
            background: linear-gradient(180deg, #FFF7F9 0%, #FFFDF9 45%, #F2FBF7 100%);
        }
        /* Tuyệt đối không dùng ô màu đen cho input/popover/card */
        div[data-baseweb="input"] > div,
        div[data-baseweb="popover"] > div,
        div[data-testid="stExpander"] > div {
            background-color: #FFFFFF !important;
            color: #1F1614 !important;
            border-color: #F0C4D4 !important;
        }
        div.stButton > button[kind="secondary"] {
            background: #FFFFFF !important;
            color: #1F1614 !important;
            border: 1.5px solid #F0C4D4 !important;
            border-radius: 999px !important;
            font-weight: 700 !important;
        }
        div.stButton > button[kind="primary"] {
            background: linear-gradient(135deg, #FF6B98 0%, #E11D48 100%) !important;
            color: #FFFFFF !important;
            border: none !important;
            border-radius: 999px !important;
            font-weight: 700 !important;
        }
        /* Banner lồng ảnh */
        .hero-banner {
            display: grid;
            grid-template-columns: 1.25fr 1fr;
            gap: 20px;
            align-items: center;
            background: linear-gradient(125deg, #FFE6EE 0%, #FFFDF8 52%, #E4F8F0 100%);
            border: 1.5px solid #F2C2D2;
            border-radius: 26px;
            padding: 24px 28px;
            margin-bottom: 14px;
        }
        @media (max-width: 820px) {
            .hero-banner { grid-template-columns: 1fr; }
        }
        .shop-kicker {
            display: inline-block;
            background: #FFFFFF;
            color: #BE123C !important;
            border: 1px solid #F9A8D4;
            padding: 4px 12px;
            border-radius: 999px;
            font-size: 12px;
            font-weight: 800;
        }
        .shop-name {
            font-size: 2rem;
            font-weight: 900;
            color: #1F1614 !important;
            margin: 8px 0 4px 0;
            line-height: 1.15;
        }
        .shop-tagline {
            font-size: 1.05rem;
            font-weight: 700;
            color: #BE123C !important;
            margin-bottom: 8px;
        }
        .shop-desc {
            font-size: 0.95rem;
            color: #3F2E2B !important;
            line-height: 1.5;
            margin-bottom: 12px;
        }
        .hero-photo {
            width: 100%;
            height: 250px;
            object-fit: cover;
            border-radius: 20px;
            border: 3px solid #FFFFFF;
        }
        .promo-strip {
            background: #E8F8F1;
            border: 1.5px solid #A7F3D0;
            color: #065F46 !important;
            border-radius: 14px;
            padding: 10px 16px;
            text-align: center;
            font-weight: 700;
            margin-bottom: 16px;
        }
        /* Menu đều kích thước */
        .menu-card {
            background: #FFFFFF;
            border: 1.5px solid #F2D0DC;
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
        .badge-chip {
            background: #FFF1F2;
            color: #BE123C !important;
            border: 1px solid #FECDD3;
            padding: 2px 8px;
            border-radius: 999px;
            font-size: 11.5px;
            font-weight: 700;
        }
        .menu-name {
            font-size: 15.5px;
            font-weight: 800;
            color: #1F1614 !important;
            margin-top: 4px;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }
        .menu-desc {
            font-size: 12.5px;
            color: #57413D !important;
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
            color: #BE123C !important;
            padding-top: 6px;
        }
        /* Hóa đơn kiểu Shopee (khung điện thoại trên mobile & desktop) */
        .shopee-phone-wrap {
            max-width: 440px;
            margin: 14px auto 22px auto;
            background: #FFF8F6;
            border: 2px solid #FDBA74;
            border-radius: 28px;
            padding: 16px;
            box-shadow: 0 14px 32px rgba(190, 18, 60, 0.12);
        }
        .shopee-header {
            background: linear-gradient(90deg, #F97316 0%, #E11D48 100%);
            color: #FFFFFF !important;
            border-radius: 18px;
            padding: 14px 16px;
            margin-bottom: 12px;
        }
        .shopee-header * {
            color: #FFFFFF !important;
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
        .shopee-item:last-child {
            border-bottom: none;
        }
        .shopee-thumb {
            width: 56px;
            height: 56px;
            border-radius: 12px;
            object-fit: cover;
            flex-shrink: 0;
            border: 1px solid #F2D0DC;
        }
        /* Nút tròn robot cầm kem góc phải */
        .robot-float-anchor {
            position: fixed;
            right: 20px;
            bottom: 20px;
            z-index: 999;
        }
        .robot-btn-wrap div.stButton > button {
            width: 68px !important;
            height: 68px !important;
            border-radius: 50% !important;
            background: linear-gradient(135deg, #FF6B98 0%, #E11D48 100%) !important;
            color: #FFFFFF !important;
            border: 3px solid #FFFFFF !important;
            box-shadow: 0 10px 24px rgba(225, 29, 72, 0.30) !important;
            font-size: 26px !important;
            padding: 0 !important;
        }
        .chat-panel {
            background: #FFFFFF;
            border: 1.5px solid #F0BFD0;
            border-radius: 20px;
            padding: 14px 18px;
            margin: 12px 0 18px 0;
        }
        .footer-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
            gap: 18px;
            background: #FFF4F7;
            border: 1.5px solid #F0C7D6;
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


def ask_gemini(prompt: str, api_key: str) -> str:
    client = genai.Client(api_key=api_key)
    history = [
        types.Content(
            role="user" if m["role"] == "user" else "model",
            parts=[types.Part.from_text(text=m["content"])],
        )
        for m in st.session_state.chat_messages[-8:]
    ]
    history.append(types.Content(role="user", parts=[types.Part.from_text(text=prompt)]))
    resp = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=history,
        config=types.GenerateContentConfig(system_instruction=build_store_context(), temperature=0.7),
    )
    return resp.text or "Bạn thử hỏi lại nhé!"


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
            f'<div style="font-weight:800;font-size:14px;">{item.get("name", "")}</div>'
            f'<div style="font-size:12px;color:#57413D;">Quy cách: {item.get("size", "")} · x{item.get("qty", 1)}</div>'
            f'</div>'
            f'<div style="font-weight:800;color:#BE123C;font-size:13.5px;">{format_vnd(line_price)}</div>'
            f'</div>'
        )

    st.markdown(
        f"""
        <div class="shopee-phone-wrap">
            <div class="shopee-header">
                <div style="font-size:12px;font-weight:700;opacity:0.95;">🧾 HÓA ĐƠN ĐIỆN TỬ · 2 ANH ZAI EXPRESS</div>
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
                <div style="display:flex;justify-content:space-between;font-size:13px;color:#059669;margin-top:4px;">
                    <span>Giảm giá ({order.get("promo") or "Không"})</span><b>-{format_vnd(order.get("discount", 0))}</b>
                </div>
                <hr style="border:none;border-top:1px dashed #FED7AA;margin:8px 0;">
                <div style="display:flex;justify-content:space-between;font-size:16px;font-weight:900;color:#BE123C;">
                    <span>Tổng thanh toán</span><span>{format_vnd(order.get("total", 0))}</span>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ==================== TOP BAR ====================
cart_count = sum(i["qty"] for i in st.session_state.cart)
b1, b2, b3, b4 = st.columns([2.2, 1, 0.9, 0.9], vertical_alignment="center")
with b1:
    search_q = st.text_input("Tìm kem", placeholder="Tìm vị kem... (Dâu, Matcha, Sầu riêng)", label_visibility="collapsed")
with b2:
    cart_pop = st.popover(f"🛒 Giỏ hàng ({cart_count})", use_container_width=True)
with b3:
    orders_pop = st.popover(f"📦 Đơn ({len(st.session_state.orders)})", use_container_width=True)
with b4:
    if st.button("🤖🍦 AI", use_container_width=True):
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
            st.error("Vui lòng nhập địa chỉ ship.")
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
        code = o.get("code", f"DON-{idx+1}")
        cust = o.get("customer", "Khách lẻ")
        mode = o.get("mode", "Ăn tại đây")
        total_o = o.get("total", 0)
        addr = o.get("address", "Tại quán")
        st.write(f"**{code}** · {cust} · {mode} · {format_vnd(total_o)}")
        st.caption(addr)
        if st.button("Xem hóa đơn", key=f"view_inv_{idx}", use_container_width=True):
            st.session_state.latest_receipt = o
            st.rerun()

# ==================== HÓA ĐƠN KIỂU SHOPEE (KHI VỪA ĐẶT) ====================
if st.session_state.latest_receipt:
    render_shopee_receipt(st.session_state.latest_receipt)
    _, c_btn, _ = st.columns([2, 1.4, 2])
    with c_btn:
        if st.button("Đóng hóa đơn", use_container_width=True):
            st.session_state.latest_receipt = None
            st.rerun()

# ==================== BANNER LỒNG ẢNH ====================
st.markdown(
    """
    <div class="hero-banner">
        <div>
            <span class="shop-kicker">ARTISANAL GELATO &amp; SWEETS</span>
            <div class="shop-name">🍦 CÂY CÀ-LEM CỦA 2 ANH ZAI</div>
            <div class="shop-tagline">Ngọt ngào từng muỗng · Mát lạnh từng giây</div>
            <div class="shop-desc">
                Gelato thủ công từ trái cây tươi, ít ngọt, đóng gói đá khô 15 phút.
                Phục vụ <b>Ăn tại đây</b> &amp; <b>Mang đi ship</b> · Hotline: <b>1900 6789</b>.
            </div>
            <div>
                <span class="badge-chip">🍓 24+ vị tươi</span>
                <span class="badge-chip">🎟️ Mã 2ANHZAI -15%</span>
                <span class="badge-chip">⏰ Giờ vàng 29K (14h–17h)</span>
            </div>
        </div>
        <div>
            <img class="hero-photo" src="https://images.unsplash.com/photo-1563805042-7684c019e1cb?auto=format&fit=crop&w=900&q=85" alt="Cây Cà-Lem Của 2 Anh Zai">
        </div>
    </div>
    <div class="promo-strip">🍦 ĐỒNG GIÁ 29K · 14:00 – 17:00 · Áp mã <b>2ANHZAI</b> giảm 15%</div>
    """,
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
    c_title.markdown(f"#### 🤖🍦 Chatbot Gemini AI · `{GEMINI_MODEL}`")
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
            reply = (auto_msg + "\n\n" if auto_msg else "") + "Chưa cấu hình `GEMINI_API_KEY` trong Secrets/env."
        else:
            try:
                reply = (auto_msg + "\n\n" if auto_msg else "") + ask_gemini(prompt, api_key)
            except Exception as exc:
                reply = f"Lỗi AI: `{exc}`"
        st.session_state.chat_messages.append({"role": "assistant", "content": reply})
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)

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

