from rest_framework.response import Response


def ok(data=None, message='success'):
    """成功响应"""
    return Response({
        'code': 0,
        'message': message,
        'data': data
    })


def error(code, message, status_code=400):
    """错误响应"""
    return Response({
        'code': code,
        'message': message,
        'data': None
    }, status=status_code)


class ErrorCode:
    """错误码定义"""
    SUCCESS = 0
    BAD_REQUEST = 40000
    UNAUTHORIZED = 40100
    FORBIDDEN = 40300
    NOT_FOUND = 40400
    INTERNAL_ERROR = 50000
    
    # 认证相关
    INVALID_CREDENTIALS = 40101
    TOKEN_EXPIRED = 40102
    TOKEN_INVALID = 40103
    
    # 权限相关
    PERMISSION_DENIED = 40301
    INVITE_REQUIRED = 40302
    
    # 业务相关
    USER_EXISTS = 40001
    USER_NOT_FOUND = 40401
    COURSE_NOT_FOUND = 40402
    ASSIGNMENT_NOT_FOUND = 40403
    RESOURCE_NOT_FOUND = 40404
    INVALID_VERIFICATION_CODE = 40002
