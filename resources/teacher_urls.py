from django.urls import path
from . import views

urlpatterns = [
    # 资源管理
    path('courses/<str:course_id>/resources', views.TeacherResourceListView.as_view(), name='teacher_resources'),
    path('courses/<str:course_id>/resources/upload', views.TeacherUploadResourceView.as_view(), name='teacher_upload_resource'),
    path('courses/<str:course_id>/resources/upload-file', views.TeacherUploadFileView.as_view(), name='teacher_upload_file'),
    path('resources/<str:pk>', views.TeacherResourceDetailView.as_view(), name='teacher_resource_detail'),
    
    # 管理员资源管理
    path('admin/courses/<str:course_id>/resources', views.AdminCourseResourcesView.as_view(), name='admin_course_resources'),
    path('admin/resources/<str:pk>/warn', views.AdminWarnResourceView.as_view(), name='admin_warn_resource'),
    path('admin/resources/<str:pk>/offline', views.AdminOfflineResourceView.as_view(), name='admin_offline_resource'),
    path('admin/resources/offline-records', views.AdminOfflineRecordsView.as_view(), name='admin_offline_records'),
]
