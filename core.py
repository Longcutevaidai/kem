import re
import unicodedata
from datetime import datetime
from zoneinfo import ZoneInfo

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


ROLE_NAMES = {'guest':'Khách vãng lai','customer':'Khách hàng','staff':'Nhân viên','owner':'Chủ quán'}
STATUS_NAMES = {'pending':'Chờ xác nhận','confirmed':'Đã xác nhận','preparing':'Đang chuẩn bị','ready':'Sẵn sàng','completed':'Hoàn tất','cancelled':'Đã hủy'}
TRANSITIONS = {'pending':['confirmed','cancelled'],'confirmed':['preparing','cancelled'],'preparing':['ready','cancelled'],'ready':['completed','cancelled'],'completed':[],'cancelled':[]}

def now_local():
    return datetime.now(ZoneInfo('Asia/Ho_Chi_Minh'))

def local_time(value):
    try:
        return datetime.fromisoformat(value.replace('Z','+00:00')).astimezone(ZoneInfo('Asia/Ho_Chi_Minh')).strftime('%d/%m/%Y %H:%M')
    except (ValueError, AttributeError, TypeError):
        return str(value or '')

def format_vnd(amount):
    return f'{int(amount or 0):,}đ'.replace(',','.')

def size_labels(category):
    if category == 'Topping': return 'Phần nhỏ','Phần lớn'
    if category == 'Bánh Kem Lạnh': return '1 lát','2 lát'
    return '1 viên','2 viên'

def normalize(value):
    return ' '.join(re.sub(r'[^a-z0-9]+',' ',''.join(c for c in unicodedata.normalize('NFD',str(value).lower().replace('đ','d')) if not unicodedata.combining(c))).split())

def normalize_product(p):
    return {'id':p['id'],'name':p['name'],'category':p['category'],'desc':p.get('description',''),'price1':p['price_small'],'price2':p['price_large'],'rating':float(p.get('rating') or 0),'reviews':p.get('reviews_label',''),'image':p.get('image_url',''),'badge':p.get('badge','')}

def valid_image(value):
    value=str(value or '').strip()
    return value if value.startswith(('https://','http://')) else ''

def add_item(cart, product, size, qty=1):
    labels=size_labels(product['category'])
    if size not in labels or not isinstance(qty,int) or not 1<=qty<=99: return False
    price=product['price1'] if size==labels[0] else product['price2']
    for item in cart:
        if item['id']==product['id'] and item['size']==size:
            if item['qty']+qty>99: return False
            item.update(qty=item['qty']+qty,price=price,name=product['name'],image=product['image'])
            return True
    if len(cart)>=50: return False
    cart.append({'id':product['id'],'name':product['name'],'size':size,'qty':qty,'price':price,'image':product['image']})
    return True

def calculate(cart, promo, mode):
    subtotal=sum(int(x['price'])*int(x['qty']) for x in cart)
    discount=(subtotal*15+50)//100 if promo in PROMO_CODES else 0
    shipping=15000 if cart and mode=='Mang đi ship' and subtotal<100000 else 0
    return subtotal,discount,shipping,subtotal-discount+shipping

def reconcile_cart(cart, products):
    active={p['id']:p for p in products}; result=[]
    for x in cart:
        p=active.get(x['id'])
        if p and x['size'] in size_labels(p['category']):
            add_item(result,p,x['size'],x['qty'])
    return result

# Chỉ thực hiện yêu cầu rõ ràng. Không đoán món từ một từ chung hay câu hỏi.
def parse_add(text, products):
    norm=normalize(text)
    if not re.match(r'^(?:hay |ban |ai )?(?:them|cho minh|cho toi|lay|dat)\b',norm): return None
    if any(w in f' {norm} ' for w in (' khong ',' dung ',' neu ',' co the ',' bao nhieu ',' gia ',' duoc khong ',' hay la ',' hoac ',' roi ',' va ')) or '?' in text: return None
    aliases={1:['dau tay','dau'],2:['matcha'],3:['bo sau rieng','sau rieng'],4:['chocolate bi','chocolate','socola'],5:['xoai cat hoa loc','xoai'],6:['sua chua viet quat','viet quat'],7:['tiramisu'],8:['topping trai cay','topping']}
    matches=[]
    for p in products:
        seed=next((x for x in PRODUCTS if x['id']==p['id'] and normalize(x['name'])==normalize(p['name'])),None)
        terms=[normalize(p['name']),*(aliases.get(p['id'],[]) if seed else [])]
        if any(t and re.search(r'\b'+re.escape(t)+r'\b',norm) for t in terms): matches.append(p)
    if len(matches)!=1: return None
    p=matches[0]; small,large=size_labels(p['category'])
    # Chỉ tự thêm khi có quy cách tương ứng với danh mục, hoặc size nhỏ/lớn.
    is_large=bool(re.search(r'\b(?:'+re.escape(normalize(large))+r'|size lon)\b',norm))
    is_small=bool(re.search(r'\b(?:'+re.escape(normalize(small))+r'|size nho)\b',norm))
    if is_large==is_small: return None
    q=re.search(r'\b(\d+)\s*(?:ly|phan|suat|x)\b',norm)
    qty=int(q.group(1)) if q else 1
    if not 1<=qty<=99: return None
    return p,large if is_large else small,qty

def valid_phone(value):
    return bool(re.fullmatch(r'\+?[\d\s().-]+',value.strip()) and 8<=len(re.sub(r'\D','',value))<=15)
