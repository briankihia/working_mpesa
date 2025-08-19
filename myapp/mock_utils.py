import random
from datetime import datetime

def mpesa_stk_push(phone_number, amount):
    # Fake response like Safaricom would return
    return {
        "MerchantRequestID": f"FakeMerchant{random.randint(1000,9999)}",
        "CheckoutRequestID": f"ws_CO_{random.randint(1000,9999)}",
        "ResponseCode": "0",
        "ResponseDescription": "Success. Request accepted for processing",
        "CustomerMessage": f"STK push simulated for {phone_number} with amount {amount}"
    }

def simulate_callback(phone_number, amount, success=True):
    if success:
        return {
            "Body": {
                "stkCallback": {
                    "MerchantRequestID": "12345",
                    "CheckoutRequestID": "67890",
                    "ResultCode": 0,
                    "ResultDesc": "The service request is processed successfully.",
                    "CallbackMetadata": {
                        "Item": [
                            {"Name": "Amount", "Value": amount},
                            {"Name": "MpesaReceiptNumber", "Value": "XYZ12345"},
                            {"Name": "TransactionDate", "Value": int(datetime.now().strftime("%Y%m%d%H%M%S"))},
                            {"Name": "PhoneNumber", "Value": phone_number},
                        ]
                    }
                }
            }
        }
    else:
        return {
            "Body": {
                "stkCallback": {
                    "ResultCode": 1,
                    "ResultDesc": "The balance is insufficient for the transaction."
                }
            }
        }
