from django.contrib import admin
from .models import BrowsingHistory, BrowsingHistorySettings


@admin.register(BrowsingHistory)
class BrowsingHistoryAdmin(admin.ModelAdmin):
    list_display = ['user', 'target_type', 'course_title', 'visited_at']
    list_filter = ['target_type', 'visited_at']
    search_fields = ['user__name', 'user__email', 'course_title', 'lesson_title']
    ordering = ['-visited_at']


@admin.register(BrowsingHistorySettings)
class BrowsingHistorySettingsAdmin(admin.ModelAdmin):
    list_display = ['user', 'enabled', 'retention_days']
    list_filter = ['enabled']
    search_fields = ['user__name', 'user__email']
