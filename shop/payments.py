"""Mock payment provider (think Razorpay/Stripe). Approves every payment after a short delay."""

import random
import time

from fastapi import FastAPI

app = FastAPI(title="Payments")


@app.post("/pay")
def pay(payment: dict) -> dict:
    time.sleep(random.uniform(0.05, 0.2))
    return {"status": "approved", "amount": payment.get("amount")}
