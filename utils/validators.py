import re
from django.core.exceptions import ValidationError


def validate_email(email):
    """验证邮箱格式"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    if not re.match(pattern, email):
        raise ValidationError('请输入有效的邮箱地址')


def validate_password(password):
    """验证密码强度"""
    if len(password) < 6:
        raise ValidationError('密码长度至少6位')
    return True


def validate_phone(phone):
    """验证手机号格式"""
    pattern = r'^1[3-9]\d{9}$'
    if not re.match(pattern, phone):
        raise ValidationError('请输入有效的手机号码')
