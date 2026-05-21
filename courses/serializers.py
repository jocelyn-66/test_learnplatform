from rest_framework import serializers
from .models import Course, CourseCategory, CourseJoinRecord
from userauth.serializers import UserSummarySerializer


class CourseCategorySerializer(serializers.ModelSerializer):
    """课程分类序列化器"""
    id = serializers.CharField(source='pk', read_only=True)
    
    class Meta:
        model = CourseCategory
        fields = ['id', 'name']


class CourseSummarySerializer(serializers.ModelSerializer):
    """课程摘要序列化器"""
    id = serializers.CharField(source='pk', read_only=True)
    coverUrl = serializers.URLField(source='cover_url')
    totalLessons = serializers.IntegerField(source='total_lessons')
    createdAt = serializers.DateTimeField(source='created_at', read_only=True)
    updatedAt = serializers.DateTimeField(source='updated_at', read_only=True)
    teacherName = serializers.CharField(source='teacher.name', read_only=True)
    teacherUsername = serializers.CharField(source='teacher.username', read_only=True)

    class Meta:
        model = Course
        fields = ['id', 'title', 'coverUrl', 'description', 'type', 'status', 'tags',
                  'teacherName', 'teacherUsername', 'totalLessons', 'createdAt', 'updatedAt']


class CourseDetailSerializer(serializers.ModelSerializer):
    """课程详情序列化器"""
    id = serializers.CharField(source='pk', read_only=True)
    coverUrl = serializers.URLField(source='cover_url')
    totalLessons = serializers.IntegerField(source='total_lessons')
    inviteCode = serializers.CharField(source='invite_code', read_only=True)
    createdAt = serializers.DateTimeField(source='created_at', read_only=True)
    updatedAt = serializers.DateTimeField(source='updated_at', read_only=True)
    teacherName = serializers.CharField(source='teacher.name', read_only=True)
    teacherUsername = serializers.CharField(source='teacher.username', read_only=True)
    
    class Meta:
        model = Course
        fields = ['id', 'title', 'coverUrl', 'description', 'about', 'type', 'status', 
                  'tags', 'teacherName', 'teacherUsername', 'inviteCode', 'totalLessons', 'createdAt', 'updatedAt']


class CourseAccessSerializer(serializers.Serializer):
    """课程访问权限序列化器"""
    canViewDetail = serializers.BooleanField()
    canLearn = serializers.BooleanField()
    joinStatus = serializers.ChoiceField(choices=['not_joined', 'joined', 'not_applicable'])


class CreateCourseSerializer(serializers.Serializer):
    """创建课程序列化器"""
    title = serializers.CharField(max_length=200)
    coverUrl = serializers.URLField(required=False, allow_blank=True)
    description = serializers.CharField(required=False, allow_blank=True)
    about = serializers.CharField(required=False, allow_blank=True)
    type = serializers.ChoiceField(choices=['PUBLIC', 'PRIVATE'])
    tags = serializers.ListField(child=serializers.CharField(), required=False, default=list)


class UpdateCourseSerializer(serializers.Serializer):
    """更新课程序列化器"""
    title = serializers.CharField(max_length=200, required=False)
    coverUrl = serializers.URLField(required=False, allow_blank=True)
    description = serializers.CharField(required=False, allow_blank=True)
    about = serializers.CharField(required=False, allow_blank=True)
    tags = serializers.ListField(child=serializers.CharField(), required=False)


class JoinWithInviteSerializer(serializers.Serializer):
    """邀请码加入序列化器"""
    # CamelCaseJSONParser 会将 camelCase 转换为 snake_case
    # 所以同时支持两种字段名
    inviteCode = serializers.CharField(required=False)
    invite_code = serializers.CharField(required=False)

    def validate(self, data):
        # 获取邀请码（支持两种字段名）
        invite_code = data.get('inviteCode') or data.get('invite_code')
        if not invite_code:
            raise serializers.ValidationError('邀请码不能为空')
        return {'inviteCode': invite_code}


class CourseJoinRecordSerializer(serializers.ModelSerializer):
    """课程加入记录序列化器"""
    id = serializers.CharField(source='pk', read_only=True)
    joinedAt = serializers.DateTimeField(source='joined_at', read_only=True)
    user = UserSummarySerializer(read_only=True)
    course = CourseSummarySerializer(read_only=True)
    
    class Meta:
        model = CourseJoinRecord
        fields = ['id', 'user', 'course', 'joinedAt']
