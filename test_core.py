import unittest
from core import *

class CoreTests(unittest.TestCase):
    def test_sizes(self):
        self.assertEqual(size_labels('Topping'),('Phần nhỏ','Phần lớn'))
        self.assertEqual(size_labels('Bánh Kem Lạnh'),('1 lát','2 lát'))
        self.assertEqual(size_labels('Kem Trái Cây'),('1 viên','2 viên'))
    def test_cart(self):
        cart=[]
        self.assertTrue(add_item(cart,PRODUCTS[0],'1 viên'))
        self.assertTrue(add_item(cart,PRODUCTS[0],'1 viên',2))
        self.assertEqual(cart[0]['qty'],3)
        self.assertFalse(add_item(cart,PRODUCTS[0],'1 lát'))
        self.assertFalse(add_item(cart,PRODUCTS[0],'1 viên',99))
        self.assertTrue(add_item(cart,PRODUCTS[0],'2 viên'))
        self.assertEqual(len(cart),2)
    def test_totals(self):
        cart=[]; add_item(cart,PRODUCTS[0],'1 viên')
        self.assertEqual(calculate(cart,'2ANHZAI','Mang đi ship'),(35000,5250,15000,44750))
        add_item(cart,PRODUCTS[0],'1 viên',2)
        self.assertEqual(calculate(cart,'KEM29K','Mang đi ship'),(105000,15750,0,89250))
        self.assertEqual(calculate([], '2ANHZAI','Mang đi ship'),(0,0,0,0))
    def test_reconcile(self):
        cart=[];add_item(cart,PRODUCTS[0],'1 viên');add_item(cart,PRODUCTS[1],'2 viên')
        update=[{**PRODUCTS[0],'price1':37000}]
        self.assertEqual(reconcile_cart(cart,update)[0]['price'],37000)
        self.assertEqual(len(reconcile_cart(cart,update)),1)
    def test_search(self):
        self.assertEqual(normalize('Kem Dâu Tây Đà Lạt'),'kem dau tay da lat')
    def test_ai_explicit_add(self):
        self.assertEqual(parse_add('Thêm matcha 2 viên',PRODUCTS)[1:],('2 viên',1))
        self.assertEqual(parse_add('Thêm 2 ly dâu 1 viên',PRODUCTS)[1:],('1 viên',2))
        self.assertIsNone(parse_add('Thêm matcha',PRODUCTS))
        self.assertIsNone(parse_add('Thêm matcha 1 viên và dâu 2 viên',PRODUCTS))
        self.assertIsNone(parse_add('Đặt matcha 2 viên giá bao nhiêu?',PRODUCTS))
        self.assertIsNone(parse_add('Không thêm matcha 2 viên',PRODUCTS))
        self.assertIsNone(parse_add('Thêm dâu 1 viên',[{**PRODUCTS[0],'name':'Vanilla'}]))
    def test_phone(self):
        self.assertTrue(valid_phone('0901234567'))
        self.assertTrue(valid_phone('+84 901 234 567'))
        self.assertFalse(valid_phone('hello'))
        self.assertFalse(valid_phone('123'))

if __name__=='__main__': unittest.main()
