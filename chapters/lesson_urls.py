from django.urls import path
from . import views

urlpatterns = [
    # 课时详情
    path('<str:pk>', views.LessonDetailView.as_view(), name='lesson_detail'),
]
