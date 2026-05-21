from django.urls import path
from . import views

urlpatterns = [
    # 通知列表
    path('', views.NotificationListView.as_view(), name='notification_list'),
    path('delete-batch', views.BatchDeleteNotificationsView.as_view(), name='batch_delete_notifications'),
    path('<str:pk>/read', views.MarkNotificationReadView.as_view(), name='mark_notification_read'),
    path('read-all', views.MarkAllNotificationsReadView.as_view(), name='mark_all_notifications_read'),
    path('<str:pk>', views.NotificationDetailView.as_view(), name='notification_detail'),
]
