from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response


class CustomPagination(PageNumberPagination):
    """自定义分页器 - 返回前端期望的 flat 结构"""
    page_size = 10
    page_size_query_param = 'pageSize'
    max_page_size = 100
    page_query_param = 'page'

    def get_paginated_response(self, data):
        return Response({
            'code': 0,
            'message': 'success',
            'data': {
                'list': data,
                'page': self.page.number,
                'pageSize': self.get_page_size(self.request),
                'total': self.page.paginator.count,
            }
        })
