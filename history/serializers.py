from rest_framework import serializers
from .models import BrowsingHistory, BrowsingHistorySettings


class BrowsingHistorySettingsSerializer(serializers.ModelSerializer):
    """浏览历史设置序列化器"""
    retentionDays = serializers.IntegerField(source='retention_days', allow_null=True)
    
    class Meta:
        model = BrowsingHistorySettings
        fields = ['enabled', 'retentionDays']


class BrowsingHistoryRecordSerializer(serializers.ModelSerializer):
    """浏览历史记录序列化器"""
    id = serializers.CharField(source='pk', read_only=True)
    userId = serializers.CharField(source='user_id', read_only=True)
    targetType = serializers.CharField(source='target_type')
    courseId = serializers.CharField(source='course_id', read_only=True)
    courseTitle = serializers.CharField(source='course_title')
    lessonId = serializers.CharField(source='lesson_id', read_only=True, allow_null=True)
    lessonTitle = serializers.CharField(source='lesson_title', allow_blank=True)
    visitedAt = serializers.DateTimeField(source='visited_at', read_only=True)
    
    class Meta:
        model = BrowsingHistory
        fields = ['id', 'userId', 'targetType', 'courseId', 'courseTitle', 
                  'lessonId', 'lessonTitle', 'visitedAt']


class RecordHistorySerializer(serializers.Serializer):
    """记录浏览序列化器"""
    targetType = serializers.ChoiceField(choices=['course', 'lesson'])
    courseId = serializers.CharField()
    courseTitle = serializers.CharField()
    lessonId = serializers.CharField(required=False, allow_null=True)
    lessonTitle = serializers.CharField(required=False, allow_blank=True)


class HistoryListResponseSerializer(serializers.Serializer):
    """历史列表响应序列化器"""
    items = BrowsingHistoryRecordSerializer(many=True)
    total = serializers.IntegerField()
    courseOptions = serializers.ListField(child=serializers.DictField())
