from rest_framework import serializers
from .models import LearningRecord
from courses.serializers import CourseSummarySerializer
from chapters.serializers import LessonSummarySerializer


class LearningRecordSerializer(serializers.ModelSerializer):
    """学习记录序列化器"""
    id = serializers.CharField(source='pk', read_only=True)
    userId = serializers.CharField(source='user_id', read_only=True)
    courseId = serializers.CharField(source='course_id', read_only=True)
    lessonId = serializers.CharField(source='lesson_id', read_only=True)
    progressPct = serializers.IntegerField(source='progress_pct')
    updatedAt = serializers.DateTimeField(source='updated_at', read_only=True)
    course = CourseSummarySerializer(source='course', read_only=True)
    lesson = LessonSummarySerializer(source='lesson', read_only=True)
    
    class Meta:
        model = LearningRecord
        fields = ['id', 'userId', 'courseId', 'lessonId', 'progressPct', 
                  'updatedAt', 'course', 'lesson']


class UpdateLearningProgressSerializer(serializers.Serializer):
    """更新学习进度序列化器"""
    courseId = serializers.CharField()
    lessonId = serializers.CharField()
    progressPct = serializers.IntegerField(min_value=0, max_value=100)


class StudentCourseSerializer(serializers.Serializer):
    """学生课程列表项序列化器"""
    course = CourseSummarySerializer()
    progressPct = serializers.IntegerField()
    completedLessons = serializers.IntegerField()
    totalLessons = serializers.IntegerField()
    lastLearnedAt = serializers.DateTimeField()
