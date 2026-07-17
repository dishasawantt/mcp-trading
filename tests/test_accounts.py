import random
import unittest
from unittest.mock import patch

from accounts import Account, INITIAL_BALANCE, SPREAD


class TestAccount(unittest.TestCase):
    def setUp(self):
        self.account = Account(
            name="test",
            balance=INITIAL_BALANCE,
            strategy="test strategy",
            holdings={},
            transactions=[],
            portfolio_value_time_series=[],
        )

    @patch("accounts.get_share_price", return_value=100.0)
    def test_buy_shares_reduces_balance(self, _mock_price):
        self.account.buy_shares("AAPL", 10, "test buy")
        expected_cost = 100.0 * (1 + SPREAD) * 10
        self.assertAlmostEqual(self.account.balance, INITIAL_BALANCE - expected_cost)
        self.assertEqual(self.account.holdings["AAPL"], 10)

    @patch("accounts.get_share_price", return_value=100.0)
    def test_sell_shares_increases_balance(self, _mock_price):
        self.account.buy_shares("AAPL", 10, "test buy")
        balance_after_buy = self.account.balance
        self.account.sell_shares("AAPL", 5, "test sell")
        expected_proceeds = 100.0 * (1 - SPREAD) * 5
        self.assertAlmostEqual(self.account.balance, balance_after_buy + expected_proceeds)
        self.assertEqual(self.account.holdings["AAPL"], 5)

    def test_deposit_increases_balance(self):
        self.account.deposit(500)
        self.assertEqual(self.account.balance, INITIAL_BALANCE + 500)

    def test_withdraw_decreases_balance(self):
        self.account.withdraw(1000)
        self.assertEqual(self.account.balance, INITIAL_BALANCE - 1000)

    def test_insufficient_funds_raises(self):
        with self.assertRaises(ValueError):
            self.account.withdraw(INITIAL_BALANCE + 1)


class TestMarketFallback(unittest.TestCase):
    @patch.dict("os.environ", {}, clear=True)
    @patch("market.polygon_api_key", None)
    def test_get_share_price_random_fallback(self):
        from market import get_share_price

        price = get_share_price("AAPL")
        self.assertGreaterEqual(price, 1)
        self.assertLessEqual(price, 100)


if __name__ == "__main__":
    unittest.main()
