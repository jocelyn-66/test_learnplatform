import uuid
from django.db import models
from userauth.models import User
from courses.models import Course
from assignments.models import Assignment


class NotificationType(models.TextChoices):
    """通知类型"""
    COMMENT_REPLY = 'COMMENT_REPLY', '评论回复'
    SYSTEM = 'SYSTEM', '系统通知'
    ASSIGNMENT = 'ASSIGNMENT', '作业通知'
    COURSE = 'COURSE', '课程通知'


class Notification(models.Model):
    """通知消息"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='notifications',
        verbose_name='接收用户'
    )
    title = models.CharField(max_length=200, verbose_name='标题')
    content = models.TextField(verbose_name='内容')
    type = models.CharField(
        max_length=30,
        choices=NotificationType.choices,
        default=NotificationType.SYSTEM,
        verbose_name='通知类型'
    )
    read = models.BooleanField(default=False, verbose_name='是否已读')
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        verbose_name='关联课程'
    )
    course_title = models.CharField(max_length=200, blank=True, verbose_name='课程标题')
    sender_name = models.CharField(max_length=100, blank=True, verbose_name='发送者')
    link = models.URLField(blank=True, verbose_name='跳转链接')
    assignment = models.ForeignKey(
        Assignment,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        verbose_name='关联作业'
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        db_table = 'notifications'
        verbose_name = '通知'
        verbose_name_plural = '通知'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.name} - {self.title}"
