from django.contrib import admin
from .models import Resource, ResourceOfflineRecord


@admin.register(Resource)
class ResourceAdmin(admin.ModelAdmin):
    list_display = ['name', 'course', 'type', 'status', 'uploader', 'created_at']
    list_filter = ['type', 'status', 'created_at']
    search_fields = ['name', 'course__title', 'uploader__name']
    ordering = ['-created_at']


@admin.register(ResourceOfflineRecord)
class ResourceOfflineRecordAdmin(admin.ModelAdmin):
    list_display = ['resource_title', 'course_title', 'offline_by', 'offline_at']
    list_filter = ['offline_at']
    search_fields = ['resource_title', 'course_title', 'reason']
    ordering = ['-offline_at']
