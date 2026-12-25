"""A pretend payment company (like Razorpay or Stripe).

The shop sends it the amount, and it says "approved".

GATEWAY_MODE tells it which mode to run in:
  live    -> real money, payments work
  sandbox -> test mode, every real card is declined

If someone deploys with GATEWAY_MODE=sandbox by mistake, nobody can pay.
That is one of the incidents we will break on purpose and let the AI find.
"""

import json
import os
import random
import time

from fastapi import FastAPI, HTTPException

MODE = os.getenv("GATEWAY_MODE", "live")
app = FastAPI(title="Payments")
print(json.dumps({"severity": "INFO", "message": f"payments starting, mode={MODE}"}), flush=True)


@app.post("/pay")
def pay(payment: dict) -> dict:
    time.sleep(random.uniform(0.05, 0.2))  # a real payment takes a moment
    if MODE != "live":
        msg = f"card declined: payments is in {MODE} mode, real cards are refused"
        print(json.dumps({"severity": "ERROR", "message": msg}), flush=True)
        raise HTTPException(402, "payment declined")
    return {"status": "approved", "amount": payment.get("amount")}
