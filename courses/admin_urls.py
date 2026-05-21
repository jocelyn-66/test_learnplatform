from django.urls import path
from . import views

urlpatterns = [
    path('courses', views.AdminCourseListView.as_view(), name='admin_courses'),
    path('courses/<str:pk>/publish', views.AdminPublishCourseView.as_view(), name='admin_publish_course'),
    path('courses/<str:pk>/offline', views.AdminOfflineCourseView.as_view(), name='admin_offline_course'),
]
