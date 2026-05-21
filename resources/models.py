import uuid
from django.db import models
from userauth.models import User
from courses.models import Course


class ResourceType(models.TextChoices):
    """资源类型"""
    VIDEO = 'VIDEO', '视频'
    DOC = 'DOC', '文档'


class DocSubType(models.TextChoices):
    """文档子类型"""
    MARKDOWN = 'MARKDOWN', 'Markdown'
    WORD = 'WORD', 'Word'
    PPT = 'PPT', 'PPT'
    PDF = 'PDF', 'PDF'
    OTHER = 'OTHER', '其他'


class ResourceStatus(models.TextChoices):
    """资源状态"""
    NORMAL = 'NORMAL', '正常'
    REVIEWING = 'REVIEWING', '审核中'
    OFFLINE = 'OFFLINE', '已下架'


class Resource(models.Model):
    """课程资源"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    course = models.ForeignKey(
        Course, 
        on_delete=models.CASCADE, 
        related_name='resources', 
        verbose_name='所属课程'
    )
    uploader = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        verbose_name='上传者'
    )
    type = models.CharField(
        max_length=20, 
        choices=ResourceType.choices, 
        verbose_name='资源类型'
    )
    name = models.CharField(max_length=200, verbose_name='资源名称')
    size = models.BigIntegerField(null=True, blank=True, verbose_name='文件大小')
    video_url = models.URLField(blank=True, verbose_name='视频URL')
    doc_markdown = models.TextField(blank=True, verbose_name='文档内容')
    doc_sub_type = models.CharField(
        max_length=20, 
        choices=DocSubType.choices, 
        blank=True, 
        verbose_name='文档子类型'
    )
    file_ext = models.CharField(max_length=20, blank=True, verbose_name='文件扩展名')
    file_url = models.URLField(blank=True, verbose_name='文件下载地址')
    status = models.CharField(
        max_length=20, 
        choices=ResourceStatus.choices, 
        default=ResourceStatus.NORMAL,
        verbose_name='资源状态'
    )
    warning_count = models.IntegerField(default=0, verbose_name='警告次数')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'resources'
        verbose_name = '资源'
        verbose_name_plural = '资源'
        ordering = ['-created_at']
    
    def __str__(self):
        return self.name


class ResourceOfflineRecord(models.Model):
    """资源下架记录"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    resource = models.ForeignKey(
        Resource, 
        on_delete=models.CASCADE, 
        verbose_name='资源'
    )
    resource_title = models.CharField(max_length=200, verbose_name='资源标题')
    course = models.ForeignKey(
        Course, 
        on_delete=models.CASCADE, 
        verbose_name='课程'
    )
    course_title = models.CharField(max_length=200, verbose_name='课程标题')
    reason = models.TextField(verbose_name='下架原因')
    offline_by = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        verbose_name='下架人'
    )
    offline_at = models.DateTimeField(auto_now_add=True, verbose_name='下架时间')
    uploader = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='offline_records', 
        verbose_name='上传者'
    )
    uploader_name = models.CharField(max_length=100, verbose_name='上传者姓名')
    
    class Meta:
        db_table = 'resource_offline_records'
        verbose_name = '资源下架记录'
        verbose_name_plural = '资源下架记录'
        ordering = ['-offline_at']
    
    def __str__(self):
        return f"{self.resource_title} - {self.reason[:20]}"
