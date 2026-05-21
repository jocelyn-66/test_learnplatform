from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from django.db.models import Q
from datetime import datetime, timedelta

from chapters.models import Lesson
from .models import BrowsingHistory, BrowsingHistorySettings
from courses.models import Course
from .serializers import (
    BrowsingHistoryRecordSerializer, BrowsingHistorySettingsSerializer,
    RecordHistorySerializer
)
from utils.response import ok, error, ErrorCode
from utils.pagination import CustomPagination


class HistoryListView(APIView):
    """浏览历史列表"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        # 检查是否启用历史记录
        try:
            settings = BrowsingHistorySettings.objects.get(user=request.user)
            if not settings.enabled:
                return ok({'items': [], 'total': 0, 'courseOptions': []})
        except BrowsingHistorySettings.DoesNotExist:
            pass

        queryset = BrowsingHistory.objects.filter(user=request.user)

        # 筛选条件
        target_type = request.query_params.get('type')
        if target_type and target_type != 'all':
            queryset = queryset.filter(target_type=target_type)

        course_id = request.query_params.get('courseId')
        if course_id and course_id != 'all':
            queryset = queryset.filter(course_id=course_id)

        q = request.query_params.get('q')
        if q:
            queryset = queryset.filter(
                Q(course_title__icontains=q) |
                Q(lesson_title__icontains=q)
            )

        since = request.query_params.get('since')
        if since:
            queryset = queryset.filter(visited_at__gte=since)

        until = request.query_params.get('until')
        if until:
            queryset = queryset.filter(visited_at__lte=until)

        queryset = queryset.order_by('-visited_at')

        # 分页
        paginator = CustomPagination()
        page = paginator.paginate_queryset(queryset, request)

        # 获取课程选项
        course_ids = BrowsingHistory.objects.filter(user=request.user).values_list('course_id', flat=True).distinct()
        courses = Course.objects.filter(id__in=course_ids)
        course_options = [{'id': str(c.id), 'title': c.title} for c in courses]

        serializer = BrowsingHistoryRecordSerializer(page, many=True)
        return ok({
            'items': serializer.data,
            'total': queryset.count(),
            'courseOptions': course_options
        })


class HistorySettingsView(APIView):
    """浏览历史设置"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            settings = BrowsingHistorySettings.objects.get(user=request.user)
            serializer = BrowsingHistorySettingsSerializer(settings)
            return ok(serializer.data)
        except BrowsingHistorySettings.DoesNotExist:
            return ok({'enabled': True, 'retentionDays': None})

    def put(self, request):
        enabled = request.data.get('enabled', True)
        retention_days = request.data.get('retentionDays')

        settings, created = BrowsingHistorySettings.objects.update_or_create(
            user=request.user,
            defaults={
                'enabled': enabled,
                'retention_days': retention_days
            }
        )

        return ok(BrowsingHistorySettingsSerializer(settings).data, '更新成功')


class RecordHistoryView(APIView):
    """记录浏览"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        # CamelCaseJSONParser 会将 camelCase 转换为 snake_case
        target_type = request.data.get('target_type') or request.data.get('targetType')
        course_id = request.data.get('course_id') or request.data.get('courseId')
        course_title = request.data.get('course_title') or request.data.get('courseTitle')
        lesson_id = request.data.get('lesson_id') or request.data.get('lessonId')
        lesson_title = request.data.get('lesson_title') or request.data.get('lessonTitle', '')

        if not course_id or not course_title:
            return error(ErrorCode.BAD_REQUEST, '参数错误')

        # 检查是否启用历史记录
        try:
            settings = BrowsingHistorySettings.objects.get(user=request.user)
            if not settings.enabled:
                return ok(message='历史记录已禁用')
        except BrowsingHistorySettings.DoesNotExist:
            pass

        try:
            course = Course.objects.get(pk=course_id)
        except Course.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '课程不存在')

        lesson = None
        if lesson_id:
            try:
                lesson = Lesson.objects.get(pk=lesson_id)
            except Lesson.DoesNotExist:
                pass

        BrowsingHistory.objects.create(
            user=request.user,
            target_type=target_type,
            course=course,
            course_title=course_title,
            lesson=lesson,
            lesson_title=lesson_title
        )

        return ok(message='记录成功')


class HistoryDetailView(APIView):
    """浏览历史详情"""
    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):
        try:
            history = BrowsingHistory.objects.get(pk=pk, user=request.user)
            history.delete()
            return ok(message='删除成功')
        except BrowsingHistory.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '记录不存在')


class ClearHistoryView(APIView):
    """清空历史"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        BrowsingHistory.objects.filter(user=request.user).delete()
        return ok(message='清空成功')
