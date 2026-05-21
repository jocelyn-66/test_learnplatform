from rest_framework import serializers
from .models import Resource, ResourceOfflineRecord
from userauth.serializers import UserSummarySerializer


class ResourceSerializer(serializers.ModelSerializer):
    """资源序列化器"""
    id = serializers.CharField(source='pk', read_only=True)
    courseId = serializers.CharField(source='course_id', read_only=True)
    uploaderId = serializers.CharField(source='uploader_id', read_only=True)
    videoUrl = serializers.URLField(source='video_url')
    docMarkdown = serializers.CharField(source='doc_markdown')
    docSubType = serializers.CharField(source='doc_sub_type')
    fileExt = serializers.CharField(source='file_ext')
    fileUrl = serializers.URLField(source='file_url')
    warningCount = serializers.IntegerField(source='warning_count')
    createdAt = serializers.DateTimeField(source='created_at', read_only=True)
    updatedAt = serializers.DateTimeField(source='updated_at', read_only=True)
    uploader = UserSummarySerializer(read_only=True)
    
    class Meta:
        model = Resource
        fields = ['id', 'courseId', 'uploaderId', 'type', 'name', 'size', 
                  'videoUrl', 'docMarkdown', 'docSubType', 'fileExt', 'fileUrl',
                  'status', 'warningCount', 'createdAt', 'updatedAt', 'uploader']


class CreateResourceSerializer(serializers.Serializer):
    """创建资源序列化器"""
    type = serializers.ChoiceField(choices=['VIDEO', 'DOC'])
    name = serializers.CharField(max_length=200)
    videoUrl = serializers.URLField(required=False, allow_blank=True)
    docMarkdown = serializers.CharField(required=False, allow_blank=True)
    docSubType = serializers.ChoiceField(choices=['MARKDOWN', 'WORD', 'PPT', 'PDF', 'OTHER'], 
                                          required=False, allow_blank=True)
    fileExt = serializers.CharField(required=False, allow_blank=True)
    fileUrl = serializers.URLField(required=False, allow_blank=True)


class UploadFileSerializer(serializers.Serializer):
    """上传文件序列化器"""
    file = serializers.FileField()


class ResourceOfflineRecordSerializer(serializers.ModelSerializer):
    """资源下架记录序列化器"""
    id = serializers.CharField(source='pk', read_only=True)
    resourceId = serializers.CharField(source='resource_id', read_only=True)
    resourceTitle = serializers.CharField(source='resource_title')
    courseId = serializers.CharField(source='course_id', read_only=True)
    courseTitle = serializers.CharField(source='course_title')
    offlineBy = serializers.CharField(source='offline_by_id', read_only=True)
    offlineAt = serializers.DateTimeField(source='offline_at', read_only=True)
    uploaderId = serializers.CharField(source='uploader_id', read_only=True)
    uploaderName = serializers.CharField(source='uploader_name')
    
    class Meta:
        model = ResourceOfflineRecord
        fields = ['id', 'resourceId', 'resourceTitle', 'courseId', 'courseTitle',
                  'reason', 'offlineBy', 'offlineAt', 'uploaderId', 'uploaderName']


class WarnResourceSerializer(serializers.Serializer):
    """警告资源序列化器"""
    reason = serializers.CharField()


class OfflineResourceSerializer(serializers.Serializer):
    """下架资源序列化器"""
    reason = serializers.CharField()
