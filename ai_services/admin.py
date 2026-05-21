from django.contrib import admin

from .models import AiConversation, AiMessage


@admin.register(AiConversation)
class AiConversationAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'title', 'context_label', 'updated_at')
    list_filter = ('created_at', 'updated_at')
    search_fields = ('title', 'user__name', 'user__email')


@admin.register(AiMessage)
class AiMessageAdmin(admin.ModelAdmin):
    list_display = ('id', 'conversation', 'role', 'status', 'created_at')
    list_filter = ('role', 'status', 'created_at')
    search_fields = ('content', 'conversation__title')
