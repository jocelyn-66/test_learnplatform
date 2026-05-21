import uuid
from django.db import models
from userauth.models import User
from courses.models import Course


class AssignmentStatus(models.TextChoices):
    """作业状态"""
    DRAFT = 'DRAFT', '草稿'
    PUBLISHED = 'PUBLISHED', '已发布'
    SCHEDULED = 'SCHEDULED', '定时发布'
    ARCHIVED = 'ARCHIVED', '已归档'


class QuestionType(models.TextChoices):
    """题目类型"""
    SINGLE_CHOICE = 'SINGLE_CHOICE', '单选题'
    MULTIPLE_CHOICE = 'MULTIPLE_CHOICE', '多选题'
    TRUE_FALSE = 'TRUE_FALSE', '判断题'
    FILL_BLANK = 'FILL_BLANK', '填空题'
    SUBJECTIVE = 'SUBJECTIVE', '简答题'
    FILE_UPLOAD = 'FILE_UPLOAD', '文件上传'
    CODE = 'CODE', '编程题'


class Assignment(models.Model):
    """作业模型"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='assignments',
        verbose_name='所属课程'
    )
    title = models.CharField(max_length=200, verbose_name='作业标题')
    description = models.TextField(blank=True, verbose_name='作业描述')
    deadline = models.DateTimeField(null=True, blank=True, verbose_name='截止时间')
    total_score = models.IntegerField(default=100, verbose_name='总分')
    status = models.CharField(
        max_length=20,
        choices=AssignmentStatus.choices,
        default=AssignmentStatus.DRAFT,
        verbose_name='作业状态'
    )
    scheduled_publish_at = models.DateTimeField(null=True, blank=True, verbose_name='定时发布时间')
    assigned_to = models.JSONField(default=list, verbose_name='指定学生')  # 'ALL' 或 [user_id]
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'assignments'
        verbose_name = '作业'
        verbose_name_plural = '作业'
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    def is_assigned_to(self, student):
        """检查作业是否分配给学生"""
        if self.assigned_to == 'ALL' or self.assigned_to == ['ALL']:
            return True
        return str(student.id) in self.assigned_to


class AssignmentQuestion(models.Model):
    """作业题目"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    assignment = models.ForeignKey(
        Assignment,
        on_delete=models.CASCADE,
        related_name='questions',
        verbose_name='所属作业'
    )
    type = models.CharField(
        max_length=30,
        choices=QuestionType.choices,
        verbose_name='题型'
    )
    content = models.TextField(verbose_name='题目内容')
    options = models.JSONField(default=list, blank=True, verbose_name='选项')
    answer = models.JSONField(default=list, blank=True, verbose_name='正确答案')
    score = models.IntegerField(default=10, verbose_name='分值')
    order = models.IntegerField(default=0, verbose_name='排序')
    allow_file_upload = models.BooleanField(default=False, verbose_name='允许文件上传')
    code_language = models.CharField(max_length=50, blank=True, verbose_name='编程语言')
    code_template = models.TextField(blank=True, verbose_name='代码模板')
    code_answer = models.TextField(blank=True, verbose_name='参考答案')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        db_table = 'assignment_questions'
        verbose_name = '作业题目'
        verbose_name_plural = '作业题目'
        ordering = ['order', 'created_at', 'id']

    def __str__(self):
        return f"{self.assignment.title} - 题目{self.order}"


class AssignmentSubmission(models.Model):
    """作业提交"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    assignment = models.ForeignKey(
        Assignment,
        on_delete=models.CASCADE,
        related_name='submissions',
        verbose_name='所属作业'
    )
    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='submissions',
        verbose_name='学生'
    )
    answers = models.JSONField(default=list, verbose_name='答案')
    total_score = models.IntegerField(null=True, blank=True, verbose_name='得分')
    feedback = models.TextField(blank=True, verbose_name='评语')
    submitted_at = models.DateTimeField(auto_now_add=True, verbose_name='提交时间')
    graded_at = models.DateTimeField(null=True, blank=True, verbose_name='批改时间')

    class Meta:
        db_table = 'assignment_submissions'
        verbose_name = '作业提交'
        verbose_name_plural = '作业提交'
        unique_together = ['assignment', 'student']
        ordering = ['-submitted_at']

    def __str__(self):
        return f"{self.student.name} - {self.assignment.title}"


class AssignmentComment(models.Model):
    """作业评论"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    assignment = models.ForeignKey(
        Assignment,
        on_delete=models.CASCADE,
        related_name='comments',
        verbose_name='所属作业'
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        verbose_name='用户'
    )
    content = models.TextField(verbose_name='内容')
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        verbose_name='父评论'
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        db_table = 'assignment_comments'
        verbose_name = '作业评论'
        verbose_name_plural = '作业评论'
        ordering = ['created_at']

    def __str__(self):
        return f"{self.user.name}: {self.content[:20]}"
