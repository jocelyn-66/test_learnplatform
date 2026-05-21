from django.urls import path
from . import views

urlpatterns = [
    # 作业管理
    path('assignments', views.TeacherAssignmentListCreateView.as_view(), name='teacher_assignments'),
    path('assignments/<str:pk>', views.TeacherAssignmentDetailView.as_view(), name='teacher_assignment_detail'),
    path('assignments/<str:pk>/publish', views.TeacherPublishAssignmentView.as_view(), name='teacher_publish_assignment'),
    path('assignments/<str:pk>/submissions', views.TeacherAssignmentSubmissionsView.as_view(), name='teacher_assignment_submissions'),
    path('assignments/<str:assignment_id>/submissions/<str:student_id>/grade', views.TeacherGradeSubmissionView.as_view(), name='teacher_grade_submission'),
    path('assignments/<str:pk>/auto-grade', views.TeacherAutoGradeView.as_view(), name='teacher_auto_grade'),
    
    # 通知管理
    path('notifications', views.TeacherNotificationListView.as_view(), name='teacher_notifications'),
    path('notifications/send', views.TeacherSendNotificationView.as_view(), name='teacher_send_notification'),
    path('notifications/<str:pk>', views.TeacherNotificationDetailView.as_view(), name='teacher_notification_detail'),
]
