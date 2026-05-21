from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status

from .response import ErrorCode


def custom_exception_handler(exc, context):
    """自定义异常处理"""
    # 先调用REST framework默认的异常处理
    response = exception_handler(exc, context)
    
    if response is not None:
        # 获取错误信息
        if isinstance(response.data, dict):
            # 提取第一个错误信息
            error_message = None
            for key, value in response.data.items():
                if isinstance(value, list):
                    error_message = value[0]
                else:
                    error_message = str(value)
                break
            
            if error_message is None:
                error_message = '请求参数错误'
        else:
            error_message = str(response.data)
        
        # 根据状态码设置错误码
        if response.status_code == 401:
            code = ErrorCode.UNAUTHORIZED
        elif response.status_code == 403:
            code = ErrorCode.FORBIDDEN
        elif response.status_code == 404:
            code = ErrorCode.NOT_FOUND
        elif response.status_code >= 500:
            code = ErrorCode.INTERNAL_ERROR
        else:
            code = ErrorCode.BAD_REQUEST
        
        return Response({
            'code': code,
            'message': error_message,
            'data': None
        }, status=response.status_code)
    
    # 处理非DRF异常
    return Response({
        'code': ErrorCode.INTERNAL_ERROR,
        'message': '服务器内部错误',
        'data': None
    }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
