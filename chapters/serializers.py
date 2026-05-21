from rest_framework import serializers
from .models import Chapter, Lesson


RESOURCE_OFFLINE_REASON = '该课时资源已下架'


def get_lesson_resource_status(obj):
    return obj.resource.status if obj.resource else None


def is_lesson_resource_unavailable(obj):
    return get_lesson_resource_status(obj) == 'OFFLINE'


class LessonSummarySerializer(serializers.ModelSerializer):
    """课时摘要序列化器"""
    id = serializers.CharField(source='pk', read_only=True)
    durationSec = serializers.IntegerField(source='duration_sec', read_only=True)
    videoUrl = serializers.URLField(source='video_url', read_only=True)
    docMarkdown = serializers.CharField(source='doc_markdown', read_only=True)
    resourceId = serializers.SerializerMethodField()
    docSubType = serializers.SerializerMethodField()
    resourceStatus = serializers.SerializerMethodField()
    resourceUnavailable = serializers.SerializerMethodField()
    resourceUnavailableReason = serializers.SerializerMethodField()
    createdAt = serializers.DateTimeField(source='created_at', read_only=True)
    updatedAt = serializers.DateTimeField(source='updated_at', read_only=True)

    def get_resourceId(self, obj):
        return str(obj.resource.id) if obj.resource else None

    def get_docSubType(self, obj):
        if obj.resource:
            return obj.resource.doc_sub_type or 'OTHER'
        return None

    def get_resourceStatus(self, obj):
        return get_lesson_resource_status(obj)

    def get_resourceUnavailable(self, obj):
        return is_lesson_resource_unavailable(obj)

    def get_resourceUnavailableReason(self, obj):
        return RESOURCE_OFFLINE_REASON if is_lesson_resource_unavailable(obj) else ''

    class Meta:
        model = Lesson
        fields = ['id', 'title', 'type', 'durationSec', 'videoUrl', 'docMarkdown',
                  'resourceId', 'docSubType', 'resourceStatus', 'resourceUnavailable',
                  'resourceUnavailableReason', 'order', 'createdAt', 'updatedAt']


class LessonDetailSerializer(serializers.ModelSerializer):
    """课时详情序列化器"""
    id = serializers.CharField(source='pk', read_only=True)
    durationSec = serializers.IntegerField(source='duration_sec', read_only=True)
    videoUrl = serializers.URLField(source='video_url', read_only=True)
    docMarkdown = serializers.CharField(source='doc_markdown', read_only=True)
    resourceId = serializers.SerializerMethodField()
    docSubType = serializers.SerializerMethodField()
    resourceStatus = serializers.SerializerMethodField()
    resourceUnavailable = serializers.SerializerMethodField()
    resourceUnavailableReason = serializers.SerializerMethodField()
    fileUrl = serializers.SerializerMethodField()
    courseId = serializers.CharField(source='course_id', read_only=True)
    chapterId = serializers.CharField(source='chapter_id', read_only=True)
    createdAt = serializers.DateTimeField(source='created_at', read_only=True)
    updatedAt = serializers.DateTimeField(source='updated_at', read_only=True)

    def get_resourceId(self, obj):
        return str(obj.resource.id) if obj.resource else None

    def get_docSubType(self, obj):
        if obj.resource:
            return obj.resource.doc_sub_type or 'OTHER'
        return None

    def get_resourceStatus(self, obj):
        return get_lesson_resource_status(obj)

    def get_resourceUnavailable(self, obj):
        return is_lesson_resource_unavailable(obj)

    def get_resourceUnavailableReason(self, obj):
        return RESOURCE_OFFLINE_REASON if is_lesson_resource_unavailable(obj) else ''

    def get_fileUrl(self, obj):
        if obj.resource:
            return obj.resource.file_url or ''
        return None

    def to_representation(self, obj):
        data = super().to_representation(obj)
        if is_lesson_resource_unavailable(obj) and not self.context.get('is_manager', False):
            data['videoUrl'] = ''
            data['docMarkdown'] = ''
            data['fileUrl'] = ''
        return data

    class Meta:
        model = Lesson
        fields = ['id', 'courseId', 'chapterId', 'title', 'type', 'durationSec',
                  'videoUrl', 'docMarkdown', 'resourceId', 'docSubType', 'resourceStatus',
                  'resourceUnavailable', 'resourceUnavailableReason', 'fileUrl', 'order',
                  'createdAt', 'updatedAt']


class ChapterSerializer(serializers.ModelSerializer):
    """章节序列化器"""
    id = serializers.CharField(source='pk', read_only=True)
    courseId = serializers.CharField(source='course_id', read_only=True)
    lessons = LessonSummarySerializer(many=True, read_only=True)
    createdAt = serializers.DateTimeField(source='created_at', read_only=True)
    
    class Meta:
        model = Chapter
        fields = ['id', 'courseId', 'title', 'order', 'lessons', 'createdAt']


class CreateChapterSerializer(serializers.Serializer):
    """创建章节序列化器"""
    title = serializers.CharField(max_length=200)
    order = serializers.IntegerField(required=False, default=0)


class UpdateChapterSerializer(serializers.Serializer):
    """更新章节序列化器"""
    title = serializers.CharField(max_length=200, required=False)
    order = serializers.IntegerField(required=False)


class ReorderChapterSerializer(serializers.Serializer):
    """章节排序序列化器"""
    chapterIds = serializers.ListField(child=serializers.CharField())


class CreateLessonSerializer(serializers.Serializer):
    """创建课时序列化器"""
    title = serializers.CharField(max_length=200)
    type = serializers.ChoiceField(choices=['VIDEO', 'DOC'])
    durationSec = serializers.IntegerField(required=False, allow_null=True)
    videoUrl = serializers.URLField(required=False, allow_blank=True)
    docMarkdown = serializers.CharField(required=False, allow_blank=True)
    resourceId = serializers.CharField(required=False, allow_null=True)
    order = serializers.IntegerField(required=False, default=0)


class UpdateLessonSerializer(serializers.Serializer):
    """更新课时序列化器"""
    title = serializers.CharField(max_length=200, required=False)
    type = serializers.ChoiceField(choices=['VIDEO', 'DOC'], required=False)
    durationSec = serializers.IntegerField(required=False, allow_null=True)
    videoUrl = serializers.URLField(required=False, allow_blank=True)
    docMarkdown = serializers.CharField(required=False, allow_blank=True)
    resourceId = serializers.CharField(required=False, allow_null=True)
    order = serializers.IntegerField(required=False)


class ReorderLessonSerializer(serializers.Serializer):
    """课时排序序列化器"""
    lessonIds = serializers.ListField(child=serializers.CharField())


class AttachResourceSerializer(serializers.Serializer):
    """关联资源序列化器"""
    resourceId = serializers.CharField()
