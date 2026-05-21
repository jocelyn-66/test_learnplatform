from django.urls import path

from . import views

urlpatterns = [
    path('assistant/conversations', views.AiConversationListCreateView.as_view(), name='ai_assistant_conversations'),
    path(
        'assistant/conversations/<str:pk>/messages',
        views.AiConversationMessagesView.as_view(),
        name='ai_assistant_conversation_messages',
    ),
    path(
        'assistant/conversations/<str:pk>',
        views.AiConversationDeleteView.as_view(),
        name='ai_assistant_conversation_delete',
    ),
    path('assistant/chat/stream', views.AiAssistantStreamChatView.as_view(), name='ai_assistant_chat_stream'),
]
