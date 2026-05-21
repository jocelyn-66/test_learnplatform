from django.contrib import admin
from .models import Chapter, Lesson


@admin.register(Chapter)
class ChapterAdmin(admin.ModelAdmin):
    list_display = ['title', 'course', 'order', 'created_at']
    list_filter = ['course', 'created_at']
    search_fields = ['title', 'course__title']
    ordering = ['order', 'created_at']


@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    list_display = ['title', 'chapter', 'type', 'duration_sec', 'order', 'created_at']
    list_filter = ['type', 'created_at']
    search_fields = ['title', 'chapter__title', 'chapter__course__title']
    ordering = ['order', 'created_at']
