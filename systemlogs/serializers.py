from rest_framework import serializers
from .models import SystemLog


class SystemLogSerializer(serializers.ModelSerializer):
    """系统日志序列化器"""
    id = serializers.CharField(source='pk', read_only=True)
    userId = serializers.CharField(source='user_id', read_only=True)
    userName = serializers.CharField(source='user_name')
    userRole = serializers.CharField(source='user_role')
    targetType = serializers.CharField(source='target_type')
    targetId = serializers.CharField(source='target_id')
    targetName = serializers.CharField(source='target_name')
    createdAt = serializers.DateTimeField(source='created_at', read_only=True)
    
    class Meta:
        model = SystemLog
        fields = ['id', 'userId', 'userName', 'userRole', 'action', 
                  'targetType', 'targetId', 'targetName', 'details', 
                  'ip', 'createdAt']
