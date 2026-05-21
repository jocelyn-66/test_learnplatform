"""
URL configuration for learn_platform project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Add an import:  from blog import urls as blog_urls
    2. Add a URL to urlpatterns:  path('blog/', include(blog_urls))
"""
from django.contrib import admin
from django.urls import path, include, re_path
from django.conf import settings
from django.conf.urls.static import static
from django.views.static import serve as static_serve
from ai_services.views import AiCourseCoverGenerateView, AiCourseCoverGenerateStatusView
from userauth.views import ChangePasswordView
from utils.video_stream import serve_video

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/auth/', include('userauth.urls')),
    path('api/courses/', include('courses.urls')),
    path('api/lessons/', include('chapters.lesson_urls')),
    path('api/teacher/', include('chapters.teacher_urls')),
    path('api/teacher/', include('assignments.teacher_urls')),
    path('api/student/', include('assignments.student_urls')),
    path('api/learning/', include('learning.urls')),
    path('api/notifications/', include('notifications.urls')),
    path('api/history/', include('history.urls')),
    path('api/ai/', include('ai_services.urls')),
    path('api/teacher/', include('resources.teacher_urls')),
    path('api/teacher/course-covers/generate', AiCourseCoverGenerateView.as_view(), name='teacher_ai_course_cover_generate'),
    path('api/teacher/course-covers/generate/<str:task_id>', AiCourseCoverGenerateStatusView.as_view(), name='teacher_ai_course_cover_generate_status'),
    path('api/admin/', include('userauth.admin_urls')),
    path('api/admin/', include('courses.admin_urls')),
    path('api/admin/', include('resources.admin_urls')),
    path('api/admin/', include('systemlogs.admin_urls')),
    # 兼容前端的密码修改接口路径
    path('api/user/change-password', ChangePasswordView.as_view(), name='user_change_password'),
]

if settings.DEBUG:
    # 使用支持 Range 请求的视频流服务
    # 视频文件使用自定义的 serve_video，其他媒体文件使用默认的 static_serve
    def media_serve(request, path):
        """根据文件类型选择合适的服务方式"""
        # 视频文件使用支持 Range 请求的服务
        if path.lower().endswith(('.mp4', '.webm', '.ogg', '.mov', '.avi', '.mkv')):
            return serve_video(request, path, settings.MEDIA_ROOT)
        # 其他文件使用默认服务
        return static_serve(request, path, document_root=settings.MEDIA_ROOT)
    
    urlpatterns += [
        re_path(r'^media/(?P<path>.*)$', media_serve),
    ]
