import uuid
from django.db import models
from userauth.models import User
from courses.models import Course
from chapters.models import Lesson


class HistoryTargetType(models.TextChoices):
    """浏览目标类型"""
    COURSE = 'course', '课程'
    LESSON = 'lesson', '课时'


class BrowsingHistory(models.Model):
    """浏览历史"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='browsing_history',
        verbose_name='用户'
    )
    target_type = models.CharField(
        max_length=20,
        choices=HistoryTargetType.choices,
        verbose_name='目标类型'
    )
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        verbose_name='课程'
    )
    course_title = models.CharField(max_length=200, verbose_name='课程标题')
    lesson = models.ForeignKey(
        Lesson,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        verbose_name='课时'
    )
    lesson_title = models.CharField(max_length=200, blank=True, verbose_name='课时标题')
    visited_at = models.DateTimeField(auto_now_add=True, verbose_name='访问时间')

    class Meta:
        db_table = 'browsing_history'
        verbose_name = '浏览历史'
        verbose_name_plural = '浏览历史'
        ordering = ['-visited_at']

    def __str__(self):
        return f"{self.user.name} - {self.course_title}"


class BrowsingHistorySettings(models.Model):
    """浏览历史设置"""
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='history_settings',
        verbose_name='用户'
    )
    enabled = models.BooleanField(default=True, verbose_name='是否启用')
    retention_days = models.IntegerField(null=True, blank=True, verbose_name='保留天数')

    class Meta:
        db_table = 'browsing_history_settings'
        verbose_name = '浏览历史设置'
        verbose_name_plural = '浏览历史设置'

    def __str__(self):
        return f"{self.user.name} - {'启用' if self.enabled else '禁用'}"
