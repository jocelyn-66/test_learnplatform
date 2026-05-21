from django.contrib import admin
from .models import LearningRecord


@admin.register(LearningRecord)
class LearningRecordAdmin(admin.ModelAdmin):
    list_display = ['user', 'course', 'lesson', 'progress_pct', 'updated_at']
    list_filter = ['progress_pct', 'updated_at']
    search_fields = ['user__name', 'user__email', 'course__title', 'lesson__title']
    ordering = ['-updated_at']
