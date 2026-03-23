"""
M-Pesa Daraja API helpers.
STK Push (C2B) for payments, B2C for refunds.
"""
import base64
import requests
from datetime import datetime
from django.conf import settings
import logging

import json

import requests
from django.shortcuts import render,redirect,get_object_or_404,HttpResponse
from requests.auth import HTTPBasicAuth

from bookings.credentials import MpesaAccessToken, LipanaMpesaPpassword
from bookings.models import *
from django.contrib import messages
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login

logger = logging.getLogger(__name__)

SANDBOX_URL = 'https://sandbox.safaricom.co.ke'
PROD_URL    = 'https://api.safaricom.co.ke'


def _base_url():
    return SANDBOX_URL if settings.MPESA_ENV == 'sandbox' else PROD_URL


def get_access_token():
    url = f'{_base_url()}/oauth/v1/generate?grant_type=client_credentials'
    resp = requests.get(
        url,
        auth=(settings.MPESA_CONSUMER_KEY, settings.MPESA_CONSUMER_SECRET),
        timeout=30
    )
    resp.raise_for_status()
    return resp.json()['access_token']


def _password():
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    raw = settings.MPESA_SHORTCODE + settings.MPESA_PASSKEY + timestamp
    return base64.b64encode(raw.encode()).decode(), timestamp


def stk(request):
    if request.method == "POST":
        phone = request.POST['phoneField']
        amount = request.POST['amount']
        access_token = MpesaAccessToken.validated_mpesa_access_token
        api_url = "https://sandbox.safaricom.co.ke/mpesa/stkpush/v1/processrequest"
        headers = {"Authorization": "Bearer %s" % access_token}
        request_data = {
            "BusinessShortCode": LipanaMpesaPpassword.Business_short_code,
            "Password": LipanaMpesaPpassword.decode_password,
            "Timestamp": LipanaMpesaPpassword.lipa_time,
            "TransactionType": "CustomerPayBillOnline",
            "Amount": amount,
            "PartyA": phone,
            "PartyB": LipanaMpesaPpassword.Business_short_code,
            "PhoneNumber": phone,
            "CallBackURL": "https://yourdomain.com/mpesa/callback",  # Update with your actual callback URL
            "AccountReference": "IntelliBus1",
            "TransactionDesc": "Appointment"
        }
        response = requests.post(api_url, json=request_data, headers=headers)

        response_data = response.json()
        transaction_id = response_data.get("CheckoutRequestID", "N/A")
        result_code = response_data.get("ResponseCode", "1")

        if result_code == "0":
            # STK push was sent successfully, but payment not yet confirmed
            # Save as Pending - will be updated by callback
            transaction = Payment(
                phone_number=phone,
                amount=amount,
                transaction_id=transaction_id,
                status="Pending"  # Changed from "Success" to "Pending"
            )
            transaction.save()

            context = {
                'success': True,
                'transaction_id': transaction_id,
                'amount': amount,
                'phone': phone
            }
            return render(request, 'payment_result.html', context)
        else:
            error_message = response_data.get("ResponseDescription", "Transaction failed")
            context = {
                'success': False,
                'error_message': error_message,
                'result_code': result_code,
                'amount': amount,
                'phone': phone
            }
            return render(request, '/home/koolkeed/Desktop/IntelliBus1/templates/passenger/confirm.html', context)

    return HttpResponse("Invalid Request method")


# Add this new callback function to handle M-Pesa callback
class JsonResponse:
    pass


def mpesa_callback(request):
    """
    Handles M-Pesa callback to update transaction status
    """
    if request.method == "POST":
        try:
            import json
            callback_data = json.loads(request.body)

            # Extract callback data
            result_code = callback_data.get('Body', {}).get('stkCallback', {}).get('ResultCode')
            checkout_request_id = callback_data.get('Body', {}).get('stkCallback', {}).get('CheckoutRequestID')

            # Find the transaction
            try:
                transaction = Payment.objects.get(transaction_id=checkout_request_id)

                if result_code == 0:
                    # Payment successful
                    transaction.status = "Success"

                    # Extract M-Pesa receipt number if available
                    callback_metadata = callback_data.get('Body', {}).get('stkCallback', {}).get('CallbackMetadata',
                                                                                                 {}).get('Item', [])
                    for item in callback_metadata:
                        if item.get('Name') == 'MpesaReceiptNumber':
                            transaction.mpesa_receipt = item.get('Value')
                            break
                else:
                    # Payment failed or cancelled
                    transaction.status = "Failed"

                transaction.save()

            except Payment.DoesNotExist:
                pass

        except Exception as e:
            print(f"Callback error: {str(e)}")

    # Always return success response to M-Pesa
    return JsonResponse({"ResultCode": 0, "ResultDesc": "Success"})