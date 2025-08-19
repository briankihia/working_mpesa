import json
import requests
import base64
import datetime
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.conf import settings
from .models import User


# === Utility Functions ===
def get_access_token():
    """
    Generate OAuth access token from Safaricom API
    """
    # Debugging: Log the MPESA_MODE value
    print(f"MPESA_MODE: {settings.MPESA_MODE}")

    if settings.MPESA_MODE == "real":
        oauth_url = "https://api.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials"
    else:
        oauth_url = "https://sandbox.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials"

    try:
        # Debugging: Log the selected URL and credentials
        print(f"Using OAuth URL: {oauth_url}")
        print(f"Consumer Key: {settings.MPESA_CONSUMER_KEY}")
        print(f"Consumer Secret: {settings.MPESA_CONSUMER_SECRET}")

        # Send the request
        response = requests.get(oauth_url, auth=(settings.MPESA_CONSUMER_KEY, settings.MPESA_CONSUMER_SECRET))

        # Debugging: Log the response status and content
        print(f"Response Status Code: {response.status_code}")
        print(f"Response Content: {response.text}")

        response.raise_for_status()  # Raise an error for HTTP status codes 4xx/5xx

        return response.json()["access_token"]
    except requests.exceptions.HTTPError as http_err:
        # Log the response content for debugging
        error_message = f"HTTP error occurred: {http_err}, Response: {response.text}"
        print(error_message)
        raise Exception(error_message)
    except KeyError:
        # Handle missing access_token in the response
        error_message = f"Access token not found in response: {response.text}"
        print(error_message)
        raise Exception(error_message)
    except Exception as e:
        # Catch any other exceptions
        print(f"An error occurred: {str(e)}")
        raise


def generate_password():
    """
    Generate base64-encoded password: Shortcode + Passkey + Timestamp
    """
    timestamp = datetime.datetime.now().strftime("%Y%m%d%H%M%S")
    data_to_encode = settings.MPESA_SHORTCODE + settings.MPESA_PASSKEY + timestamp
    password = base64.b64encode(data_to_encode.encode()).decode("utf-8")
    return password, timestamp


def activate_subscription(user, amount):
    # In real app, update subscription record in DB
    print(f"[+] Activated subscription for {user.phone_number} with amount {amount}")


# === Views ===
def initiate_payment(request):
    phone_number = request.GET.get("phone_number")
    amount = request.GET.get("amount")

    if not phone_number or not amount:
        return JsonResponse({"error": "Phone number and amount are required"}, status=400)

    # Select correct STK push URL
    if settings.MPESA_MODE == "real":
        stk_url = "https://api.safaricom.co.ke/mpesa/stkpush/v1/processrequest"
    else:
        stk_url = "https://sandbox.safaricom.co.ke/mpesa/stkpush/v1/processrequest"

    try:
        # Get access token
        access_token = get_access_token()

        # Generate password + timestamp
        password, timestamp = generate_password()

        # Prepare payload
        payload = {
            "BusinessShortCode": settings.MPESA_SHORTCODE,
            "Password": password,
            "Timestamp": timestamp,
            "TransactionType": "CustomerPayBillOnline",
            "Amount": int(amount),
            "PartyA": phone_number,  # customer phone number
            "PartyB": settings.MPESA_SHORTCODE,
            "PhoneNumber": phone_number,
            "CallBackURL": settings.MPESA_CALLBACK_URL,
            "AccountReference": "Subscription",
            "TransactionDesc": "Payment for subscription"
        }

        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json"
        }

        # Send STK Push request
        response = requests.post(stk_url, json=payload, headers=headers)
        response.raise_for_status()
        response_data = response.json()

        return JsonResponse(response_data)

    except requests.exceptions.HTTPError as http_err:
        return JsonResponse({'error': f'HTTP error occurred: {http_err}'}, status=500)
    except requests.exceptions.RequestException as req_err:
        return JsonResponse({'error': f'Request error occurred: {req_err}'}, status=500)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@csrf_exempt
@require_POST  # Ensure only POST requests are allowed
def mpesa_callback(request):
    try:
        data = json.loads(request.body)  # Attempt to parse JSON
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON payload"}, status=400)

    result_code = data.get("Body", {}).get("stkCallback", {}).get("ResultCode")
    result_desc = data.get("Body", {}).get("stkCallback", {}).get("ResultDesc")

    if result_code == 0:  # Payment successful
        try:
            items = data["Body"]["stkCallback"]["CallbackMetadata"]["Item"]
            amount = items[0]["Value"]
            phone_number = items[-1]["Value"]
        except Exception:
            phone_number, amount = "Unknown", 0

        try:
            user = User.objects.get(phone_number=phone_number)
            activate_subscription(user, amount)
        except User.DoesNotExist:
            return JsonResponse({"status": "Payment successful but user not found"})

        return JsonResponse({"status": "Payment successful and subscription activated"})

    return JsonResponse({"status": "Payment failed", "description": result_desc})


def test_payment_page(request):
    return HttpResponse("""
        <html>
        <head><title>Test M-Pesa Payment</title></head>
        <body>
            <h2>Test M-Pesa STK Push</h2>
            <form method="get" action="/pay/">
                <label>Phone Number:</label>
                <input type="text" name="phone_number" placeholder="2547XXXXXXXX" required><br><br>

                <label>Amount:</label>
                <input type="number" name="amount" placeholder="10" required><br><br>

                <button type="submit">Pay</button>
            </form>
        </body>
        </html>
    """)


# Extra endpoint for offline mock testing
def test_mock_callback(request):
    from .mock_utils import simulate_callback
    if settings.MPESA_MODE == "mock":
        phone = request.GET.get("phone_number", "254700000000")
        amount = int(request.GET.get("amount", "10"))
        data = simulate_callback(phone, amount, success=True)
        return JsonResponse(data)
    return JsonResponse({"error": "Only available in mock mode"})
