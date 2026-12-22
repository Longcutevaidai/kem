import os
import re
import html
import io
import json
import hashlib
import uuid
from pathlib import Path
from datetime import date, timedelta

import streamlit as st
import pandas as pd
from supabase import create_client
try:
    from google import genai
    from google.genai import types
except ImportError:
    genai=types=None

from core import (CATEGORIES, PRODUCTS as SEED_PRODUCTS, PROMO_CODES, ROLE_NAMES,
                  STATUS_NAMES, TRANSITIONS, now_local, local_time, format_vnd,
                  size_labels, normalize, normalize_product, valid_image, add_item,
                  calculate, reconcile_cart, parse_add, valid_phone)
from chat_widget import render_chat

ROOT=Path(__file__).parent
GEMINI_MODEL='gemini-3.5-flash-lite'
st.set_page_config(page_title='Cây Cà-Lem Của 2 Anh Zai',page_icon='🍦',layout='wide',initial_sidebar_state='collapsed')
st.html('<style>'+ (ROOT/'style.css').read_text()+'</style>')
S=st.session_state

def setting(key,default=''):
    if os.getenv(key): return os.environ[key].strip()
    try: return str(st.secrets.get(key,default)).strip()
    except Exception: return default

def escape(v): return html.escape(str(v or ''),quote=True)
def stamp(): return now_local().strftime('%H:%M')
def initial_chat(): return [{'role':'assistant','content':'Chào bạn! Mình là trợ lý AI của Cây Cà-Lem Của 2 Anh Zai 🍦. Bạn muốn tìm vị kem nào hôm nay?','time':stamp()}]
for key,value in {'cart':[], 'promo_code':'','active_category':'Tất cả','latest_receipt':None,'chat_messages':initial_chat(),'chat_pending':None,'checkout_request':None,'page':'Cửa hàng','flash':None,'reset_promo':False}.items():
    S.setdefault(key,value)

def clear_private():
    for key in ('customer_name','ship_address','receiver_phone','promo_input','dining_mode','login_password','signup_password','signup_name','signup_email','login_email','receipt_select'):
        S.pop(key,None)
    S.update(cart=[],promo_code='',latest_receipt=None,chat_messages=initial_chat(),chat_pending=None,checkout_request=None,page='Cửa hàng')

def toast_next(text): S.flash=text; st.rerun()
if S.reset_promo:
    S.pop('promo_input',None); S.reset_promo=False
if S.flash:
    st.toast(S.flash); S.flash=None

# Một Supabase client riêng cho từng phiên; không dùng cache_resource chung giữa khách.
url,anon=setting('SUPABASE_URL'),setting('SUPABASE_ANON_KEY')
sb=None
if url and anon:
    try:
        if 'sb_client' not in S: S.sb_client=create_client(url,anon)
        sb=S.sb_client
    except Exception: st.error('Không khởi tạo được Supabase. Kiểm tra URL và publishable/anon key.')

user=None; role='guest'; profile_name=''
if sb:
    try:
        sess=sb.auth.get_session()
        if sess:
            user=sb.auth.get_user().user
            if user:
                row=sb.table('profiles').select('role,full_name').eq('id',user.id).single().execute().data
                role=row.get('role','customer'); profile_name=row.get('full_name','')
                if role not in ('customer','staff','owner'): role='customer'
    except Exception:
        # Fail closed: role chưa xác minh tuyệt đối không được vào trang quản trị.
        user=None; role='guest'
        st.warning('Phiên đăng nhập hoặc kết nối hồ sơ chưa sẵn sàng. Thử đăng nhập lại hoặc kiểm tra schema.')

# Không giữ hóa đơn quản trị nếu tài khoản/role đã thay đổi.
identity=(str(user.id) if user else None,role)
if S.get('last_identity')!=identity:
    S.latest_receipt=None
    if S.get('last_identity', (None, 'guest'))[0] and S.get('last_identity')[0]!=identity[0]:
        clear_private()
    S.last_identity=identity

st.html((ROOT/'banner.html').read_text())
nav1,nav2=st.columns([3,1.25],vertical_alignment='center')
with nav1:
    if user:
        st.markdown(f'**👤 {escape(profile_name or "Tài khoản")} · {ROLE_NAMES[role]}**')
    else: st.caption('Xem menu tự do · Đăng nhập để đặt hàng và lưu hóa đơn')
with nav2:
    with st.popover('👤 Tài khoản' if user else '🔐 Đăng nhập / Đăng ký',use_container_width=True):
        if not sb:
            st.info('Chưa cấu hình Supabase. Hiện tại chỉ có thể xem menu mẫu.')
        elif user:
            st.write(ROLE_NAMES[role]); st.caption(str(user.email or ''))
            if st.button('Đăng xuất',key='logout',use_container_width=True):
                try: sb.auth.sign_out()
                except Exception: pass
                S.pop('sb_client',None); clear_private(); toast_next('Đã đăng xuất.')
        else:
            login,signup=st.tabs(['Đăng nhập','Đăng ký'])
            with login:
                with st.form('login_form'):
                    email=st.text_input('Email',key='login_email'); password=st.text_input('Mật khẩu',type='password',key='login_password')
                    if st.form_submit_button('Đăng nhập',type='primary',use_container_width=True):
                        try:
                            result=sb.auth.sign_in_with_password({'email':email.strip(),'password':password})
                            if not result.session: raise RuntimeError('no session')
                            S.chat_messages=initial_chat(); S.chat_pending=None; S.latest_receipt=None; S.checkout_request=None
                            toast_next('Đăng nhập thành công.')
                        except Exception: st.error('Không đăng nhập được. Kiểm tra email, mật khẩu và xác nhận email.')
            with signup:
                with st.form('signup_form'):
                    name=st.text_input('Họ tên',max_chars=150,key='signup_name'); email=st.text_input('Email',key='signup_email'); password=st.text_input('Mật khẩu (ít nhất 8 ký tự)',type='password',key='signup_password')
                    if st.form_submit_button('Tạo tài khoản khách',use_container_width=True):
                        if not name.strip() or len(password)<8 or '@' not in email: st.warning('Nhập họ tên, email và mật khẩu ít nhất 8 ký tự.')
                        else:
                            try:
                                result=sb.auth.sign_up({'email':email.strip(),'password':password,'options':{'data':{'full_name':name.strip()}}})
                                if result.session: toast_next('Tạo tài khoản thành công.')
                                else: st.success('Đã gửi yêu cầu đăng ký. Xác nhận email nếu Supabase yêu cầu, rồi đăng nhập.')
                            except Exception: st.error('Không tạo được tài khoản. Kiểm tra email, mật khẩu hoặc cấu hình Auth.')

if role in ('staff','owner'):
    choices=['Cửa hàng','Quản lý đơn']+(['Sản phẩm','Nhân viên','Doanh thu'] if role=='owner' else [])
    if S.page not in choices: S.page='Cửa hàng'
    st.segmented_control('Khu vực làm việc',choices,key='page',selection_mode='single',label_visibility='collapsed')
else: S.page='Cửa hàng'
page=S.page or 'Cửa hàng'

# Menu thật luôn lấy từ DB; không hiển thị lại món đã ẩn khi DB trả danh sách rỗng.
products=SEED_PRODUCTS if not sb else []
menu_ready=False
if sb:
    try:
        products=[normalize_product(p) for p in sb.table('products').select('*').eq('is_active',True).order('id').execute().data]
        menu_ready=True
    except Exception: st.warning('Không tải được menu Supabase. Kiểm tra schema.sql và kết nối; đang khóa đặt hàng.')
else: st.caption('Chế độ xem thử · Chưa kết nối cơ sở dữ liệu, không tạo đơn thật.')
if menu_ready:
    refreshed=reconcile_cart(S.cart,products)
    if refreshed!=S.cart:
        S.cart=refreshed; st.warning('Giỏ đã cập nhật theo giá/món hiện có của quán. Vui lòng kiểm tra lại.')

# Truy vấn đơn + chi tiết qua RLS, dùng cùng dữ liệu cho lịch sử và hóa đơn.
def load_orders(own=False,limit=50,status=None):
    q=sb.table('orders').select('*,order_items(*)').order('created_at',desc=True)
    if own: q=q.eq('user_id',user.id)
    if status: q=q.eq('status',status)
    return q.limit(limit).execute().data

def receipt_data(order):
    return {'code':order['order_code'],'time':local_time(order.get('created_at')),'customer':order['customer_name'],'mode':order['fulfillment_mode'],'address':order.get('address') or 'Tại quán','phone':order.get('phone') or '', 'promo':order.get('promo_code') or '', 'status':order['status'],'subtotal':order['subtotal'],'discount':order['discount'],'shipping_fee':order.get('shipping_fee',0),'total':order['total'],'items':[{'name':x['product_name'],'size':x['size_label'],'price':x['unit_price'],'qty':x['quantity'],'image':x.get('image_url','')} for x in order.get('order_items',[])]}

def render_receipt(order):
    rows=[]
    for item in order['items']:
        image=valid_image(item['image']); img=f'<img src="{escape(image)}" alt="" loading="lazy">' if image else '<span aria-hidden="true">🍦</span>'
        rows.append(f'<div class="receipt-item">{img}<div class="receipt-item-info"><b>{escape(item["name"])}</b><small>{escape(item["size"])} · x{item["qty"]}</small><small>Đơn giá: {format_vnd(item["price"])}</small></div><strong>{format_vnd(item["qty"]*item["price"])}</strong></div>')
    st.html(f'''<div class="receipt-wrap"><div class="receipt-head"><div>🧾 HÓA ĐƠN ĐIỆN TỬ · 2 ANH ZAI EXPRESS</div><h3>{escape(STATUS_NAMES.get(order['status'],order['status']))}</h3><small>Mã đơn: <b>{escape(order['code'])}</b> · {escape(order['time'])}</small></div><div class="receipt-box"><div><b>Khách hàng:</b> {escape(order['customer'])}</div><div><b>Hình thức:</b> {escape(order['mode'])}</div><div><b>Địa chỉ:</b> {escape(order['address'])}</div><div><b>Số điện thoại:</b> {escape(order['phone'] or 'Không có')}</div></div><div class="receipt-box"><b>Sản phẩm đã đặt</b>{''.join(rows)}</div><div class="receipt-box totals"><div><span>Tạm tính</span><b>{format_vnd(order['subtotal'])}</b></div><div><span>Giảm giá ({escape(order['promo'] or 'Không')})</span><b>-{format_vnd(order['discount'])}</b></div><div><span>Phí giao hàng</span><b>{format_vnd(order['shipping_fee'])}</b></div><hr><div class="grand-total"><span>Tổng thanh toán</span><b>{format_vnd(order['total'])}</b></div></div></div>''')

def show_selected_receipt():
    if user and S.latest_receipt:
        render_receipt(S.latest_receipt)
        if st.button('Đóng hóa đơn',key='close_receipt'): S.latest_receipt=None; st.rerun()

# CỬA HÀNG: giữ nguyên bố cục banner, tìm kiếm, hai popover, danh mục, 4 cột menu.
if page=='Cửa hàng':
    cart_count=sum(x['qty'] for x in S.cart)
    search_col,cart_col,orders_col=st.columns([3,1.15,1],vertical_alignment='center')
    with search_col: search=st.text_input('Tìm kem',placeholder='Tìm vị kem... (Dâu, Matcha, Sầu riêng)',label_visibility='collapsed',key='product_search')
    with cart_col: cart_pop=st.popover(f'🛒 Giỏ hàng ({cart_count})',use_container_width=True)
    with orders_col: orders_pop=st.popover('📦 Đơn của tôi',use_container_width=True)
    with cart_pop:
        st.markdown('#### Giỏ hàng & Đặt món')
        if not user: st.info('Đăng nhập ở mục Tài khoản để lưu đơn hàng.')
        customer=st.text_input('Tên khách',value=profile_name,placeholder='VD: Minh Anh',key='customer_name',max_chars=150)
        mode=st.radio('Hình thức',['Ăn tại đây','Mang đi ship'],horizontal=True,key='dining_mode')
        address=phone=''
        if mode=='Mang đi ship':
            address=st.text_area('Địa chỉ nhận hàng *',height=85,key='ship_address',max_chars=500)
            phone=st.text_input('Số điện thoại nhận hàng *',key='receiver_phone',max_chars=25)
            st.caption('Phí giao đá khô 15.000đ · Miễn phí từ 100.000đ tiền món.')
        if not S.cart: st.info('Giỏ hàng đang trống.')
        for i,item in enumerate(list(S.cart)):
            a,b,c,d=st.columns([3.4,.8,.7,.8],vertical_alignment='center')
            a.write(f"**{item['name']}** ({item['size']})"); a.caption(format_vnd(item['qty']*item['price']))
            if b.button('−',key=f"minus_{item['id']}_{item['size']}"):
                if item['qty']>1: S.cart[i]['qty']-=1
                else: S.cart.pop(i)
                st.rerun()
            c.write(str(item['qty']))
            if d.button('+',key=f"plus_{item['id']}_{item['size']}",disabled=item['qty']>=99): S.cart[i]['qty']+=1; st.rerun()
        promo_input=st.text_input('Mã giảm giá',value=S.promo_code,placeholder='2ANHZAI / KEM29K',key='promo_input').strip().upper()
        if st.button('Áp mã',key='apply_promo',use_container_width=True):
            S.promo_code=promo_input if promo_input in PROMO_CODES else ''
            if S.promo_code: st.success('Đã áp dụng giảm 15%.')
            else: st.warning('Mã không hợp lệ hoặc đã bỏ mã.')
        if S.promo_code: st.caption(f'Mã đang áp dụng: {S.promo_code}')
        subtotal,discount,shipping,total=calculate(S.cart,S.promo_code,mode)
        st.write(f'Tạm tính: **{format_vnd(subtotal)}**'); st.write(f'Giảm giá: **-{format_vnd(discount)}**')
        if mode=='Mang đi ship': st.write(f'Phí giao hàng: **{format_vnd(shipping)}**')
        st.markdown(f'### Tổng thanh toán: {format_vnd(total)}')
        if st.button('Xác nhận đặt hàng',type='primary',use_container_width=True,disabled=not(user and S.cart and menu_ready)):
            if not customer.strip(): st.warning('Vui lòng nhập tên khách.')
            elif mode=='Mang đi ship' and (not address.strip() or not valid_phone(phone)): st.warning('Vui lòng nhập địa chỉ và số điện thoại hợp lệ.')
            else:
                payload={'customer_name':customer.strip(),'fulfillment_mode':mode,'address':address.strip() or None,'phone':phone.strip() or None,'promo_code':S.promo_code or None,'items':[{'product_id':x['id'],'size_label':x['size'],'quantity':x['qty']} for x in S.cart]}
                fingerprint=hashlib.sha256(json.dumps(payload,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
                if not S.checkout_request or S.checkout_request[0]!=fingerprint: S.checkout_request=(fingerprint,str(uuid.uuid4()))
                payload['request_id']=S.checkout_request[1]
                try:
                    result=sb.rpc('place_order',{'payload':payload}).execute().data
                    oid=result['id']; o=sb.table('orders').select('*,order_items(*)').eq('id',oid).eq('user_id',user.id).single().execute().data
                    S.latest_receipt=receipt_data(o); S.cart=[]; S.promo_code=''; S.checkout_request=None
                    S.reset_promo=True; toast_next('Đơn đã được lưu · Chờ quán xác nhận.')
                except Exception:
                    st.error('Chưa xác nhận được kết quả. Kiểm tra kết nối và thử lại cùng giỏ hàng; hệ thống chống tạo trùng đơn.')
    with orders_pop:
        st.markdown('#### Đơn của tôi')
        if not user: st.caption('Đăng nhập để xem lịch sử.')
        else:
            try:
                mine=load_orders(own=True,limit=50)
                if not mine: st.caption('Chưa có đơn hàng nào.')
                for o in mine:
                    st.write(f"**{o['order_code']}** · {format_vnd(o['total'])}")
                    st.caption(f"{STATUS_NAMES.get(o['status'],o['status'])} · {local_time(o['created_at'])}")
                    if st.button('Xem hóa đơn',key='receipt_'+o['id'],use_container_width=True): S.latest_receipt=receipt_data(o); st.rerun()
            except Exception: st.error('Không tải được lịch sử đơn. Thử lại sau.')
    show_selected_receipt()
    st.html('<div class="promo-strip">🍦 ĐỒNG GIÁ 29K · 14:00 – 17:00 · Áp mã <b>2ANHZAI</b> giảm 15%</div>')
    cols=st.columns(len(CATEGORIES))
    for i,cat in enumerate(CATEGORIES):
        if cols[i].button(cat,key=f'category_{i}',type='primary' if S.active_category==cat else 'secondary',use_container_width=True): S.active_category=cat;st.rerun()
    query=normalize(search)
    filtered=[p for p in products if (S.active_category=='Tất cả' or p['category']==S.active_category) and (not query or query in normalize(' '.join((p['name'],p['desc'],p['category']))))]
    if not filtered: st.info('Không tìm thấy món phù hợp. Bạn thử từ khóa khác nhé.')
    for start in range(0,len(filtered),4):
        for col,p in zip(st.columns(4),filtered[start:start+4]):
            with col:
                img=valid_image(p['image']); image=f'<img class="menu-img" src="{escape(img)}" alt="{escape(p["name"])}" loading="lazy">' if img else '<div class="menu-img" style="background:#FFE4EE;display:grid;place-items:center;font-size:44px">🍦</div>'
                badge=f'<span class="badge-chip">{escape(p["badge"])}</span>' if p['badge'] else '<span></span>'
                rating=f'⭐ {p["rating"]:.1f} ({escape(p["reviews"])})' if p['rating'] else 'Chưa có đánh giá'
                st.html(f'<div class="menu-card">{image}<div class="menu-meta">{badge}<span>{rating}</span></div><div class="menu-name">{escape(p["name"])}</div><div class="menu-desc">{escape(p["desc"])}</div><div class="menu-price">{format_vnd(p["price1"])} – {format_vnd(p["price2"])}</div></div>')
                labels=size_labels(p['category']); chosen=st.radio('Quy cách',labels,horizontal=True,key=f"size_{p['id']}",label_visibility='collapsed'); price=p['price1'] if chosen==labels[0] else p['price2']
                if st.button(f'Thêm · {format_vnd(price)}',key=f"add_product_{p['id']}",type='primary',use_container_width=True):
                    if add_item(S.cart,p,chosen): toast_next(f"Đã thêm {p['name']} ({chosen})")
                    else: st.warning('Giỏ đã đạt giới hạn số lượng.')

# QUẢN TRỊ: role lấy từ profiles thực; thao tác nhạy cảm còn được kiểm tra trong RPC/RLS.
elif page=='Quản lý đơn' and user and role in ('staff','owner'):
    st.subheader('📦 Quản lý đơn hàng')
    left,right=st.columns([3,1])
    status_filter=left.selectbox('Lọc trạng thái',['all']+list(STATUS_NAMES),format_func=lambda k:'Tất cả' if k=='all' else STATUS_NAMES[k])
    if right.button('↻ Làm mới',use_container_width=True): st.rerun()
    try:
        rows=load_orders(limit=100,status=None if status_filter=='all' else status_filter)
        if not rows: st.info('Chưa có đơn phù hợp.')
        for o in rows:
            status=o['status']
            with st.expander(f"{o['order_code']} · {STATUS_NAMES.get(status,status)} · {format_vnd(o['total'])}"):
                st.caption(local_time(o['created_at'])); st.write(f"Khách: {o['customer_name']} · {o['fulfillment_mode']}")
                if o['fulfillment_mode']=='Mang đi ship': st.write(f"Nhận hàng: {o.get('address','')} · {o.get('phone','')}")
                for x in o.get('order_items',[]): st.write(f"{x['product_name']} · {x['size_label']} × {x['quantity']} · {format_vnd(x['line_total'])}")
                transitions=TRANSITIONS.get(status,[])
                if transitions:
                    next_status=st.selectbox('Chuyển trạng thái',transitions,format_func=STATUS_NAMES.get,key='next_'+o['id'])
                    if st.button('Lưu trạng thái',key='status_'+o['id'],type='primary'):
                        try: sb.rpc('change_order_status',{'p_order_id':o['id'],'p_status':next_status}).execute(); toast_next('Đã cập nhật đơn hàng.')
                        except Exception: st.error('Không cập nhật được. Có thể đơn vừa được xử lý; hãy làm mới.')
                else: st.caption('Đây là trạng thái cuối của đơn.')
                if st.button('Xem hóa đơn đầy đủ',key='staff_receipt_'+o['id']): S.latest_receipt=receipt_data(o); st.rerun()
    except Exception: st.error('Không tải được danh sách đơn hàng.')
    show_selected_receipt()

elif page=='Sản phẩm' and user and role=='owner':
    st.subheader('🍨 Quản lý menu')
    try:
        all_products=sb.table('products').select('*').order('id').execute().data
        options={p['id']:p for p in all_products}
        selected=st.selectbox('Sản phẩm',['new']+list(options),format_func=lambda i:'＋ Thêm món mới' if i=='new' else options[i]['name']+(' · Đang bán' if options[i]['is_active'] else ' · Đã ẩn'))
        p=options.get(selected,{})
        with st.form('product_edit_'+str(selected)):
            name=st.text_input('Tên món',value=p.get('name',''),max_chars=100)
            cats=CATEGORIES[1:]; category=st.selectbox('Danh mục',cats,index=cats.index(p.get('category')) if p.get('category') in cats else 0)
            desc=st.text_area('Mô tả',value=p.get('description',''),max_chars=800)
            a,b=st.columns(2); price1=a.number_input('Giá phần nhỏ (đ)',min_value=0,max_value=2000000,value=int(p.get('price_small',30000)),step=1000); price2=b.number_input('Giá phần lớn (đ)',min_value=0,max_value=2000000,value=int(p.get('price_large',50000)),step=1000)
            image=st.text_input('URL ảnh (HTTPS/HTTP)',value=p.get('image_url',''),max_chars=1000)
            badge=st.text_input('Nhãn món',value=p.get('badge',''),max_chars=30)
            active=st.checkbox('Đang bán',value=p.get('is_active',True))
            if st.form_submit_button('Lưu sản phẩm',type='primary'):
                if not name.strip() or (image.strip() and not valid_image(image)) or price2<price1: st.warning('Nhập tên, URL hợp lệ và giá lớn không thấp hơn giá nhỏ.')
                else:
                    payload={'name':name.strip(),'category':category,'description':desc.strip(),'price_small':price1,'price_large':price2,'image_url':image.strip(),'badge':badge.strip(),'is_active':active}
                    try:
                        if selected=='new': sb.table('products').insert({**payload,'rating':0,'reviews_label':''}).execute()
                        else: sb.table('products').update(payload).eq('id',selected).execute()
                        toast_next('Đã lưu sản phẩm.')
                    except Exception: st.error('Không lưu được sản phẩm. Kiểm tra quyền và dữ liệu.')
        st.dataframe([{'Món':p['name'],'Danh mục':p['category'],'Giá nhỏ':format_vnd(p['price_small']),'Giá lớn':format_vnd(p['price_large']),'Hiển thị':p['is_active']} for p in all_products],use_container_width=True,hide_index=True)
    except Exception: st.error('Không tải được danh sách sản phẩm.')

elif page=='Nhân viên' and user and role=='owner':
    st.subheader('👥 Quản lý phân quyền')
    st.caption('Tài khoản mới mặc định là khách hàng. Chủ quán có thể cấp hoặc thu hồi quyền nhân viên; không cấp quyền Owner trong ứng dụng.')
    try:
        profiles=sb.table('profiles').select('id,full_name,role,created_at').order('created_at',desc=True).limit(500).execute().data
        term=normalize(st.text_input('Tìm họ tên hoặc ID',key='find_profile'))
        for p in profiles:
            if term and term not in normalize(p['full_name']+' '+p['id']): continue
            a,b,c=st.columns([3,2,1.3],vertical_alignment='center'); a.write(f"**{p['full_name'] or 'Chưa đặt tên'}**");a.caption(p['id'])
            b.write(ROLE_NAMES.get(p['role'],p['role']))
            if p['role']=='owner': c.caption('Được bảo vệ'); continue
            desired='staff' if p['role']=='customer' else 'customer'
            if c.button('Cấp Staff' if desired=='staff' else 'Thu hồi Staff',key='role_'+p['id'],use_container_width=True):
                try: sb.rpc('set_staff_role',{'p_user_id':p['id'],'p_role':desired}).execute(); toast_next('Đã cập nhật phân quyền.')
                except Exception: st.error('Không cập nhật được vai trò.')
    except Exception: st.error('Không tải được danh sách tài khoản.')

elif page=='Doanh thu' and user and role=='owner':
    st.subheader('📊 Doanh thu & Báo cáo')
    today=now_local().date()
    a,b=st.columns(2); start=a.date_input('Từ ngày',today-timedelta(days=29)); end=b.date_input('Đến ngày',today)
    if start>end: st.warning('Ngày bắt đầu phải trước hoặc bằng ngày kết thúc.')
    else:
        try:
            # Tải tất cả các trang trong thời gian đã chọn, giới hạn 20.000 để tránh quá tải.
            rows=[]; offset=0
            while offset<20000:
                batch=sb.table('orders').select('order_code,customer_name,fulfillment_mode,subtotal,discount,shipping_fee,total,status,created_at').gte('created_at',f'{start}T00:00:00+07:00').lt('created_at',f'{end+timedelta(days=1)}T00:00:00+07:00').order('created_at',desc=True).order('order_code').range(offset,offset+499).execute().data
                rows.extend(batch)
                if len(batch)<500: break
                offset+=500
            if len(rows)>=20000: st.warning('Báo cáo giới hạn 20.000 đơn; giảm khoảng ngày để xuất toàn bộ.')
            complete=[o for o in rows if o['status']=='completed']; cancelled=[o for o in rows if o['status']=='cancelled']
            a,b,c,d=st.columns(4); a.metric('Doanh thu hoàn tất',format_vnd(sum(o['total'] for o in complete))); b.metric('Đơn hàng',len(rows)); c.metric('Đã hoàn tất',len(complete));d.metric('Đã hủy',len(cancelled))
            st.caption('Doanh thu chỉ từ đơn hoàn tất, gồm phí giao hàng sau chiết khấu; chưa trừ chi phí kinh doanh.')
            if rows:
                df=pd.DataFrame([{'Mã đơn':o['order_code'],'Khách hàng':o['customer_name'],'Hình thức':o['fulfillment_mode'],'Tạm tính':o['subtotal'],'Giảm giá':o['discount'],'Phí giao':o['shipping_fee'],'Tổng tiền':o['total'],'Trạng thái':STATUS_NAMES.get(o['status'],o['status']),'Thời gian':local_time(o['created_at'])} for o in rows])
                if complete:
                    daily={}
                    for o in complete:
                        day=local_time(o['created_at']).split(' ')[0];daily[day]=daily.get(day,0)+o['total']
                    trend=pd.DataFrame({'Ngày':list(daily),'Doanh thu (đ)':list(daily.values())});trend['Ngày']=pd.to_datetime(trend['Ngày'],format='%d/%m/%Y');st.bar_chart(trend.sort_values('Ngày'),x='Ngày',y='Doanh thu (đ)')
                st.dataframe(df,use_container_width=True,hide_index=True)
                safe=df.copy()
                for col in safe.select_dtypes(include='object').columns:
                    safe[col]=safe[col].map(lambda v:"'"+v if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')) else v)
                buf=io.BytesIO(); safe.to_excel(buf,index=False,engine='openpyxl')
                st.download_button('⬇ Tải báo cáo Excel',buf.getvalue(),file_name=f'bao_cao_{start}_{end}.xlsx',mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',use_container_width=True)
            else: st.info('Chưa có đơn trong khoảng thời gian này.')
        except Exception: st.error('Không tạo được báo cáo. Kiểm tra kết nối hoặc chọn khoảng ngày nhỏ hơn.')

st.html((ROOT/'footer.html').read_text())

# GEMINI: không đưa thông tin nhận hàng, tài khoản, mật khẩu hoặc dữ liệu quản trị vào system prompt.
def append_chat(role,content):
    S.chat_messages=(S.chat_messages+[{'role':role,'content':str(content)[:6000],'time':stamp()}])[-100:]

def fallback_answer(prompt):
    q=normalize(prompt)
    if any(w in q for w in ['khuyen mai','uu dai','ma giam','29k']): return 'Quán có mã 2ANHZAI và KEM29K giảm 15%. Giờ vàng 29K từ 14:00–17:00; bạn xác nhận món áp dụng với quán nhé.'
    if any(w in q for w in ['ship','giao','van chuyen']): return 'Giao đá khô: phí 15.000đ, miễn phí khi tạm tính tiền món từ 100.000đ. Chọn Mang đi ship trong giỏ hàng.'
    if any(w in q for w in ['dat hang','dat mon','gio hang']): return 'Chọn quy cách, bấm Thêm vào giỏ, đăng nhập, chọn Ăn tại đây hoặc Mang đi ship, rồi Xác nhận đặt hàng.'
    for p in products:
        names=[normalize(p['name'])]+[w for w in normalize(p['name']).split() if len(w)>=4 and w not in ('gelato','trai','dung','khong','biet')]
        if any(re.search(r'\b'+re.escape(n)+r'\b',q) for n in names):
            small,large=size_labels(p['category']);return f"{p['name']} — {p['desc']}\n{small}: {format_vnd(p['price1'])}; {large}: {format_vnd(p['price2'])}."
    if not products:return 'Menu hiện chưa tải được. Bạn thử lại khi cửa hàng kết nối nhé.'
    return 'Bạn có thể thử '+', '.join(p['name'] for p in products[:3])+'. Nếu muốn thêm vào giỏ, hãy nêu rõ tên món và quy cách.'

def ask_gemini():
    key=setting('GEMINI_API_KEY')
    if not key or not genai: raise RuntimeError('gemini_not_configured')
    menu='\n'.join(f"- {p['name']} · {p['desc']} · {size_labels(p['category'])[0]} {format_vnd(p['price1'])} / {size_labels(p['category'])[1]} {format_vnd(p['price2'])}" for p in products) or 'Menu đang không có dữ liệu.'
    cart='\n'.join(f"- {x['name']} · {x['size']} × {x['qty']}" for x in S.cart) or 'Trống'
    instruction=f'''Bạn là trợ lý tư vấn Cây Cà-Lem Của 2 Anh Zai. Trả lời tiếng Việt, ngắn gọn, thân thiện. Chỉ tư vấn dựa trên menu. Không tự bịa món, giá hay xác nhận thao tác thành công. Nếu hỏi thêm món nhưng không nêu rõ quy cách, yêu cầu khách chọn. Đặt đơn cần đăng nhập và xác nhận giỏ. Mã 2ANHZAI, KEM29K giảm 15%. Giờ vàng 29K 14:00–17:00: khách cần xác nhận món áp dụng, chưa tự áp giá. Phí giao 15.000đ hoặc miễn phí từ 100.000đ tạm tính. Hotline 1900 6789.\nMENU:\n{menu}\nGIỎ HÀNG:\n{cart}'''
    history=[m for m in S.chat_messages if m['role'] in ('user','assistant','local')][-10:]
    # Không lặp prompt: tin user đã được append trước khi gọi Gemini.
    while history and history[0]['role']!='user': history=history[1:]
    # Gộp tin liên tiếp cùng role để giữ đúng dãy user/model.
    turns=[]
    for m in history:
        role='user' if m['role']=='user' else 'model'
        if turns and turns[-1][0]==role: turns[-1][1]+='\n'+m['content']
        else: turns.append([role,m['content']])
    contents=[types.Content(role=r,parts=[types.Part.from_text(text=t)]) for r,t in turns]
    ai=genai.Client(api_key=key,http_options=types.HttpOptions(timeout=25000))
    try:
        response=ai.models.generate_content(model=setting('GEMINI_MODEL',GEMINI_MODEL),contents=contents,config=types.GenerateContentConfig(system_instruction=instruction,temperature=.6,max_output_tokens=700))
        return response.text or 'Mình chưa trả lời được câu hỏi này. Bạn thử hỏi lại nhé!'
    finally:
        if hasattr(ai,'close'): ai.close()

# Hai pha: gửi -> render tin + typing -> xử lý API -> render reply. Không tự thêm đơn.
if page=='Cửa hàng':
    prompt=render_chat(S.chat_messages,busy=bool(S.chat_pending))
    if isinstance(prompt,str) and prompt.strip() and not S.chat_pending:
        clean=prompt.strip()[:800];append_chat('user',clean);S.chat_pending=clean;st.rerun()
    if S.chat_pending:
        current=S.chat_pending
        try:
            action=parse_add(current,products) if menu_ready else None
            if action:
                p,size,qty=action
                if add_item(S.cart,p,size,qty):
                    append_chat('system',f"Đã thêm {p['name']} · {size} × {qty} vào giỏ. Chưa đặt đơn; bạn cần xác nhận trong giỏ.")
                else: append_chat('system','Không thể thêm số lượng này vào giỏ. Kiểm tra giới hạn số lượng.')
            else:
                try: append_chat('assistant',ask_gemini())
                except Exception:
                    append_chat('system','Gemini chưa sẵn sàng. Đang dùng tư vấn menu nội bộ.')
                    append_chat('local',fallback_answer(current))
        finally: S.chat_pending=None
        st.rerun()
