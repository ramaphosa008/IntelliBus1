from rest_framework import viewsets, permissions
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import serializers as drf_serializers
from django.utils import timezone

from .models import Refund
import logging

logger = logging.getLogger(__name__)


class RefundSerializer(drf_serializers.ModelSerializer):
    class Meta:
        model  = Refund
        fields = ['id', 'booking', 'amount', 'refund_percent', 'phone',
                  'mpesa_code', 'status', 'reason', 'created_at', 'completed_at']
        read_only_fields = fields


class RefundViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class   = RefundSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Refund.objects.filter(
            booking__passenger=self.request.user
        ).order_by('-created_at')


class MpesaB2CResultView(APIView):
    """Safaricom posts B2C result here after processing."""
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        data   = request.data
        result = data.get('Result', {})
        code   = result.get('ResultCode')
        conv_id = result.get('ConversationID', '')

        try:
            refund = Refund.objects.get(conversation_id=conv_id)
        except Refund.DoesNotExist:
            logger.warning(f'B2C result for unknown ConversationID: {conv_id}')
            return Response({'ResultCode': 0, 'ResultDesc': 'Accepted'})

        if str(code) == '0':
            # Success — extract transaction ID from result parameters
            params = {
                p['Key']: p['Value']
                for p in result.get('ResultParameters', {}).get('ResultParameter', [])
            }
            refund.mpesa_code   = params.get('TransactionReceipt', '')
            refund.status       = 'completed'
            refund.completed_at = timezone.now()
            refund.save()
            logger.info(f'Refund {refund.id} completed: {refund.mpesa_code}')
        else:
            refund.status = 'failed'
            refund.save()
            logger.error(f'B2C failed for refund {refund.id}, code: {code}')

        return Response({'ResultCode': 0, 'ResultDesc': 'Accepted'})


class MpesaB2CTimeoutView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        logger.warning(f'B2C timeout: {request.data}')
        return Response({'ResultCode': 0, 'ResultDesc': 'Accepted'})
