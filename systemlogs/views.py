from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from django.db.models import Q
from django.utils.dateparse import parse_date

from .models import SystemLog
from .serializers import SystemLogSerializer
from userauth.permissions import IsAdmin
from utils.response import ok, error, ErrorCode
from utils.pagination import CustomPagination


class AdminLogListView(APIView):
    """系统日志列表"""
    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        queryset = SystemLog.objects.all().order_by('-created_at')

        # 搜索
        q = request.query_params.get('q')
        if q:
            queryset = queryset.filter(
                Q(user_name__icontains=q) |
                Q(target_name__icontains=q) |
                Q(details__icontains=q)
            )

        # 按操作类型筛选
        action = request.query_params.get('action')
        if action:
            queryset = queryset.filter(action=action)

        # 按用户角色筛选
        user_role = request.query_params.get('userRole')
        if user_role:
            queryset = queryset.filter(user_role=user_role)

        start_date = parse_date(request.query_params.get('startDate') or '')
        if start_date:
            queryset = queryset.filter(created_at__date__gte=start_date)

        end_date = parse_date(request.query_params.get('endDate') or '')
        if end_date:
            queryset = queryset.filter(created_at__date__lte=end_date)

        paginator = CustomPagination()
        page = paginator.paginate_queryset(queryset, request)
        serializer = SystemLogSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)
