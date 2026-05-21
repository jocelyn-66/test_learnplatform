from django.urls import path
from . import views

urlpatterns = [
    # 老师课程管理
    path('courses', views.TeacherCourseListCreateView.as_view(), name='teacher_courses'),
    path('courses/<str:pk>', views.TeacherCourseDetailView.as_view(), name='teacher_course_detail'),
    path('courses/<str:pk>/publish', views.TeacherPublishCourseView.as_view(), name='teacher_publish_course'),
    path('courses/<str:pk>/offline', views.TeacherOfflineCourseView.as_view(), name='teacher_offline_course'),
    
    # 章节管理
    path('courses/<str:course_id>/chapters', views.TeacherChapterListView.as_view(), name='teacher_chapters'),
    path('courses/<str:course_id>/chapters/reorder', views.TeacherChapterReorderView.as_view(), name='teacher_chapters_reorder'),
    path('chapters/<str:pk>', views.TeacherChapterDetailView.as_view(), name='teacher_chapter_detail'),
    
    # 课时管理
    path('chapters/<str:chapter_id>/lessons', views.TeacherLessonListView.as_view(), name='teacher_lessons'),
    path('chapters/<str:chapter_id>/lessons/reorder', views.TeacherLessonReorderView.as_view(), name='teacher_lessons_reorder'),
    path('lessons/<str:pk>', views.TeacherLessonDetailView.as_view(), name='teacher_lesson_detail'),
    path('lessons/<str:pk>/attach-resource', views.TeacherAttachResourceView.as_view(), name='teacher_attach_resource'),
    
    # 学生管理
    path('students', views.TeacherStudentListView.as_view(), name='teacher_students'),
    path('courses/<str:course_id>/students', views.TeacherCourseStudentsView.as_view(), name='teacher_course_students'),
    path('students/<str:pk>', views.TeacherStudentDetailView.as_view(), name='teacher_student_detail'),
    path('students/<str:pk>/learning-records', views.TeacherStudentLearningRecordsView.as_view(), name='teacher_student_learning_records'),
    path('students/<str:pk>/assignments', views.TeacherStudentAssignmentsView.as_view(), name='teacher_student_assignments'),
    
    # 邀请码管理
    path('courses/<str:course_id>/invite', views.TeacherInviteCodeView.as_view(), name='teacher_invite_code'),
    path('courses/<str:course_id>/invite/reset', views.TeacherResetInviteCodeView.as_view(), name='teacher_reset_invite_code'),
    path('invites', views.TeacherInviteListView.as_view(), name='teacher_invites'),
    path('invites/batch-reset', views.TeacherBatchResetInviteView.as_view(), name='teacher_batch_reset_invite'),
    path('invites/logs', views.TeacherInviteLogsView.as_view(), name='teacher_invite_logs'),
]
