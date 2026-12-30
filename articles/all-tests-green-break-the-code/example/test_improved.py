import unittest

from shipping import shipping_fee


class ImprovedTests(unittest.TestCase):
    def test_light_parcel(self):
        self.assertEqual(shipping_fee(0.5), 500)

    def test_middle_parcel(self):
        self.assertEqual(shipping_fee(3), 900)

    def test_heavy_parcel(self):
        self.assertEqual(shipping_fee(10), 1900)

    def test_express_surcharge(self):
        self.assertEqual(shipping_fee(3, express=True), 2400)

    def test_zero_weight_rejected(self):
        with self.assertRaises(ValueError):
            shipping_fee(0)

    def test_negative_weight_rejected(self):
        with self.assertRaises(ValueError):
            shipping_fee(-1)

    def test_one_kg_is_still_light(self):
        self.assertEqual(shipping_fee(1), 500)

    def test_two_kg_is_middle(self):
        self.assertEqual(shipping_fee(2), 900)

    def test_five_kg_is_still_middle(self):
        self.assertEqual(shipping_fee(5), 900)

    def test_six_kg_is_heavy(self):
        self.assertEqual(shipping_fee(6), 1100)


if __name__ == "__main__":
    unittest.main()
