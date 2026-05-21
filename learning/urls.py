from django.urls import path
from . import views

urlpatterns = [
    # 学习记录
    path('progress', views.UpdateLearningProgressView.as_view(), name='update_learning_progress'),
    path('records', views.LearningRecordListView.as_view(), name='learning_records'),
]
