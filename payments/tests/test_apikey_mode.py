from decimal import Decimal
from unittest import mock

from django.test import SimpleTestCase, override_settings

from payments import fawaterk

CFG = {"AUTH_MODE": "apikey", "CLIENT_ID": "", "CLIENT_SECRET": "", "API_KEY": "KEY123", "PROVIDER_KEY": "P",
       "TOKEN_URL": "x", "BASE_URL": "https://gw.test", "TIMEOUT": 5}


class R:
    status_code = 200

    def __init__(self, d):
        self.d = d

    def json(self):
        return self.d


class Order:
    customer_name, customer_email, customer_phone = "Marosh Bakery", "a@b.co", "01000000000"
    currency, amount, package_name, weeks = "EGP", Decimal("3000.00"), "Golden", 12
    public_id = "11111111-1111-1111-1111-111111111111"


@override_settings(FAWATERK=CFG)
class ApiKeyMode(SimpleTestCase):
    def test_create_uses_api_key_as_bearer_without_oauth(self):
        resp = R({"status": "success", "data": {"url": "https://pay/i/9", "invoiceId": 9, "invoiceKey": "k"}})
        with mock.patch("payments.fawaterk.requests.post", return_value=resp) as post:
            pay = fawaterk.create_payment(Order(), "https://s/ok", "https://s/fail")
        url = post.call_args.args[0]
        self.assertTrue(url.endswith("/api/v2/createInvoiceLink"))
        self.assertEqual(post.call_args.kwargs["headers"]["Authorization"], "Bearer KEY123")
        self.assertEqual(post.call_args.kwargs["json"]["cartTotal"], "3000.00")
        self.assertEqual((pay.invoice_id, pay.payment_url), ("9", "https://pay/i/9"))
        self.assertEqual(post.call_count, 1)   # no token request

    def test_status_paid_flag(self):
        with mock.patch("payments.fawaterk.requests.get", return_value=R({"status": "success", "data": {"paid": 1, "total": "3000.00", "currency": "EGP"}})):
            tx = fawaterk.get_transaction("9")
        self.assertEqual((tx.status, tx.amount, tx.currency), ("PAID", Decimal("3000.00"), "EGP"))
        with mock.patch("payments.fawaterk.requests.get", return_value=R({"data": {"paid": 0, "total": "3000"}})):
            self.assertEqual(fawaterk.get_transaction("9").status, "PENDING")

    def test_missing_key_is_clear_error(self):
        with override_settings(FAWATERK={**CFG, "API_KEY": ""}):
            with self.assertRaises(fawaterk.GatewayError):
                fawaterk.create_payment(Order(), "a", "b")
