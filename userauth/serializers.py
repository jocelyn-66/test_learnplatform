from rest_framework import serializers
from .models import User, VerificationCode


class UserSerializer(serializers.ModelSerializer):
    """用户序列化器"""
    id = serializers.CharField(source='pk', read_only=True)
    createdAt = serializers.DateTimeField(source='created_at', read_only=True)
    updatedAt = serializers.DateTimeField(source='updated_at', read_only=True)
    
    class Meta:
        model = User
        fields = ['id', 'name', 'email', 'username', 'roles', 'disabled', 'createdAt', 'updatedAt']


class UserSummarySerializer(serializers.ModelSerializer):
    """用户摘要序列化器"""
    id = serializers.CharField(source='pk', read_only=True)
    
    class Meta:
        model = User
        fields = ['id', 'name', 'email']


class LoginRequestSerializer(serializers.Serializer):
    """登录请求序列化器"""
    username = serializers.EmailField()
    password = serializers.CharField()


class RegisterRequestSerializer(serializers.Serializer):
    """注册请求序列化器"""
    username = serializers.CharField()
    email = serializers.EmailField()
    password = serializers.CharField(min_length=6)
    verification_code = serializers.CharField(required=False)
    verificationCode = serializers.CharField(required=False)  # 兼容前端 camelCase
    role = serializers.ChoiceField(choices=['Student', 'Teacher'])
    name = serializers.CharField(required=False, allow_blank=True)

    def validate(self, data):
        # 将 verificationCode 映射到 verification_code
        if 'verificationCode' in data and 'verification_code' not in data:
            data['verification_code'] = data.pop('verificationCode')
        # 确保 verification_code 存在
        if not data.get('verification_code'):
            raise serializers.ValidationError({'verification_code': '验证码不能为空'})
        return data


class UpdateUserSerializer(serializers.Serializer):
    """更新用户序列化器"""
    name = serializers.CharField(required=False)


class UpdateEmailSerializer(serializers.Serializer):
    """更新邮箱序列化器"""
    email = serializers.EmailField()
    verification_code = serializers.CharField(required=False)
    verificationCode = serializers.CharField(required=False)  # 兼容前端 camelCase

    def validate(self, data):
        # 将 verificationCode 映射到 verification_code
        if 'verificationCode' in data and 'verification_code' not in data:
            data['verification_code'] = data.pop('verificationCode')
        # 确保 verification_code 存在
        if not data.get('verification_code'):
            raise serializers.ValidationError({'verification_code': '验证码不能为空'})
        return data


class ChangePasswordSerializer(serializers.Serializer):
    """修改密码序列化器"""
    # CamelCaseJSONParser 会将 camelCase 转换为 snake_case，所以需要同时支持两种字段名
    oldPassword = serializers.CharField(required=False)
    old_password = serializers.CharField(required=False)
    newPassword = serializers.CharField(min_length=6, required=False)
    new_password = serializers.CharField(min_length=6, required=False)

    def validate(self, data):
        old_password = data.get('oldPassword') or data.get('old_password')
        new_password = data.get('newPassword') or data.get('new_password')

        if not old_password:
            raise serializers.ValidationError({'oldPassword': '请输入原密码'})
        if not new_password:
            raise serializers.ValidationError({'newPassword': '请输入新密码'})
        if len(new_password) < 6:
            raise serializers.ValidationError({'newPassword': '新密码长度不能少于6位'})

        return {
            'oldPassword': old_password,
            'newPassword': new_password
        }


class SendVerificationCodeSerializer(serializers.Serializer):
    """发送验证码序列化器"""
    email = serializers.EmailField()


class AdminCreateUserSerializer(serializers.Serializer):
    """管理员创建用户序列化器"""
    name = serializers.CharField()
    email = serializers.EmailField()
    password = serializers.CharField(min_length=6)
    roles = serializers.ListField(child=serializers.CharField())


class AdminUpdateUserSerializer(serializers.Serializer):
    """管理员更新用户序列化器"""
    name = serializers.CharField(required=False)
    email = serializers.EmailField(required=False)
    roles = serializers.ListField(child=serializers.CharField(), required=False)


class AdminResetPasswordSerializer(serializers.Serializer):
    """管理员重置密码序列化器"""
    newPassword = serializers.CharField(min_length=6)
