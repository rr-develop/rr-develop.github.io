import unittest

from shipping import shipping_fee


class BaselineTests(unittest.TestCase):
    def test_light_parcel(self):
        self.assertEqual(shipping_fee(0.5), 500)

    def test_middle_parcel(self):
        self.assertEqual(shipping_fee(3), 900)

    def test_heavy_parcel(self):
        self.assertEqual(shipping_fee(10), 1900)

    def test_express_surcharge(self):
        self.assertEqual(shipping_fee(3, express=True), 2400)


if __name__ == "__main__":
    unittest.main()
