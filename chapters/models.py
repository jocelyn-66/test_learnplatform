import uuid
from django.db import models
from courses.models import Course
from resources.models import Resource


class InviteCodeAction(models.TextChoices):
    """邀请码操作类型"""
    MANUAL_UPDATE = 'MANUAL_UPDATE', '手动修改'
    RANDOM_RESET = 'RANDOM_RESET', '随机刷新'
    BATCH_RESET = 'BATCH_RESET', '批量刷新'


class InviteCodeLog(models.Model):
    """邀请码操作日志"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='invite_code_logs',
        verbose_name='课程'
    )
    course_title = models.CharField(max_length=200, verbose_name='课程标题')
    action = models.CharField(
        max_length=20,
        choices=InviteCodeAction.choices,
        verbose_name='操作类型'
    )
    old_code = models.CharField(max_length=50, blank=True, null=True, verbose_name='旧邀请码')
    new_code = models.CharField(max_length=50, verbose_name='新邀请码')
    operator_id = models.CharField(max_length=64, verbose_name='操作人ID')
    operator_name = models.CharField(max_length=100, verbose_name='操作人姓名')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        db_table = 'invite_code_logs'
        verbose_name = '邀请码操作日志'
        verbose_name_plural = '邀请码操作日志'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.operator_name} - {self.get_action_display()} - {self.course_title}"


class Chapter(models.Model):
    """章节模型"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    course = models.ForeignKey(
        Course, 
        on_delete=models.CASCADE, 
        related_name='chapters', 
        verbose_name='所属课程'
    )
    title = models.CharField(max_length=200, verbose_name='章节标题')
    order = models.IntegerField(default=0, verbose_name='排序')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    
    class Meta:
        db_table = 'chapters'
        verbose_name = '章节'
        verbose_name_plural = '章节'
        ordering = ['order', 'created_at']
    
    def __str__(self):
        return f"{self.course.title} - {self.title}"


class LessonType(models.TextChoices):
    """课时类型"""
    VIDEO = 'VIDEO', '视频'
    DOC = 'DOC', '文档'


class Lesson(models.Model):
    """课时模型"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    course = models.ForeignKey(
        Course, 
        on_delete=models.CASCADE, 
        related_name='lessons', 
        verbose_name='所属课程'
    )
    chapter = models.ForeignKey(
        Chapter, 
        on_delete=models.CASCADE, 
        related_name='lessons', 
        verbose_name='所属章节'
    )
    title = models.CharField(max_length=200, verbose_name='课时标题')
    type = models.CharField(
        max_length=20, 
        choices=LessonType.choices, 
        default=LessonType.VIDEO,
        verbose_name='课时类型'
    )
    duration_sec = models.IntegerField(null=True, blank=True, verbose_name='视频时长(秒)')
    video_url = models.URLField(blank=True, verbose_name='视频URL')
    doc_markdown = models.TextField(blank=True, verbose_name='文档内容')
    resource = models.ForeignKey(
        Resource, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        verbose_name='关联资源'
    )
    order = models.IntegerField(default=0, verbose_name='排序')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'lessons'
        verbose_name = '课时'
        verbose_name_plural = '课时'
        ordering = ['order', 'created_at', 'id']
    
    def __str__(self):
        return f"{self.chapter.title} - {self.title}"
    
    def save(self, *args, **kwargs):
        """保存时更新课程总课时数"""
        is_new = self.pk is None
        super().save(*args, **kwargs)
        if is_new:
            self.course.update_total_lessons()
