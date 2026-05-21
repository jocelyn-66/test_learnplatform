from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
import os
import uuid

from .models import Resource, ResourceOfflineRecord
from courses.models import Course
from .serializers import (
    ResourceSerializer, CreateResourceSerializer,
    ResourceOfflineRecordSerializer
)
from userauth.permissions import IsCourseTeacher, IsAdmin
from utils.response import ok, error, ErrorCode
from utils.pagination import CustomPagination


# Teacher URLs
class TeacherResourceListView(APIView):
    """资源列表"""
    permission_classes = [IsAuthenticated]

    def get(self, request, course_id):
        try:
            course = Course.objects.get(pk=course_id)
            if course.teacher != request.user and not request.user.is_admin():
                return error(ErrorCode.FORBIDDEN, '无权访问')

            resources = Resource.objects.filter(course=course).exclude(status='OFFLINE').order_by('-created_at')
            serializer = ResourceSerializer(resources, many=True)
            return ok(serializer.data)
        except Course.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '课程不存在')


class TeacherUploadResourceView(APIView):
    """上传资源"""
    permission_classes = [IsAuthenticated]

    def post(self, request, course_id):
        try:
            course = Course.objects.get(pk=course_id)
            if course.teacher != request.user and not request.user.is_admin():
                return error(ErrorCode.FORBIDDEN, '无权访问')

            # CamelCaseJSONParser 会将 camelCase 转换为 snake_case
            doc_sub_type = request.data.get('doc_sub_type') or request.data.get('docSubType', '')
            doc_markdown = request.data.get('doc_markdown') or request.data.get('docMarkdown', '')

            # 如果 doc_sub_type 为空，但有 doc_markdown 内容，自动设为 MARKDOWN
            if not doc_sub_type and doc_markdown:
                doc_sub_type = 'MARKDOWN'

            resource = Resource.objects.create(
                course=course,
                uploader=request.user,
                type=request.data.get('type') or request.data.get('type', 'DOC'),
                name=request.data.get('name') or request.data.get('name'),
                video_url=request.data.get('video_url') or request.data.get('videoUrl', ''),
                doc_markdown=doc_markdown,
                doc_sub_type=doc_sub_type,
                file_ext=request.data.get('file_ext') or request.data.get('fileExt', ''),
                file_url=request.data.get('file_url') or request.data.get('fileUrl', '')
            )

            return ok(ResourceSerializer(resource).data, '创建成功')
        except Course.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '课程不存在')


class TeacherUploadFileView(APIView):
    """上传文件"""
    permission_classes = [IsAuthenticated]

    def post(self, request, course_id):
        try:
            course = Course.objects.get(pk=course_id)
            if course.teacher != request.user and not request.user.is_admin():
                return error(ErrorCode.FORBIDDEN, '无权访问')

            file = request.FILES.get('file')
            if not file:
                return error(ErrorCode.BAD_REQUEST, '文件不能为空')

            # 保存文件
            file_name = f"resources/{course_id}/{uuid.uuid4()}_{file.name}"
            file_path = default_storage.save(file_name, ContentFile(file.read()))
            file_url = default_storage.url(file_path)

            # 获取资源类型和名称
            # FormData 字段在 request.POST 中，JSON 字段在 request.data 中
            resource_type = request.POST.get('type') or request.data.get('type') or request.data.get('type', 'DOC')
            resource_name = request.POST.get('name') or request.data.get('name') or request.data.get('name', file.name)
            # CamelCaseJSONParser 会将 camelCase 转换为 snake_case（仅对 JSON 有效）
            doc_sub_type = request.POST.get('docSubType') or request.POST.get('doc_sub_type') or request.data.get('doc_sub_type') or request.data.get('docSubType', '')
            file_ext = request.POST.get('fileExt') or request.POST.get('file_ext') or request.data.get('file_ext') or request.data.get('fileExt', '')

            # 如果没有提供 docSubType，根据文件扩展名自动检测
            if not doc_sub_type and file_ext:
                ext_lower = file_ext.lower()
                if ext_lower in ['md', 'markdown']:
                    doc_sub_type = 'MARKDOWN'
                elif ext_lower in ['doc', 'docx']:
                    doc_sub_type = 'WORD'
                elif ext_lower in ['ppt', 'pptx']:
                    doc_sub_type = 'PPT'
                elif ext_lower == 'pdf':
                    doc_sub_type = 'PDF'
                elif ext_lower == 'txt':
                    doc_sub_type = 'MARKDOWN'

            # 如果没有提供 fileExt，从文件名中提取
            if not file_ext:
                file_ext = file.name.split('.')[-1] if '.' in file.name else ''

            # 创建资源记录
            # 如果是视频类型，将 file_url 同时保存到 video_url
            video_url = file_url if resource_type == 'VIDEO' else ''

            resource = Resource.objects.create(
                course=course,
                uploader=request.user,
                type=resource_type,
                name=resource_name,
                size=file.size,
                video_url=video_url,
                file_url=file_url,
                file_ext=file_ext,
                doc_sub_type=doc_sub_type
            )

            return ok(ResourceSerializer(resource).data, '上传成功')
        except Course.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '课程不存在')


class TeacherResourceDetailView(APIView):
    """资源详情"""
    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):
        try:
            resource = Resource.objects.get(pk=pk)
            if resource.course.teacher != request.user and not request.user.is_admin():
                return error(ErrorCode.FORBIDDEN, '无权访问')

            resource.delete()
            return ok(message='删除成功')
        except Resource.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '资源不存在')


# Admin URLs
class AdminCourseResourcesView(APIView):
    """管理员课程资源"""
    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request, course_id):
        try:
            course = Course.objects.get(pk=course_id)
            resources = Resource.objects.filter(course=course).order_by('-created_at')
            serializer = ResourceSerializer(resources, many=True)
            return ok(serializer.data)
        except Course.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '课程不存在')


class AdminWarnResourceView(APIView):
    """警告资源"""
    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request, pk):
        reason = str(request.data.get('reason', '')).strip()
        if not reason:
            return error(ErrorCode.BAD_REQUEST, '警告原因不能为空')

        try:
            resource = Resource.objects.select_related('uploader', 'course').get(pk=pk)
            resource.warning_count += 1
            resource.save()

            from notifications.models import Notification
            notification = Notification.objects.create(
                user=resource.uploader,
                title='资源警告通知',
                content=(
                    f'您上传的资源「{resource.name}」在课程「{resource.course.title}」中收到管理员警告。\n\n'
                    f'警告原因：{reason}\n'
                    f'当前警告次数：{resource.warning_count}\n\n'
                    '请及时检查并整改资源内容。'
                ),
                type='SYSTEM',
                course=resource.course,
                course_title=resource.course.title,
                sender_name=request.user.name or request.user.username or '管理员',
                link=f'/teacher/courses/{resource.course_id}/resources'
            )

            return ok({
                'warningCount': resource.warning_count,
                'notificationId': str(notification.id)
            }, '警告成功')
        except Resource.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '资源不存在')


class AdminOfflineResourceView(APIView):
    """下架资源"""
    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request, pk):
        try:
            resource = Resource.objects.select_related('uploader', 'course').get(pk=pk)
            reason = str(request.data.get('reason', '')).strip()

            # 创建下架记录
            ResourceOfflineRecord.objects.create(
                resource=resource,
                resource_title=resource.name,
                course=resource.course,
                course_title=resource.course.title,
                reason=reason,
                offline_by=request.user,
                uploader=resource.uploader,
                uploader_name=resource.uploader.name
            )

            resource.status = 'OFFLINE'
            resource.save()

            from notifications.models import Notification
            notification = Notification.objects.create(
                user=resource.uploader,
                title='资源下架通知',
                content=(
                    f'您上传的资源「{resource.name}」已从课程「{resource.course.title}」中下架。\n\n'
                    f'下架原因：{reason}\n\n'
                    '如需重新发布，请完成整改后重新上传资源。'
                ),
                type='SYSTEM',
                course=resource.course,
                course_title=resource.course.title,
                sender_name=request.user.name or request.user.username or '管理员',
                link=f'/teacher/courses/{resource.course_id}/resources'
            )

            return ok({
                'success': True,
                'notificationId': str(notification.id)
            }, '下架成功')
        except Resource.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '资源不存在')


class AdminOfflineRecordsView(APIView):
    """下架记录"""
    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        records = ResourceOfflineRecord.objects.all().order_by('-offline_at')
        paginator = CustomPagination()
        page = paginator.paginate_queryset(records, request)
        serializer = ResourceOfflineRecordSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)
