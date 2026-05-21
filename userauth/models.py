import uuid
from django.contrib.auth.models import AbstractUser
from django.db import models


class Role(models.TextChoices):
    """用户角色"""
    GUEST = 'Guest', '访客'
    STUDENT = 'Student', '学生'
    TEACHER = 'Teacher', '老师'
    ADMIN = 'Admin', '管理员'


class User(AbstractUser):
    """用户模型"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, verbose_name='姓名', blank=True)
    email = models.EmailField(unique=True, verbose_name='邮箱')
    roles = models.JSONField(default=list, verbose_name='角色列表')  # ['Student', 'Teacher']
    disabled = models.BooleanField(default=False, verbose_name='是否禁用')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    # 使用email作为登录字段
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username', 'name']
    
    class Meta:
        db_table = 'users'
        verbose_name = '用户'
        verbose_name_plural = '用户'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.name} ({self.email})"
    
    def has_role(self, role):
        """检查用户是否有指定角色"""
        return role in self.roles
    
    def is_teacher(self):
        """是否是老师"""
        return self.has_role(Role.TEACHER)
    
    def is_student(self):
        """是否是学生"""
        return self.has_role(Role.STUDENT)
    
    def is_admin(self):
        """是否是管理员"""
        return self.has_role(Role.ADMIN)


class VerificationCode(models.Model):
    """验证码模型"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(verbose_name='邮箱')
    code = models.CharField(max_length=10, verbose_name='验证码')
    created_at = models.BigIntegerField(verbose_name='创建时间戳')
    expires_at = models.BigIntegerField(verbose_name='过期时间戳')
    
    class Meta:
        db_table = 'verification_codes'
        verbose_name = '验证码'
        verbose_name_plural = '验证码'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.email}: {self.code}"
