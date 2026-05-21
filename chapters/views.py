import os
import uuid
from datetime import timedelta

from django.conf import settings
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated

from .models import Chapter, Lesson, InviteCodeLog, InviteCodeAction
from courses.models import Course, CourseJoinRecord
from resources.models import Resource
from .serializers import (
    ChapterSerializer, LessonDetailSerializer,
    CreateChapterSerializer, UpdateChapterSerializer, ReorderChapterSerializer,
    CreateLessonSerializer, UpdateLessonSerializer, ReorderLessonSerializer,
    AttachResourceSerializer
)
from userauth.permissions import IsCourseTeacher, CanLearnCourse
from utils.logger import log_publish_course, log_update_course
from utils.response import ok, error, ErrorCode
from utils.pagination import CustomPagination


# Lesson URLs
class LessonDetailView(APIView):
    """课时详情"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, pk):
        try:
            lesson = Lesson.objects.select_related('course', 'resource').get(pk=pk)
            # 检查学习权限
            course = lesson.course
            user = request.user
            is_manager = course.teacher == user or user.is_admin()
            
            can_learn = False
            if course.type == 'PUBLIC':
                can_learn = True
            elif CourseJoinRecord.objects.filter(user=user, course=course).exists():
                can_learn = True
            elif is_manager:
                can_learn = True
            
            if not can_learn:
                return error(ErrorCode.FORBIDDEN, '无权学习该课程')

            return ok(LessonDetailSerializer(lesson, context={'is_manager': is_manager}).data)
        except Lesson.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '课时不存在')


# Teacher URLs
class TeacherCourseListCreateView(APIView):
    """老师课程列表和创建"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取课程列表"""
        if not (request.user.is_teacher() or request.user.is_admin()):
            return error(ErrorCode.FORBIDDEN, '权限不足')
        
        courses = Course.objects.filter(teacher=request.user)
        
        # 关键词搜索
        keyword = request.query_params.get('keyword')
        if keyword:
            courses = courses.filter(title__icontains=keyword)
        
        # 类型筛选
        course_type = request.query_params.get('type')
        if course_type:
            courses = courses.filter(type=course_type)
        
        # 状态筛选
        status = request.query_params.get('status')
        if status:
            courses = courses.filter(status=status)
        
        # 时间范围筛选
        time_range = request.query_params.get('timeRange')
        if time_range and time_range != 'all':
            now = timezone.now()
            if time_range == '7d':
                start_date = now - timedelta(days=7)
            elif time_range == '30d':
                start_date = now - timedelta(days=30)
            elif time_range == '90d':
                start_date = now - timedelta(days=90)
            else:
                start_date = None
            
            if start_date:
                courses = courses.filter(updated_at__gte=start_date)
        
        courses = courses.order_by('-created_at')
        paginator = CustomPagination()
        page = paginator.paginate_queryset(courses, request)
        
        data = []
        for course in page:
            data.append({
                'id': str(course.id),
                'title': course.title,
                'coverUrl': course.cover_url,
                'type': course.type,
                'status': course.status,
                'totalLessons': course.total_lessons,
                'teacherName': course.teacher.name if course.teacher else '',
                'createdAt': course.created_at.isoformat(),
                'updatedAt': course.updated_at.isoformat()
            })
        return paginator.get_paginated_response(data)
    
    def post(self, request):
        """创建课程"""
        if not (request.user.is_teacher() or request.user.is_admin()):
            return error(ErrorCode.FORBIDDEN, '权限不足')
        
        title = request.data.get('title')
        if not title:
            return error(ErrorCode.BAD_REQUEST, '标题不能为空')
        
        # 处理封面上传
        cover_url = ''
        cover_file = request.FILES.get('cover')
        if cover_file:
            # 生成唯一文件名
            ext = os.path.splitext(cover_file.name)[1]
            filename = f"{uuid.uuid4()}{ext}"
            # 保存路径
            cover_dir = os.path.join(settings.MEDIA_ROOT, 'covers')
            os.makedirs(cover_dir, exist_ok=True)
            filepath = os.path.join(cover_dir, filename)
            # 保存文件
            with open(filepath, 'wb+') as f:
                for chunk in cover_file.chunks():
                    f.write(chunk)
            # 生成 URL
            cover_url = f'/media/covers/{filename}'
        
        # CamelCaseJSONParser 会将 camelCase 转换为 snake_case
        course = Course.objects.create(
            title=title,
            cover_url=cover_url,
            description=request.data.get('description') or request.data.get('description', ''),
            about=request.data.get('about') or request.data.get('about', ''),
            type=request.data.get('type') or request.data.get('type', 'PUBLIC'),
            tags=request.data.get('tags') or request.data.get('tags', []),
            teacher=request.user,
            status='DRAFT'
        )
        
        # 生成邀请码
        course.invite_code = str(uuid.uuid4())[:8]
        course.save()
        
        return ok({
            'id': str(course.id),
            'title': course.title,
            'status': course.status,
            'inviteCode': course.invite_code
        }, '创建成功')


class TeacherCourseDetailView(APIView):
    """老师课程详情"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, pk):
        try:
            course = Course.objects.get(pk=pk)
            if course.teacher != request.user and not request.user.is_admin():
                return error(ErrorCode.FORBIDDEN, '无权访问')
            
            return ok({
                'id': str(course.id),
                'title': course.title,
                'coverUrl': course.cover_url,
                'description': course.description,
                'about': course.about,
                'type': course.type,
                'status': course.status,
                'tags': course.tags,
                'inviteCode': course.invite_code,
                'totalLessons': course.total_lessons,
                'createdAt': course.created_at.isoformat(),
                'updatedAt': course.updated_at.isoformat()
            })
        except Course.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '课程不存在')
    
    def put(self, request, pk):
        try:
            course = Course.objects.get(pk=pk)
            if course.teacher != request.user and not request.user.is_admin():
                return error(ErrorCode.FORBIDDEN, '无权访问')
            
            print(f'[CourseUpdate] Request method: {request.method}')
            print(f'[CourseUpdate] Content-Type: {request.content_type}')
            print(f'[CourseUpdate] FILES keys: {list(request.FILES.keys())}')
            print(f'[CourseUpdate] POST keys: {list(request.POST.keys())}')
            print(f'[CourseUpdate] POST keys: {list(request.POST.keys())}')

            # 处理封面上传
            cover_file = request.FILES.get('cover')
            print(f'[CourseUpdate] Cover file: {cover_file}')
            if cover_file:
                print(f'[CourseUpdate] Cover file name: {cover_file.name}, size: {cover_file.size}')
                # 生成唯一文件名
                ext = os.path.splitext(cover_file.name)[1]
                filename = f"{uuid.uuid4()}{ext}"
                # 保存路径
                cover_dir = os.path.join(settings.MEDIA_ROOT, 'covers')
                os.makedirs(cover_dir, exist_ok=True)
                filepath = os.path.join(cover_dir, filename)
                # 保存文件
                with open(filepath, 'wb+') as f:
                    for chunk in cover_file.chunks():
                        f.write(chunk)
                # 生成 URL
                course.cover_url = f'/media/covers/{filename}'
                print(f'[CourseUpdate] Cover saved to: {course.cover_url}')
            
            # CamelCaseJSONParser 会将 camelCase 转换为 snake_case
            if 'title' in request.data:
                course.title = request.data.get('title') or course.title
            if 'description' in request.data:
                course.description = request.data.get('description') or course.description
            if 'about' in request.data:
                course.about = request.data.get('about') or course.about
            if 'tags' in request.data:
                course.tags = request.data.get('tags') or course.tags
            # 处理封面删除（当 coverUrl/cover_url 为空字符串时）
            # CamelCaseJSONParser 会将 coverUrl 转换为 cover_url
            new_cover_url = request.data.get('coverUrl') or request.data.get('cover_url')
            print(f'[CourseUpdate] coverUrl from request: {request.data.get("coverUrl")}')
            print(f'[CourseUpdate] cover_url from request: {request.data.get("cover_url")}')
            print(f'[CourseUpdate] new_cover_url: {new_cover_url}')
            if new_cover_url is not None:
                # 如果新封面为空且旧封面不为空，删除旧封面文件
                if not new_cover_url and course.cover_url:
                    old_cover_path = os.path.join(settings.MEDIA_ROOT, course.cover_url.lstrip('/media/'))
                    if os.path.exists(old_cover_path):
                        os.remove(old_cover_path)
                        print(f'[CourseUpdate] Deleted old cover: {old_cover_path}')
                course.cover_url = new_cover_url
            if 'type' in request.data:
                course_type = request.data.get('type')
                if course_type not in ['PUBLIC', 'PRIVATE']:
                    return error(ErrorCode.BAD_REQUEST, '课程类型不合法')
                course.type = course_type

            course.save()
            log_update_course(request.user, course, request)
            
            return ok({'id': str(course.id)}, '更新成功')
        except Course.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '课程不存在')


class TeacherPublishCourseView(APIView):
    """发布课程"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, pk):
        try:
            course = Course.objects.get(pk=pk)
            if course.teacher != request.user and not request.user.is_admin():
                return error(ErrorCode.FORBIDDEN, '无权访问')
            
            course.status = 'PUBLISHED'
            course.save()
            log_publish_course(request.user, course, request)
            return ok(message='发布成功')
        except Course.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '课程不存在')


class TeacherOfflineCourseView(APIView):
    """下架课程"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, pk):
        try:
            course = Course.objects.get(pk=pk)
            if course.teacher != request.user and not request.user.is_admin():
                return error(ErrorCode.FORBIDDEN, '无权访问')
            
            course.status = 'OFFLINE'
            course.save()
            return ok(message='下架成功')
        except Course.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '课程不存在')


class TeacherChapterListView(APIView):
    """章节列表"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, course_id):
        try:
            course = Course.objects.get(pk=course_id)
            if course.teacher != request.user and not request.user.is_admin():
                return error(ErrorCode.FORBIDDEN, '无权访问')
            
            chapters = Chapter.objects.filter(course=course).order_by('order')
            serializer = ChapterSerializer(chapters, many=True)
            return ok(serializer.data)
        except Course.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '课程不存在')
    
    def post(self, request, course_id):
        """创建章节"""
        try:
            course = Course.objects.get(pk=course_id)
            if course.teacher != request.user and not request.user.is_admin():
                return error(ErrorCode.FORBIDDEN, '无权访问')

            title = request.data.get('title')
            if not title:
                return error(ErrorCode.BAD_REQUEST, '标题不能为空')

            order = request.data.get('order', 0)
            chapter = Chapter.objects.create(
                course=course,
                title=title,
                order=order
            )

            # 发送通知给课程学生
            from notifications.models import Notification
            joins = CourseJoinRecord.objects.filter(course=course)
            for join in joins:
                Notification.objects.create(
                    user=join.user,
                    title='课程更新：新章节发布',
                    content=f'课程《{course.title}》发布了新章节：{title}',
                    type='COURSE',
                    course=course,
                    course_title=course.title,
                    sender_name=request.user.name,
                    link=f'/course/{course_id}'
                )

            return ok({
                'id': str(chapter.id),
                'title': chapter.title,
                'order': chapter.order
            }, '创建成功')
        except Course.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '课程不存在')


class TeacherChapterReorderView(APIView):
    """章节排序"""
    permission_classes = [IsAuthenticated]
    
    def put(self, request, course_id):
        try:
            course = Course.objects.get(pk=course_id)
            if course.teacher != request.user and not request.user.is_admin():
                return error(ErrorCode.FORBIDDEN, '无权访问')
            
            # CamelCaseJSONParser 会将 camelCase 转换为 snake_case
            chapter_ids = request.data.get('chapter_ids') or request.data.get('chapterIds', [])
            for index, chapter_id in enumerate(chapter_ids):
                Chapter.objects.filter(id=chapter_id).update(order=index)
            
            return ok(message='排序成功')
        except Course.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '课程不存在')


class TeacherChapterDetailView(APIView):
    """章节详情"""
    permission_classes = [IsAuthenticated]
    
    def put(self, request, pk):
        try:
            chapter = Chapter.objects.get(pk=pk)
            if chapter.course.teacher != request.user and not request.user.is_admin():
                return error(ErrorCode.FORBIDDEN, '无权访问')
            
            chapter.title = request.data.get('title', chapter.title)
            chapter.order = request.data.get('order', chapter.order)
            chapter.save()
            return ok({'id': str(chapter.id)}, '更新成功')
        except Chapter.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '章节不存在')
    
    def delete(self, request, pk):
        try:
            chapter = Chapter.objects.get(pk=pk)
            if chapter.course.teacher != request.user and not request.user.is_admin():
                return error(ErrorCode.FORBIDDEN, '无权访问')
            
            chapter.delete()
            return ok(message='删除成功')
        except Chapter.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '章节不存在')


class TeacherLessonListView(APIView):
    """课时列表"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, chapter_id):
        try:
            chapter = Chapter.objects.get(pk=chapter_id)
            if chapter.course.teacher != request.user and not request.user.is_admin():
                return error(ErrorCode.FORBIDDEN, '无权访问')
            
            title = request.data.get('title')
            if not title:
                return error(ErrorCode.BAD_REQUEST, '标题不能为空')
            
            # CamelCaseJSONParser 会将 camelCase 转换为 snake_case
            lesson = Lesson.objects.create(
                course=chapter.course,
                chapter=chapter,
                title=title,
                type=request.data.get('type') or request.data.get('type', 'VIDEO'),
                duration_sec=request.data.get('duration_sec') or request.data.get('durationSec'),
                video_url=request.data.get('video_url') or request.data.get('videoUrl', ''),
                doc_markdown=request.data.get('doc_markdown') or request.data.get('docMarkdown', ''),
                resource_id=request.data.get('resource_id') or request.data.get('resourceId'),
                order=request.data.get('order') or request.data.get('order', 0)
            )
            
            # 更新课程总课时数
            chapter.course.update_total_lessons()

            # 发送通知给课程学生
            from notifications.models import Notification
            course = chapter.course
            joins = CourseJoinRecord.objects.filter(course=course)
            for join in joins:
                Notification.objects.create(
                    user=join.user,
                    title='课程更新：新课节发布',
                    content=f'课程《{course.title}》发布了新课节：{title}',
                    type='COURSE',
                    course=course,
                    course_title=course.title,
                    sender_name=request.user.name,
                    link=f'/course/{course.id}'
                )

            return ok({
                'id': str(lesson.id),
                'title': lesson.title,
                'type': lesson.type
            }, '创建成功')
        except Chapter.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '章节不存在')


class TeacherLessonReorderView(APIView):
    """课时排序"""
    permission_classes = [IsAuthenticated]
    
    def put(self, request, chapter_id):
        try:
            chapter = Chapter.objects.get(pk=chapter_id)
            if chapter.course.teacher != request.user and not request.user.is_admin():
                return error(ErrorCode.FORBIDDEN, '无权访问')
            
            # CamelCaseJSONParser 会将 camelCase 转换为 snake_case
            lesson_ids = request.data.get('lesson_ids') or request.data.get('lessonIds', [])
            for index, lesson_id in enumerate(lesson_ids):
                Lesson.objects.filter(id=lesson_id).update(order=index)
            
            return ok(message='排序成功')
        except Chapter.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '章节不存在')


class TeacherLessonDetailView(APIView):
    """课时详情"""
    permission_classes = [IsAuthenticated]
    
    def put(self, request, pk):
        try:
            lesson = Lesson.objects.get(pk=pk)
            if lesson.course.teacher != request.user and not request.user.is_admin():
                return error(ErrorCode.FORBIDDEN, '无权访问')
            
            # CamelCaseJSONParser 会将 camelCase 转换为 snake_case
            lesson.title = request.data.get('title') or request.data.get('title', lesson.title)
            lesson.type = request.data.get('type') or request.data.get('type', lesson.type)
            lesson.duration_sec = request.data.get('duration_sec') or request.data.get('durationSec', lesson.duration_sec)
            lesson.video_url = request.data.get('video_url') or request.data.get('videoUrl', lesson.video_url)
            lesson.doc_markdown = request.data.get('doc_markdown') or request.data.get('docMarkdown', lesson.doc_markdown)
            lesson.order = request.data.get('order') or request.data.get('order', lesson.order)
            lesson.save()
            
            return ok({'id': str(lesson.id)}, '更新成功')
        except Lesson.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '课时不存在')
    
    def delete(self, request, pk):
        try:
            lesson = Lesson.objects.get(pk=pk)
            if lesson.course.teacher != request.user and not request.user.is_admin():
                return error(ErrorCode.FORBIDDEN, '无权访问')
            
            course = lesson.course
            lesson.delete()
            course.update_total_lessons()
            
            return ok(message='删除成功')
        except Lesson.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '课时不存在')


class TeacherAttachResourceView(APIView):
    """关联资源"""
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        try:
            lesson = Lesson.objects.get(pk=pk)
            if lesson.course.teacher != request.user and not request.user.is_admin():
                return error(ErrorCode.FORBIDDEN, '无权访问')

            # CamelCaseJSONParser 会将 camelCase 转换为 snake_case
            resource_id = request.data.get('resource_id') or request.data.get('resourceId')
            lesson.resource_id = resource_id

            # 获取资源信息，同步视频URL到课时
            if resource_id:
                try:
                    resource = Resource.objects.get(pk=resource_id)
                    if resource.type == 'VIDEO' and resource.file_url:
                        lesson.video_url = resource.file_url
                    elif resource.type == 'DOC':
                        # 文档类型，同步文档内容或文件URL
                        if resource.doc_sub_type == 'MARKDOWN' and resource.doc_markdown:
                            lesson.doc_markdown = resource.doc_markdown
                        elif resource.file_url:
                            # Word/PPT/PDF 类型，同步文件URL
                            lesson.video_url = resource.file_url

                except Resource.DoesNotExist:
                    pass

            lesson.save()

            return ok(message='关联成功')
        except Lesson.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '课时不存在')


class TeacherStudentListView(APIView):
    """学生列表"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        if not (request.user.is_teacher() or request.user.is_admin()):
            return error(ErrorCode.FORBIDDEN, '权限不足')
        
        # 获取老师所有课程的学生
        courses = Course.objects.filter(teacher=request.user)
        joins = CourseJoinRecord.objects.filter(
            course__in=courses
        ).select_related('user', 'course').order_by('-joined_at')
        
        paginator = CustomPagination()
        page = paginator.paginate_queryset(joins, request)
        
        data = []
        for join in page:
            data.append({
                'id': str(join.user.id),
                'name': join.user.name,
                'email': join.user.email,
                'courseId': str(join.course.id),
                'courseTitle': join.course.title,
                'joinedAt': join.joined_at.isoformat()
            })
        return paginator.get_paginated_response(data)


class TeacherCourseStudentsView(APIView):
    """课程学生"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, course_id):
        try:
            course = Course.objects.get(pk=course_id)
            if course.teacher != request.user and not request.user.is_admin():
                return error(ErrorCode.FORBIDDEN, '无权访问')
            
            joins = CourseJoinRecord.objects.filter(
                course=course
            ).select_related('user').order_by('-joined_at')
            
            data = []
            for join in joins:
                data.append({
                    'id': str(join.user.id),
                    'name': join.user.name,
                    'email': join.user.email,
                    'joinedAt': join.joined_at.isoformat()
                })
            return ok({
                'list': data,
                'page': 1,
                'pageSize': len(data),
                'total': len(data)
            })
        except Course.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '课程不存在')


class TeacherStudentDetailView(APIView):
    """学生详情"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, pk):
        try:
            from userauth.models import User
            student = User.objects.get(pk=pk)
            if not (request.user.is_teacher() or request.user.is_admin()):
                return error(ErrorCode.FORBIDDEN, '权限不足')

            course_id = request.query_params.get('courseId') or request.query_params.get('course_id')
            joined_record = None
            joined_course = None

            if course_id:
                try:
                    joined_course = Course.objects.get(pk=course_id)
                except Course.DoesNotExist:
                    return error(ErrorCode.NOT_FOUND, '课程不存在')

                if joined_course.teacher != request.user and not request.user.is_admin():
                    return error(ErrorCode.FORBIDDEN, '无权访问')

                joined_record = CourseJoinRecord.objects.filter(
                    user=student,
                    course=joined_course
                ).select_related('course').first()
                if not joined_record:
                    return error(ErrorCode.NOT_FOUND, '学生未加入该课程')
            elif not request.user.is_admin():
                has_teacher_course = CourseJoinRecord.objects.filter(
                    user=student,
                    course__teacher=request.user
                ).exists()
                if not has_teacher_course:
                    return error(ErrorCode.FORBIDDEN, '无权访问')

            data = {
                'id': str(student.id),
                'name': student.name,
                'email': student.email,
                'username': student.username,
                'roles': student.roles,
                'disabled': student.disabled,
                'createdAt': student.created_at.isoformat(),
                'updatedAt': student.updated_at.isoformat()
            }

            if joined_record:
                data.update({
                    'joinedAt': joined_record.joined_at.isoformat(),
                    'joinedCourseId': str(joined_record.course.id),
                    'joinedCourseTitle': joined_record.course.title
                })

            return ok(data)
        except User.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '学生不存在')


class TeacherStudentLearningRecordsView(APIView):
    """学生学习记录"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, pk):
        if not (request.user.is_teacher() or request.user.is_admin()):
            return error(ErrorCode.FORBIDDEN, '权限不足')

        course_id = request.query_params.get('courseId') or request.query_params.get('course_id')
        joins = CourseJoinRecord.objects.filter(user_id=pk).select_related('course').order_by('-joined_at')
        if course_id:
            joins = joins.filter(course_id=course_id)

        if not request.user.is_admin():
            joins = joins.filter(course__teacher=request.user)
            if not joins.exists():
                return error(ErrorCode.FORBIDDEN, '无权访问')
        elif course_id and not joins.exists():
            return error(ErrorCode.NOT_FOUND, '学生未加入该课程')

        from learning.models import LearningRecord
        records = LearningRecord.objects.filter(
            user_id=pk
        ).select_related('course', 'lesson').order_by('-updated_at')
        if course_id:
            records = records.filter(course_id=course_id)
        else:
            records = records.filter(course__in=[join.course for join in joins])
        
        data = []
        for join in joins:
            course = join.course
            course_records = records.filter(course=course)
            latest_record = course_records.first()
            total_lessons = course.total_lessons
            completed_lessons = course_records.filter(progress_pct__gte=100).count()
            progress_pct = int(completed_lessons / total_lessons * 100) if total_lessons > 0 else 0

            data.append({
                'courseId': str(course.id),
                'courseTitle': course.title,
                'totalLessons': total_lessons,
                'completedLessons': completed_lessons,
                'progressPct': progress_pct,
                'lastLearnedAt': latest_record.updated_at.isoformat() if latest_record else join.joined_at.isoformat()
            })
        return ok(data)


class TeacherStudentAssignmentsView(APIView):
    """学生作业情况"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, pk):
        if not (request.user.is_teacher() or request.user.is_admin()):
            return error(ErrorCode.FORBIDDEN, '权限不足')

        if not request.user.is_admin():
            has_teacher_course = CourseJoinRecord.objects.filter(
                user_id=pk,
                course__teacher=request.user
            ).exists()
            if not has_teacher_course:
                return error(ErrorCode.FORBIDDEN, '无权访问')

        from assignments.models import Assignment, AssignmentSubmission
        from assignments.grading import correct_count, question_count
        submissions = AssignmentSubmission.objects.filter(
            student_id=pk
        ).select_related('assignment', 'assignment__course').order_by('-submitted_at')
        if not request.user.is_admin():
            submissions = submissions.filter(assignment__course__teacher=request.user)
        
        data = []
        for sub in submissions:
            data.append({
                'id': str(sub.id),
                'assignmentId': str(sub.assignment.id),
                'title': sub.assignment.title,
                'assignmentTitle': sub.assignment.title,
                'courseId': str(sub.assignment.course_id),
                'courseTitle': sub.assignment.course.title,
                'deadline': sub.assignment.deadline.isoformat() if sub.assignment.deadline else None,
                'totalScore': sub.total_score,
                'score': sub.total_score,
                'correctCount': correct_count(sub.assignment, sub.answers),
                'questionCount': question_count(sub.assignment),
                'status': 'GRADED' if sub.graded_at else 'SUBMITTED',
                'submittedAt': sub.submitted_at.isoformat() if sub.submitted_at else None
            })
        return ok(data)


class TeacherInviteCodeView(APIView):
    """邀请码"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, course_id):
        try:
            course = Course.objects.get(pk=course_id)
            if course.teacher != request.user and not request.user.is_admin():
                return error(ErrorCode.FORBIDDEN, '无权访问')
            
            return ok({
                'inviteCode': course.invite_code,
                'type': course.type
            })
        except Course.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '课程不存在')
    
    def put(self, request, course_id):
        """设置邀请码"""
        try:
            course = Course.objects.get(pk=course_id)
            if course.teacher != request.user and not request.user.is_admin():
                return error(ErrorCode.FORBIDDEN, '无权访问')

            # CamelCaseJSONParser 会将 camelCase 转换为 snake_case
            invite_code = request.data.get('invite_code') or request.data.get('inviteCode')
            if invite_code:
                old_code = course.invite_code
                course.invite_code = invite_code
                course.save()

                # 记录操作日志
                InviteCodeLog.objects.create(
                    course=course,
                    course_title=course.title,
                    action=InviteCodeAction.MANUAL_UPDATE,
                    old_code=old_code,
                    new_code=invite_code,
                    operator_id=str(request.user.id),
                    operator_name=request.user.name
                )

            return ok({'inviteCode': course.invite_code})
        except Course.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '课程不存在')


class TeacherResetInviteCodeView(APIView):
    """重置邀请码"""
    permission_classes = [IsAuthenticated]

    def post(self, request, course_id):
        try:
            course = Course.objects.get(pk=course_id)
            if course.teacher != request.user and not request.user.is_admin():
                return error(ErrorCode.FORBIDDEN, '无权访问')

            old_code = course.invite_code
            new_code = str(uuid.uuid4())[:8]
            course.invite_code = new_code
            course.save()

            # 记录操作日志
            InviteCodeLog.objects.create(
                course=course,
                course_title=course.title,
                action=InviteCodeAction.RANDOM_RESET,
                old_code=old_code,
                new_code=new_code,
                operator_id=str(request.user.id),
                operator_name=request.user.name
            )

            return ok({'inviteCode': course.invite_code})
        except Course.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '课程不存在')


class TeacherInviteListView(APIView):
    """邀请码列表"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        if not (request.user.is_teacher() or request.user.is_admin()):
            return error(ErrorCode.FORBIDDEN, '权限不足')
        
        courses = Course.objects.filter(teacher=request.user, type='PRIVATE')
        data = []
        for course in courses:
            data.append({
                'courseId': str(course.id),
                'courseTitle': course.title,
                'inviteCode': course.invite_code,
                'createdAt': course.created_at.isoformat(),
                'updatedAt': course.updated_at.isoformat(),
                'used': False  # 邀请码是否被使用，后续可以根据实际逻辑判断
            })
        return ok({
            'list': data,
            'page': 1,
            'pageSize': len(data),
            'total': len(data)
        })


class TeacherBatchResetInviteView(APIView):
    """批量重置邀请码"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if not (request.user.is_teacher() or request.user.is_admin()):
            return error(ErrorCode.FORBIDDEN, '权限不足')

        # CamelCaseJSONParser 会将 camelCase 转换为 snake_case
        course_ids = request.data.get('course_ids') or request.data.get('courseIds', [])

        # 获取课程信息并记录旧邀请码
        courses = Course.objects.filter(id__in=course_ids)
        course_info = {str(c.id): {'course': c, 'old_code': c.invite_code} for c in courses}

        # 批量更新邀请码
        for course_id in course_ids:
            new_code = str(uuid.uuid4())[:8]
            Course.objects.filter(id=course_id).update(invite_code=new_code)

            # 记录操作日志
            if course_id in course_info:
                info = course_info[course_id]
                InviteCodeLog.objects.create(
                    course=info['course'],
                    course_title=info['course'].title,
                    action=InviteCodeAction.BATCH_RESET,
                    old_code=info['old_code'],
                    new_code=new_code,
                    operator_id=str(request.user.id),
                    operator_name=request.user.name
                )

        return ok(message='重置成功')


class TeacherInviteLogsView(APIView):
    """邀请码操作日志"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not (request.user.is_teacher() or request.user.is_admin()):
            return error(ErrorCode.FORBIDDEN, '权限不足')

        # 获取当前用户的所有课程
        courses = Course.objects.filter(teacher=request.user)

        # 查询这些课程的邀请码操作日志
        logs = InviteCodeLog.objects.filter(
            course__in=courses
        ).order_by('-created_at')[:50]

        data = []
        for log in logs:
            data.append({
                'id': str(log.id),
                'courseId': str(log.course_id),
                'courseTitle': log.course_title,
                'action': log.action,
                'oldCode': log.old_code,
                'newCode': log.new_code,
                'operatorId': log.operator_id,
                'operatorName': log.operator_name,
                'createdAt': log.created_at.isoformat()
            })
        return ok({
            'list': data,
            'page': 1,
            'pageSize': len(data),
            'total': len(data)
        })
