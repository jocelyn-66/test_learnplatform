"""
支持 HTTP Range 请求的视频流服务
用于替代 Django 默认的 static.serve，支持视频播放所需的 Range 请求
"""

import os
import re
from django.http import FileResponse, HttpResponse, HttpResponseNotModified
from django.utils.http import http_date
from django.utils.timezone import now
from mimetypes import guess_type


RANGE_RE = re.compile(r'bytes=(\d+)-(\d*)')


def serve_video(request, path, document_root):
    """
    支持 Range 请求的视频文件服务
    
    Args:
        request: HTTP 请求对象
        path: 文件路径（相对于 document_root）
        document_root: 文件根目录
    
    Returns:
        HttpResponse: 文件响应，支持 Range 请求
    """
    full_path = os.path.join(document_root, path)
    
    # 安全检查：确保文件在 document_root 内
    real_path = os.path.realpath(full_path)
    real_root = os.path.realpath(document_root)
    if not real_path.startswith(real_root):
        return HttpResponse('Forbidden', status=403)
    
    if not os.path.exists(full_path):
        return HttpResponse('Not Found', status=404)
    
    if not os.path.isfile(full_path):
        return HttpResponse('Not a file', status=404)
    
    # 获取文件信息
    file_size = os.path.getsize(full_path)
    file_stat = os.stat(full_path)
    last_modified = http_date(file_stat.st_mtime)
    
    # 检查 If-Modified-Since 头
    if_modified_since = request.META.get('HTTP_IF_MODIFIED_SINCE')
    if if_modified_since and if_modified_since == last_modified:
        return HttpResponseNotModified()
    
    # 猜测 MIME 类型
    content_type, _ = guess_type(full_path)
    if not content_type:
        content_type = 'application/octet-stream'
    
    # 处理 Range 请求
    range_header = request.META.get('HTTP_RANGE', '')
    
    if range_header:
        match = RANGE_RE.match(range_header)
        if match:
            start = int(match.group(1))
            end = int(match.group(2)) if match.group(2) else file_size - 1
            
            # 确保范围有效
            if start >= file_size:
                response = HttpResponse('Range Not Satisfiable', status=416)
                response['Content-Range'] = f'bytes */{file_size}'
                return response
            
            if end >= file_size:
                end = file_size - 1
            
            length = end - start + 1
            
            # 创建 Range 响应
            response = FileResponse(
                _file_iterator(full_path, start, length),
                status=206,
                content_type=content_type,
            )
            response['Content-Range'] = f'bytes {start}-{end}/{file_size}'
            response['Content-Length'] = str(length)
            response['Accept-Ranges'] = 'bytes'
            response['Last-Modified'] = last_modified
            return response
    
    # 普通请求（非 Range）
    response = FileResponse(
        open(full_path, 'rb'),
        content_type=content_type,
    )
    response['Content-Length'] = str(file_size)
    response['Accept-Ranges'] = 'bytes'
    response['Last-Modified'] = last_modified
    
    return response


def _file_iterator(file_path, start, length, chunk_size=8192):
    """
    文件迭代器，用于流式传输指定范围的内容
    
    Args:
        file_path: 文件路径
        start: 起始字节位置
        length: 要读取的字节数
        chunk_size: 每次读取的块大小
    
    Yields:
        bytes: 文件内容块
    """
    with open(file_path, 'rb') as f:
        f.seek(start)
        remaining = length
        while remaining > 0:
            chunk = f.read(min(chunk_size, remaining))
            if not chunk:
                break
            yield chunk
            remaining -= len(chunk)
