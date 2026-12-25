import unittest
from decimal import Decimal
from calculations import basket_total, percentage_change, decimal_value

class CalculationTests(unittest.TestCase):
    def test_acceptance_total(self):
        r=basket_total([(1,2),(2,1)],{1:80,2:100})
        self.assertTrue(r["complete"])
        self.assertEqual(r["total"],Decimal("260.00"))
    def test_missing_price(self):
        r=basket_total([(1,2),(2,1)],{1:80,2:None})
        self.assertFalse(r["complete"])
        self.assertEqual(r["known_total"],Decimal("160.00"))
        self.assertEqual(r["missing"],[2])
    def test_change(self):
        self.assertEqual(percentage_change(260,286),Decimal("10.00"))
    def test_invalid_price(self):
        with self.assertRaises(ValueError): decimal_value("0","Цена")
if __name__=="__main__": unittest.main()
