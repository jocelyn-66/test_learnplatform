from django.urls import path
from . import views

urlpatterns = [
    # 浏览历史
    path('', views.HistoryListView.as_view(), name='history_list'),
    path('settings', views.HistorySettingsView.as_view(), name='history_settings'),
    path('record', views.RecordHistoryView.as_view(), name='record_history'),
    path('<str:pk>', views.HistoryDetailView.as_view(), name='history_detail'),
    path('clear', views.ClearHistoryView.as_view(), name='clear_history'),
]
