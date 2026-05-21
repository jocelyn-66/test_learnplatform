from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated

from .models import LearningRecord
from courses.models import Course, CourseJoinRecord
from chapters.models import Lesson
from .serializers import UpdateLearningProgressSerializer
from utils.response import ok, error, ErrorCode


class UpdateLearningProgressView(APIView):
    """更新学习进度"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        course_id = request.data.get('courseId') or request.data.get('course_id')
        lesson_id = request.data.get('lessonId') or request.data.get('lesson_id')
        progress_pct = request.data.get('progressPct') or request.data.get('progress_pct', 0)

        if not course_id or not lesson_id:
            return error(ErrorCode.BAD_REQUEST, '参数错误')

        try:
            course = Course.objects.get(pk=course_id)
            lesson = Lesson.objects.get(pk=lesson_id, course=course)

            # 检查学习权限
            can_learn = False
            if course.type == 'PUBLIC':
                can_learn = True
            elif CourseJoinRecord.objects.filter(user=request.user, course=course).exists():
                can_learn = True
            elif course.teacher == request.user or request.user.is_admin():
                can_learn = True

            if not can_learn:
                return error(ErrorCode.FORBIDDEN, '无权学习该课程')

            # 更新或创建学习记录
            record, created = LearningRecord.objects.update_or_create(
                user=request.user,
                lesson=lesson,
                defaults={
                    'course': course,
                    'progress_pct': min(progress_pct, 100)
                }
            )

            return ok({
                'id': str(record.id),
                'userId': str(record.user.id),
                'courseId': str(record.course.id),
                'lessonId': str(record.lesson.id),
                'progressPct': record.progress_pct,
                'updatedAt': record.updated_at.isoformat()
            }, '更新成功')

        except Course.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '课程不存在')
        except Lesson.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '课时不存在')


class LearningRecordListView(APIView):
    """学习记录列表"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        course_id = request.query_params.get('courseId')

        queryset = LearningRecord.objects.filter(user=request.user)
        if course_id:
            queryset = queryset.filter(course_id=course_id)

        queryset = queryset.select_related('course', 'lesson').order_by('-updated_at')
        
        data = []
        for record in queryset:
            data.append({
                'id': str(record.id),
                'userId': str(record.user.id),
                'courseId': str(record.course.id),
                'lessonId': str(record.lesson.id),
                'progressPct': record.progress_pct,
                'updatedAt': record.updated_at.isoformat()
            })
        
        return ok(data)
