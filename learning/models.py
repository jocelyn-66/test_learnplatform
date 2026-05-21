import uuid
from django.db import models
from userauth.models import User
from courses.models import Course
from chapters.models import Lesson


class LearningRecord(models.Model):
    """学习记录"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='learning_records',
        verbose_name='用户'
    )
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        verbose_name='课程'
    )
    lesson = models.ForeignKey(
        Lesson,
        on_delete=models.CASCADE,
        verbose_name='课时'
    )
    progress_pct = models.IntegerField(default=0, verbose_name='学习进度(%)')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'learning_records'
        verbose_name = '学习记录'
        verbose_name_plural = '学习记录'
        unique_together = ['user', 'lesson']
        ordering = ['-updated_at']

    def __str__(self):
        return f"{self.user.name} - {self.lesson.title} ({self.progress_pct}%)"
