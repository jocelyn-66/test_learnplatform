import uuid
from django.db import models
from userauth.models import User


class CourseType(models.TextChoices):
    """课程类型"""
    PUBLIC = 'PUBLIC', '公开'
    PRIVATE = 'PRIVATE', '私有'


class CourseStatus(models.TextChoices):
    """课程状态"""
    DRAFT = 'DRAFT', '草稿'
    PUBLISHED = 'PUBLISHED', '已发布'
    OFFLINE = 'OFFLINE', '已下架'


class Course(models.Model):
    """课程模型"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=200, verbose_name='课程标题')
    cover_url = models.URLField(blank=True, verbose_name='封面URL')
    description = models.TextField(blank=True, verbose_name='课程简介')
    about = models.TextField(blank=True, verbose_name='课程详情')
    type = models.CharField(
        max_length=20, 
        choices=CourseType.choices, 
        default=CourseType.PUBLIC,
        verbose_name='课程类型'
    )
    status = models.CharField(
        max_length=20, 
        choices=CourseStatus.choices, 
        default=CourseStatus.DRAFT,
        verbose_name='课程状态'
    )
    tags = models.JSONField(default=list, verbose_name='标签')
    teacher = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='courses', 
        verbose_name='讲师'
    )
    invite_code = models.CharField(max_length=20, blank=True, verbose_name='邀请码')
    total_lessons = models.IntegerField(default=0, verbose_name='总课时数')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'courses'
        verbose_name = '课程'
        verbose_name_plural = '课程'
        ordering = ['-created_at']
    
    def __str__(self):
        return self.title
    
    def update_total_lessons(self):
        """更新总课时数"""
        from chapters.models import Lesson
        self.total_lessons = Lesson.objects.filter(course=self).count()
        self.save(update_fields=['total_lessons'])


class CourseCategory(models.Model):
    """课程分类"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, verbose_name='分类名称')
    
    class Meta:
        db_table = 'course_categories'
        verbose_name = '课程分类'
        verbose_name_plural = '课程分类'
    
    def __str__(self):
        return self.name


class CourseJoinRecord(models.Model):
    """课程加入记录（用于私有课程）"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        verbose_name='用户'
    )
    course = models.ForeignKey(
        Course, 
        on_delete=models.CASCADE, 
        verbose_name='课程'
    )
    joined_at = models.DateTimeField(auto_now_add=True, verbose_name='加入时间')
    
    class Meta:
        db_table = 'course_join_records'
        verbose_name = '课程加入记录'
        verbose_name_plural = '课程加入记录'
        unique_together = ['user', 'course']
        ordering = ['-joined_at']
    
    def __str__(self):
        return f"{self.user.name} - {self.course.title}"
