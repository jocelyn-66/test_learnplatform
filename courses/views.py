from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.db.models import Q
from django.shortcuts import get_object_or_404
import uuid

from .models import Course, CourseCategory, CourseJoinRecord
from chapters.models import Chapter, Lesson
from .serializers import (
    CourseSummarySerializer, CourseDetailSerializer, CourseAccessSerializer,
    CreateCourseSerializer, UpdateCourseSerializer, JoinWithInviteSerializer,
    CourseCategorySerializer
)
from userauth.permissions import CanViewCourse, CanLearnCourse, IsAdmin, IsCourseTeacher
from utils.response import ok, error, ErrorCode
from utils.pagination import CustomPagination
from utils.logger import log_publish_course, log_update_course, log_join_course, log_view_course


class CourseListView(APIView):
    """课程列表"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        queryset = Course.objects.filter(status='PUBLISHED').select_related('teacher').order_by('-created_at')
        
        # 搜索
        q = request.query_params.get('q')
        if q:
            queryset = queryset.filter(
                Q(title__icontains=q) | 
                Q(description__icontains=q) |
                Q(tags__icontains=q) |
                Q(teacher__name__icontains=q) |
                Q(teacher__username__icontains=q)
            )
        
        # 分页
        paginator = CustomPagination()
        page = paginator.paginate_queryset(queryset, request)
        serializer = CourseSummarySerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)


class CourseDetailView(APIView):
    """课程详情"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, pk):
        try:
            course = Course.objects.get(pk=pk)
            # 检查权限
            if course.status != 'PUBLISHED':
                if not (request.user.is_admin() or course.teacher == request.user):
                    return error(ErrorCode.FORBIDDEN, '无权访问该课程')
            log_view_course(request.user, course, request)
            return ok(CourseDetailSerializer(course).data)
        except Course.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '课程不存在')


class CourseAccessView(APIView):
    """课程访问权限"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, pk):
        try:
            course = Course.objects.get(pk=pk)
            user = request.user
            
            # 是否可以查看详情
            can_view = True
            if course.status != 'PUBLISHED':
                can_view = user.is_admin() or course.teacher == user
            
            # 是否可以学习
            can_learn = False
            if course.type == 'PUBLIC':
                can_learn = True
            else:
                can_learn = CourseJoinRecord.objects.filter(
                    user=user, course=course
                ).exists() or course.teacher == user or user.is_admin()
            
            # 加入状态
            # 公开课程：如果已加入返回 JOINED，否则返回 NOT_JOINED
            # 私有课程：根据是否加入返回对应状态
            if CourseJoinRecord.objects.filter(user=user, course=course).exists():
                join_status = 'JOINED'
            else:
                join_status = 'NOT_JOINED'
            
            return ok({
                'canViewDetail': can_view,
                'canLearn': can_learn,
                'joinStatus': join_status
            })
        except Course.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '课程不存在')


class JoinCourseView(APIView):
    """加入公开课程"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, pk):
        try:
            course = Course.objects.get(pk=pk)
            if course.type != 'PUBLIC':
                return error(ErrorCode.BAD_REQUEST, '该课程需要邀请码')
            
            # 检查是否已加入
            if CourseJoinRecord.objects.filter(user=request.user, course=course).exists():
                return ok({
                    'canViewDetail': True,
                    'canLearn': True,
                    'joinStatus': 'JOINED'
                }, message='已加入该课程')
            
            CourseJoinRecord.objects.create(user=request.user, course=course)
            log_join_course(request.user, course, request)
            return ok({
                'canViewDetail': True,
                'canLearn': True,
                'joinStatus': 'JOINED'
            }, message='加入成功')
        except Course.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '课程不存在')


class JoinWithInviteCodeView(APIView):
    """使用邀请码加入"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, pk):
        serializer = JoinWithInviteSerializer(data=request.data)
        if not serializer.is_valid():
            return error(ErrorCode.BAD_REQUEST, '参数错误')
        
        try:
            course = Course.objects.get(pk=pk)
            invite_code = serializer.validated_data.get('inviteCode')
            
            if course.invite_code != invite_code:
                return error(ErrorCode.BAD_REQUEST, '邀请码错误')
            
            # 检查是否已加入
            if CourseJoinRecord.objects.filter(user=request.user, course=course).exists():
                return ok({
                    'canViewDetail': True,
                    'canLearn': True,
                    'joinStatus': 'JOINED'
                }, message='已加入该课程')

            CourseJoinRecord.objects.create(user=request.user, course=course)
            log_join_course(request.user, course, request)
            return ok({
                'canViewDetail': True,
                'canLearn': True,
                'joinStatus': 'JOINED'
            }, message='加入成功')
        except Course.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '课程不存在')


class CourseChaptersView(APIView):
    """获取课程章节"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, pk):
        try:
            course = Course.objects.get(pk=pk)
            chapters = Chapter.objects.filter(course=course).order_by('order')
            
            result = []
            for chapter in chapters:
                lessons = Lesson.objects.filter(chapter=chapter).select_related('resource').order_by('order')
                lessons_data = []
                for lesson in lessons:
                    resource_status = lesson.resource.status if lesson.resource else None
                    resource_unavailable = resource_status == 'OFFLINE'
                    lesson_data = {
                        'id': str(lesson.id),
                        'title': lesson.title,
                        'type': lesson.type,
                        'durationSec': lesson.duration_sec,
                        'resourceId': str(lesson.resource.id) if lesson.resource else None,
                        'resourceStatus': resource_status,
                        'resourceUnavailable': resource_unavailable,
                        'resourceUnavailableReason': '该课时资源已下架' if resource_unavailable else '',
                        'order': lesson.order
                    }
                    if lesson.resource:
                        lesson_data['docSubType'] = lesson.resource.doc_sub_type or 'OTHER'
                    lessons_data.append(lesson_data)
                result.append({
                    'id': str(chapter.id),
                    'title': chapter.title,
                    'order': chapter.order,
                    'lessons': lessons_data
                })
            
            return ok(result)
        except Course.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '课程不存在')


class CourseResourcesView(APIView):
    """获取课程资源"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, pk):
        from resources.models import Resource
        try:
            course = Course.objects.get(pk=pk)
            resources = Resource.objects.filter(course=course, status='NORMAL')
            data = []
            for r in resources:
                data.append({
                    'id': str(r.id),
                    'name': r.name,
                    'type': r.type,
                    'status': r.status,
                    'videoUrl': r.video_url or '',
                    'docMarkdown': r.doc_markdown or '',
                    'docSubType': r.doc_sub_type or 'OTHER',
                    'fileExt': r.file_ext or '',
                    'fileUrl': r.file_url or '',
                    'size': r.size,
                    'createdAt': r.created_at.isoformat()
                })
            return ok(data)
        except Course.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '课程不存在')


class CourseNotificationsView(APIView):
    """获取课程通知"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, pk):
        from notifications.models import Notification
        try:
            course = Course.objects.get(pk=pk)
            notifications = Notification.objects.filter(
                course=course, 
                user=request.user
            ).order_by('-created_at')[:10]
            data = []
            for n in notifications:
                data.append({
                    'id': str(n.id),
                    'title': n.title,
                    'content': n.content,
                    'type': n.type,
                    'read': n.read,
                    'createdAt': n.created_at.isoformat()
                })
            return ok(data)
        except Course.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '课程不存在')


class AdminCourseListView(APIView):
    """管理员课程列表"""
    permission_classes = [IsAuthenticated, IsAdmin]
    
    def get(self, request):
        queryset = Course.objects.all().order_by('-created_at')
        paginator = CustomPagination()
        page = paginator.paginate_queryset(queryset, request)
        serializer = CourseSummarySerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)


class AdminPublishCourseView(APIView):
    """管理员发布课程"""
    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request, pk):
        try:
            course = Course.objects.get(pk=pk)
            course.status = 'PUBLISHED'
            course.save()
            # 记录发布课程日志
            log_publish_course(request.user, course, request)
            return ok(message='发布成功')
        except Course.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '课程不存在')


class AdminOfflineCourseView(APIView):
    """管理员下架课程"""
    permission_classes = [IsAuthenticated, IsAdmin]
    
    def post(self, request, pk):
        try:
            course = Course.objects.get(pk=pk)
            course.status = 'OFFLINE'
            course.save()
            return ok(message='下架成功')
        except Course.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '课程不存在')


class AdminCourseListView(APIView):
    """管理员获取所有课程列表"""
    permission_classes = [IsAuthenticated, IsAdmin]
    
    def get(self, request):
        queryset = Course.objects.all().order_by('-created_at')
        
        # 搜索
        q = request.query_params.get('q')
        if q:
            queryset = queryset.filter(
                Q(title__icontains=q) | 
                Q(description__icontains=q) |
                Q(tags__icontains=q)
            )
        
        # 分页
        paginator = CustomPagination()
        page = paginator.paginate_queryset(queryset, request)
        serializer = CourseSummarySerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)


class CourseCategoryListView(APIView):
    """课程分类列表"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        categories = CourseCategory.objects.all()
        serializer = CourseCategorySerializer(categories, many=True)
        return ok(serializer.data)
    
    def post(self, request):
        """创建分类（管理员）"""
        if not request.user.is_admin():
            return error(ErrorCode.FORBIDDEN, '权限不足')
        name = request.data.get('name')
        if not name:
            return error(ErrorCode.BAD_REQUEST, '名称不能为空')
        category = CourseCategory.objects.create(name=name)
        return ok(CourseCategorySerializer(category).data, '创建成功')
