import uuid

from django.conf import settings
from django.db import models


class AiConversation(models.Model):
    """AI 答疑会话"""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='ai_conversations',
        verbose_name='用户',
    )
    title = models.CharField(max_length=120, verbose_name='会话标题')
    context_label = models.CharField(max_length=200, blank=True, verbose_name='上下文标签')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'ai_conversations'
        verbose_name = 'AI会话'
        verbose_name_plural = 'AI会话'
        ordering = ['-updated_at']
        indexes = [
            models.Index(fields=['user', '-updated_at']),
        ]

    def __str__(self):
        return f'{self.user_id} - {self.title}'


class AiMessage(models.Model):
    """AI 答疑消息"""

    ROLE_CHOICES = (
        ('user', '用户'),
        ('assistant', 'AI助手'),
    )
    STATUS_CHOICES = (
        ('sent', '已发送'),
        ('streaming', '生成中'),
        ('fallback', '兜底'),
        ('error', '错误'),
        ('stopped', '已停止'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    conversation = models.ForeignKey(
        AiConversation,
        on_delete=models.CASCADE,
        related_name='messages',
        verbose_name='会话',
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, verbose_name='角色')
    content = models.TextField(verbose_name='内容')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='sent', verbose_name='状态')
    metadata = models.JSONField(default=dict, blank=True, verbose_name='元数据')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        db_table = 'ai_messages'
        verbose_name = 'AI消息'
        verbose_name_plural = 'AI消息'
        ordering = ['created_at']
        indexes = [
            models.Index(fields=['conversation', 'created_at']),
        ]

    def __str__(self):
        return f'{self.conversation_id} - {self.role}: {self.content[:30]}'
