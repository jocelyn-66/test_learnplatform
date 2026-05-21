from django.contrib import admin
from .models import Assignment, AssignmentQuestion, AssignmentSubmission, AssignmentComment


@admin.register(Assignment)
class AssignmentAdmin(admin.ModelAdmin):
    list_display = ['title', 'course', 'status', 'total_score', 'deadline', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['title', 'course__title']
    ordering = ['-created_at']


@admin.register(AssignmentQuestion)
class AssignmentQuestionAdmin(admin.ModelAdmin):
    list_display = ['assignment', 'type', 'score', 'order']
    list_filter = ['type']
    search_fields = ['content', 'assignment__title']
    ordering = ['order']


@admin.register(AssignmentSubmission)
class AssignmentSubmissionAdmin(admin.ModelAdmin):
    list_display = ['assignment', 'student', 'total_score', 'submitted_at', 'graded_at']
    list_filter = ['submitted_at', 'graded_at']
    search_fields = ['student__name', 'student__email', 'assignment__title']
    ordering = ['-submitted_at']


@admin.register(AssignmentComment)
class AssignmentCommentAdmin(admin.ModelAdmin):
    list_display = ['assignment', 'user', 'content', 'created_at']
    list_filter = ['created_at']
    search_fields = ['content', 'user__name', 'assignment__title']
    ordering = ['created_at']
