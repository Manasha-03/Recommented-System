"""Simulated payment gateway (demo only - no real money, no card data stored).
Swap `process_payment` for Razorpay/Stripe SDK calls in production."""
import re, uuid
from datetime import datetime
from .database import utcnow


def luhn_ok(number: str) -> bool:
    digits = [int(d) for d in number if d.isdigit()]
    if len(digits) < 13:
        return False
    total = 0
    for i, d in enumerate(reversed(digits)):
        if i % 2:
            d = d * 2 - 9 if d * 2 > 9 else d * 2
        total += d
    return total % 10 == 0


def process_payment(p, amount):
    """Returns (ok, message, reference)."""
    m = p.method
    if m == "card":
        num = re.sub(r"\D", "", p.card_number)
        if not luhn_ok(num):
            return False, "Invalid card number", ""
        mm = re.match(r"^(\d{2})/(\d{2})$", p.card_expiry.strip())
        if not mm or not 1 <= int(mm.group(1)) <= 12:
            return False, "Expiry must be MM/YY", ""
        year, month = 2000 + int(mm.group(2)), int(mm.group(1))
        now = utcnow()
        if (year, month) < (now.year, now.month):
            return False, "Card has expired", ""
        if not re.match(r"^\d{3,4}$", p.card_cvv):
            return False, "Invalid CVV", ""
        if num.endswith("0002"):  # test card that always declines
            return False, "Card declined by bank (test decline card)", ""
    elif m == "upi":
        if not re.match(r"^[\w.\-]{2,}@[a-zA-Z]{2,}$", p.upi_id.strip()):
            return False, "Enter a valid UPI ID like name@bank", ""
    elif m == "netbanking":
        if not p.bank:
            return False, "Select a bank", ""
    elif m != "cod":
        return False, "Unsupported payment method", ""
    return True, "Payment successful", f"SSA-{uuid.uuid4().hex[:10].upper()}"
