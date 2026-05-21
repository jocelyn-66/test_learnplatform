import uuid
from django.db import models
from userauth.models import User, Role


class LogAction(models.TextChoices):
    """日志操作类型"""
    PUBLISH_COURSE = 'PUBLISH_COURSE', '发布课程'
    UPDATE_COURSE = 'UPDATE_COURSE', '更新课程'
    PUBLISH_ASSIGNMENT = 'PUBLISH_ASSIGNMENT', '发布作业'
    SUBMIT_ASSIGNMENT = 'SUBMIT_ASSIGNMENT', '提交作业'
    CREATE_CHAPTER = 'CREATE_CHAPTER', '创建章节'
    CREATE_LESSON = 'CREATE_LESSON', '创建课时'
    PUBLISH_NOTIFICATION = 'PUBLISH_NOTIFICATION', '发布通知'
    VIEW_COURSE = 'VIEW_COURSE', '查看课程'
    VIEW_ASSIGNMENT = 'VIEW_ASSIGNMENT', '查看作业'
    LOGIN = 'LOGIN', '登录'
    LOGOUT = 'LOGOUT', '登出'
    REGISTER = 'REGISTER', '注册'


class SystemLog(models.Model):
    """系统日志"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        verbose_name='用户'
    )
    user_name = models.CharField(max_length=100, verbose_name='用户姓名')
    user_role = models.CharField(
        max_length=20,
        choices=Role.choices,
        verbose_name='用户角色'
    )
    action = models.CharField(
        max_length=50,
        choices=LogAction.choices,
        verbose_name='操作类型'
    )
    target_type = models.CharField(max_length=50, verbose_name='目标类型')
    target_id = models.CharField(max_length=64, blank=True, verbose_name='目标ID')
    target_name = models.CharField(max_length=200, blank=True, verbose_name='目标名称')
    details = models.TextField(blank=True, verbose_name='详情')
    ip = models.GenericIPAddressField(null=True, blank=True, verbose_name='IP地址')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        db_table = 'system_logs'
        verbose_name = '系统日志'
        verbose_name_plural = '系统日志'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user_name} - {self.get_action_display()} - {self.target_name}"
