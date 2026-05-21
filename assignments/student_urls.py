from django.urls import path
from . import views

urlpatterns = [
    # 学生作业
    path('assignments', views.StudentAssignmentListView.as_view(), name='student_assignments'),
    path('assignments/<str:pk>', views.StudentAssignmentDetailView.as_view(), name='student_assignment_detail'),
    path('assignments/<str:pk>/submit', views.StudentSubmitAssignmentView.as_view(), name='student_submit_assignment'),
    path('assignments/<str:pk>/comments', views.StudentAssignmentCommentsView.as_view(), name='student_assignment_comments'),
    
    # 学生课程
    path('courses', views.StudentCourseListView.as_view(), name='student_courses'),
]
