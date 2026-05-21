from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from django.db.models import Q

from .models import Notification
from .serializers import (
    NotificationSerializer, BatchDeleteNotificationsSerializer
)
from utils.response import ok, error, ErrorCode
from utils.pagination import CustomPagination


class NotificationListView(APIView):
    """通知列表"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        queryset = Notification.objects.filter(user=request.user).order_by('-created_at')

        paginator = CustomPagination()
        page = paginator.paginate_queryset(queryset, request)
        serializer = NotificationSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)


class MarkNotificationReadView(APIView):
    """标记通知已读"""
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        try:
            notification = Notification.objects.get(pk=pk, user=request.user)
            notification.read = True
            notification.save()
            return ok(message='标记成功')
        except Notification.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '通知不存在')


class MarkAllNotificationsReadView(APIView):
    """标记全部已读"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        Notification.objects.filter(user=request.user, read=False).update(read=True)
        return ok(message='全部已读')


class NotificationDetailView(APIView):
    """通知详情"""
    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):
        try:
            notification = Notification.objects.get(pk=pk, user=request.user)
            notification.delete()
            return ok({'success': True}, '删除成功')
        except Notification.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '通知不存在')


class BatchDeleteNotificationsView(APIView):
    """批量删除通知"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        ids = request.data.get('ids', [])
        Notification.objects.filter(id__in=ids, user=request.user).delete()
        return ok({'success': True}, '删除成功')
