from rest_framework import serializers
from .models import Notification


class NotificationSerializer(serializers.ModelSerializer):
    """通知序列化器"""
    id = serializers.CharField(source='pk', read_only=True)
    userId = serializers.CharField(source='user_id', read_only=True)
    courseId = serializers.CharField(source='course_id', read_only=True)
    courseTitle = serializers.CharField(source='course_title')
    senderName = serializers.CharField(source='sender_name')
    assignmentId = serializers.CharField(source='assignment_id', read_only=True)
    createdAt = serializers.DateTimeField(source='created_at', read_only=True)
    
    class Meta:
        model = Notification
        fields = ['id', 'userId', 'title', 'content', 'type', 'read', 
                  'courseId', 'courseTitle', 'senderName', 'link', 
                  'assignmentId', 'createdAt']


class SendNotificationSerializer(serializers.Serializer):
    """发送通知序列化器"""
    courseId = serializers.CharField()
    title = serializers.CharField(max_length=200)
    content = serializers.CharField()
    targetUsers = serializers.ListField(child=serializers.CharField(), required=False, default=list)


class BatchDeleteNotificationsSerializer(serializers.Serializer):
    """批量删除通知序列化器"""
    ids = serializers.ListField(child=serializers.CharField())
