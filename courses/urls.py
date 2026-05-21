from django.urls import path
from . import views

urlpatterns = [
    # 课程列表和详情
    path('', views.CourseListView.as_view(), name='course_list'),
    path('<str:pk>', views.CourseDetailView.as_view(), name='course_detail'),
    path('<str:pk>/access', views.CourseAccessView.as_view(), name='course_access'),
    path('<str:pk>/join', views.JoinCourseView.as_view(), name='join_course'),
    path('<str:pk>/join-with-invite', views.JoinWithInviteCodeView.as_view(), name='join_with_invite'),
    path('<str:pk>/chapters', views.CourseChaptersView.as_view(), name='course_chapters'),
    path('<str:pk>/resources', views.CourseResourcesView.as_view(), name='course_resources'),
    path('<str:pk>/notifications', views.CourseNotificationsView.as_view(), name='course_notifications'),
    
    # 管理员课程管理
    path('admin/list', views.AdminCourseListView.as_view(), name='admin_course_list'),
    path('admin/courses', views.AdminCourseListView.as_view(), name='admin_courses'),
    path('<str:pk>/admin/publish', views.AdminPublishCourseView.as_view(), name='admin_publish_course'),
    path('<str:pk>/admin/offline', views.AdminOfflineCourseView.as_view(), name='admin_offline_course'),
    
    # 分类管理
    path('categories', views.CourseCategoryListView.as_view(), name='course_categories'),
]
