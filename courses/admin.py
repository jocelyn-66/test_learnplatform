from django.contrib import admin
from .models import Course, CourseCategory, CourseJoinRecord


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ['title', 'teacher', 'type', 'status', 'total_lessons', 'created_at']
    list_filter = ['type', 'status', 'created_at']
    search_fields = ['title', 'teacher__name', 'teacher__email']
    ordering = ['-created_at']
    
    fieldsets = (
        (None, {'fields': ('title', 'teacher')}),
        ('课程信息', {'fields': ('cover_url', 'description', 'about', 'tags')}),
        ('设置', {'fields': ('type', 'status', 'invite_code', 'total_lessons')}),
        ('时间', {'fields': ('created_at', 'updated_at')}),
    )
    
    readonly_fields = ['created_at', 'updated_at']


@admin.register(CourseCategory)
class CourseCategoryAdmin(admin.ModelAdmin):
    list_display = ['name']
    search_fields = ['name']


@admin.register(CourseJoinRecord)
class CourseJoinRecordAdmin(admin.ModelAdmin):
    list_display = ['user', 'course', 'joined_at']
    list_filter = ['joined_at']
    search_fields = ['user__name', 'user__email', 'course__title']
    ordering = ['-joined_at']
