from rest_framework import serializers
from .models import Assignment, AssignmentQuestion, AssignmentSubmission, AssignmentComment
from userauth.serializers import UserSummarySerializer
from .grading import correct_count, question_count, legacy_answer_correctness


class QuestionSerializer(serializers.ModelSerializer):
    """题目序列化器"""
    id = serializers.CharField(source='pk', read_only=True)
    assignmentId = serializers.CharField(source='assignment_id', read_only=True)
    type = serializers.ChoiceField(choices=['SINGLE_CHOICE', 'MULTIPLE_CHOICE', 'TRUE_FALSE', 
                                             'FILL_BLANK', 'SUBJECTIVE', 'FILE_UPLOAD', 'CODE'])
    content = serializers.CharField()
    options = serializers.JSONField()
    answer = serializers.JSONField()
    score = serializers.IntegerField()
    order = serializers.IntegerField()
    allowFileUpload = serializers.BooleanField(source='allow_file_upload')
    codeLanguage = serializers.CharField(source='code_language')
    codeTemplate = serializers.CharField(source='code_template')
    codeAnswer = serializers.CharField(source='code_answer')
    
    class Meta:
        model = AssignmentQuestion
        fields = ['id', 'assignmentId', 'type', 'content', 'options', 'answer', 
                  'score', 'order', 'allowFileUpload', 'codeLanguage', 'codeTemplate', 'codeAnswer']


class CreateQuestionSerializer(serializers.Serializer):
    """创建题目序列化器"""
    type = serializers.ChoiceField(choices=['SINGLE_CHOICE', 'MULTIPLE_CHOICE', 'TRUE_FALSE', 
                                             'FILL_BLANK', 'SUBJECTIVE', 'FILE_UPLOAD', 'CODE'])
    content = serializers.CharField()
    options = serializers.JSONField(required=False, default=list)
    answer = serializers.JSONField(required=False, default=list)
    score = serializers.IntegerField(default=1)
    order = serializers.IntegerField(required=False)
    allowFileUpload = serializers.BooleanField(required=False, default=False)
    codeLanguage = serializers.CharField(required=False, allow_blank=True)
    codeTemplate = serializers.CharField(required=False, allow_blank=True)
    codeAnswer = serializers.CharField(required=False, allow_blank=True)


class AssignmentSummarySerializer(serializers.ModelSerializer):
    """作业摘要序列化器"""
    id = serializers.CharField(source='pk', read_only=True)
    courseId = serializers.CharField(source='course_id', read_only=True)
    totalScore = serializers.IntegerField(source='total_score')
    deadline = serializers.DateTimeField(allow_null=True)
    scheduledPublishAt = serializers.DateTimeField(source='scheduled_publish_at', allow_null=True)
    createdAt = serializers.DateTimeField(source='created_at', read_only=True)
    updatedAt = serializers.DateTimeField(source='updated_at', read_only=True)
    
    class Meta:
        model = Assignment
        fields = ['id', 'courseId', 'title', 'description', 'deadline', 'totalScore', 
                  'status', 'scheduledPublishAt', 'createdAt', 'updatedAt']


class AssignmentDetailSerializer(serializers.ModelSerializer):
    """作业详情序列化器"""
    id = serializers.CharField(source='pk', read_only=True)
    courseId = serializers.CharField(source='course_id', read_only=True)
    totalScore = serializers.IntegerField(source='total_score')
    deadline = serializers.DateTimeField(allow_null=True)
    scheduledPublishAt = serializers.DateTimeField(source='scheduled_publish_at', allow_null=True)
    assignedTo = serializers.JSONField(source='assigned_to')
    createdAt = serializers.DateTimeField(source='created_at', read_only=True)
    updatedAt = serializers.DateTimeField(source='updated_at', read_only=True)
    questions = QuestionSerializer(many=True, read_only=True)
    
    class Meta:
        model = Assignment
        fields = ['id', 'courseId', 'title', 'description', 'deadline', 'totalScore', 
                  'status', 'scheduledPublishAt', 'assignedTo', 'questions', 'createdAt', 'updatedAt']


class CreateAssignmentSerializer(serializers.Serializer):
    """创建作业序列化器"""
    courseId = serializers.CharField()
    title = serializers.CharField(max_length=200)
    description = serializers.CharField(required=False, allow_blank=True)
    deadline = serializers.DateTimeField(required=False, allow_null=True)
    totalScore = serializers.IntegerField(default=0)
    questions = CreateQuestionSerializer(many=True)
    assignedTo = serializers.JSONField(required=False, default=list)


class UpdateAssignmentSerializer(serializers.Serializer):
    """更新作业序列化器"""
    title = serializers.CharField(max_length=200, required=False)
    description = serializers.CharField(required=False, allow_blank=True)
    deadline = serializers.DateTimeField(required=False, allow_null=True)
    totalScore = serializers.IntegerField(required=False)
    questions = CreateQuestionSerializer(many=True, required=False)
    assignedTo = serializers.JSONField(required=False)


class PublishAssignmentSerializer(serializers.Serializer):
    """发布作业序列化器"""
    scheduledPublishAt = serializers.DateTimeField(required=False, allow_null=True)


class SubmissionAnswerSerializer(serializers.Serializer):
    """提交答案序列化器"""
    questionId = serializers.CharField()
    answer = serializers.JSONField()


class SubmitAssignmentSerializer(serializers.Serializer):
    """提交作业序列化器"""
    answers = SubmissionAnswerSerializer(many=True)


class SubmissionSerializer(serializers.ModelSerializer):
    """提交记录序列化器"""
    id = serializers.CharField(source='pk', read_only=True)
    assignmentId = serializers.CharField(source='assignment_id', read_only=True)
    answers = serializers.SerializerMethodField()
    totalScore = serializers.IntegerField(source='total_score', read_only=True)
    correctCount = serializers.SerializerMethodField()
    questionCount = serializers.SerializerMethodField()
    submittedAt = serializers.DateTimeField(source='submitted_at', read_only=True)
    gradedAt = serializers.DateTimeField(source='graded_at', read_only=True)
    student = UserSummarySerializer(read_only=True)
    
    class Meta:
        model = AssignmentSubmission
        fields = ['id', 'assignmentId', 'student', 'answers', 'totalScore',
                  'correctCount', 'questionCount',
                  'feedback', 'submittedAt', 'gradedAt']

    def get_answers(self, obj):
        answers = []
        for answer in obj.answers or []:
            next_answer = dict(answer)
            correctness = legacy_answer_correctness(next_answer)
            if correctness is not None:
                next_answer['isCorrect'] = correctness
            answers.append(next_answer)
        return answers

    def get_correctCount(self, obj):
        return correct_count(obj.assignment, obj.answers)

    def get_questionCount(self, obj):
        return question_count(obj.assignment)


class GradeSubmissionSerializer(serializers.Serializer):
    """批改作业序列化器"""
    results = serializers.ListField(child=serializers.DictField())
    feedback = serializers.CharField(required=False, allow_blank=True)


class CommentSerializer(serializers.ModelSerializer):
    """评论序列化器"""
    id = serializers.CharField(source='pk', read_only=True)
    assignmentId = serializers.CharField(source='assignment_id', read_only=True)
    parentId = serializers.CharField(source='parent_id', read_only=True)
    createdAt = serializers.DateTimeField(source='created_at', read_only=True)
    userName = serializers.CharField(source='user.name', read_only=True)
    userRole = serializers.SerializerMethodField()

    class Meta:
        model = AssignmentComment
        fields = ['id', 'assignmentId', 'userName', 'userRole', 'content', 'parentId', 'createdAt']

    def get_userRole(self, obj):
        if obj.user.is_teacher():
            return 'Teacher'
        elif obj.user.is_admin():
            return 'Admin'
        return 'Student'


class CreateCommentSerializer(serializers.Serializer):
    """创建评论序列化器"""
    content = serializers.CharField()
    parentId = serializers.CharField(required=False, allow_null=True)


class StudentAssignmentSerializer(serializers.Serializer):
    """学生作业列表项序列化器"""
    assignment = AssignmentSummarySerializer()
    submission = SubmissionSerializer(required=False, allow_null=True)
    status = serializers.CharField()  # PENDING, SUBMITTED, GRADED, OVERDUE
