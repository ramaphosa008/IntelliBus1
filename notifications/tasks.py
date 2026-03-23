from celery import shared_task
import logging
logger = logging.getLogger(__name__)

@shared_task
def send_sms(phone, message):
    """
    Send SMS via Africa's Talking API.
    Wired up fully in Day 2 with AT credentials.
    """
    from django.conf import settings
    try:
        import africastalking
        africastalking.initialize(settings.AT_USERNAME, settings.AT_API_KEY)
        sms = africastalking.SMS
        response = sms.send(message, [phone])
        logger.info(f"SMS sent to {phone}: {response}")
        return response
    except Exception as e:
        logger.error(f"SMS failed to {phone}: {e}")
        # Don't raise — SMS failure should not break booking flow
