from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from django.db.models import Q
from django.utils import timezone
from datetime import datetime

from .models import Assignment, AssignmentQuestion, AssignmentSubmission, AssignmentComment
from courses.models import Course, CourseJoinRecord
from .serializers import (
    AssignmentSummarySerializer, AssignmentDetailSerializer,
    CreateAssignmentSerializer, UpdateAssignmentSerializer,
    SubmitAssignmentSerializer, SubmissionSerializer,
    CommentSerializer, CreateCommentSerializer,
    StudentAssignmentSerializer, GradeSubmissionSerializer
)
from .grading import (
    apply_objective_correctness,
    ai_checked_count,
    ai_failed_count,
    correct_count,
    merge_correctness_results,
    question_count,
    review_count,
)
from ai_services.assignment_grading import judge_submission_answers
from userauth.permissions import IsCourseTeacher, IsAdmin
from utils.response import ok, error, ErrorCode
from utils.pagination import CustomPagination
from utils.logger import log_submit_assignment, log_publish_assignment, log_publish_notification


# Teacher URLs
def normalize_question_type(question_type):
    return 'CODE' if question_type == '编程题' else question_type


class TeacherAssignmentListCreateView(APIView):
    """作业列表和创建"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """获取作业列表"""
        if not (request.user.is_teacher() or request.user.is_admin()):
            return error(ErrorCode.FORBIDDEN, '权限不足')

        course_id = request.query_params.get('courseId')
        keyword = request.query_params.get('keyword', '').strip()
        status = request.query_params.get('status')
        queryset = Assignment.objects.filter(course__teacher=request.user).select_related('course')

        if course_id:
            queryset = queryset.filter(course_id=course_id)
        if status:
            queryset = queryset.filter(status=status)
        if keyword:
            queryset = queryset.filter(
                Q(title__icontains=keyword) |
                Q(description__icontains=keyword) |
                Q(course__title__icontains=keyword)
            )

        queryset = queryset.order_by('-created_at')
        paginator = CustomPagination()
        page = paginator.paginate_queryset(queryset, request)
        serializer = AssignmentSummarySerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)

    def post(self, request):
        """创建作业"""
        if not (request.user.is_teacher() or request.user.is_admin()):
            return error(ErrorCode.FORBIDDEN, '权限不足')

        # CamelCaseJSONParser 会将 camelCase 转换为 snake_case
        course_id = request.data.get('course_id') or request.data.get('courseId')

        # 参数校验
        if not course_id:
            return error(ErrorCode.BAD_REQUEST, '课程ID不能为空')

        if not request.data.get('title'):
            return error(ErrorCode.BAD_REQUEST, '作业标题不能为空')

        try:
            course = Course.objects.get(pk=course_id)
            if course.teacher != request.user and not request.user.is_admin():
                return error(ErrorCode.FORBIDDEN, '无权访问')

            # 处理 assigned_to 字段，确保是列表格式
            assigned_to = request.data.get('assigned_to') or request.data.get('assignedTo', ['ALL'])
            if isinstance(assigned_to, str):
                assigned_to = [assigned_to]

            # CamelCaseJSONParser 会将 camelCase 转换为 snake_case
            assignment = Assignment.objects.create(
                course=course,
                title=request.data.get('title'),
                description=request.data.get('description') or request.data.get('description', ''),
                deadline=request.data.get('deadline') or request.data.get('deadline'),
                total_score=len(request.data.get('questions', [])),
                status='DRAFT',
                assigned_to=assigned_to
            )

            # 创建题目
            questions_data = request.data.get('questions', [])
            for idx, q_data in enumerate(questions_data):
                AssignmentQuestion.objects.create(
                    assignment=assignment,
                    type=normalize_question_type(q_data.get('type')),
                    content=q_data.get('content'),
                    options=q_data.get('options', []),
                    answer=q_data.get('answer', []),
                    score=1,
                    order=idx,
                    allow_file_upload=q_data.get('allowFileUpload', False),
                    code_language=q_data.get('codeLanguage', ''),
                    code_template=q_data.get('codeTemplate', ''),
                    code_answer=q_data.get('codeAnswer', '')
                )

            return ok({'id': str(assignment.id)}, '创建成功')
        except Course.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '课程不存在')
        except Exception as e:
            import traceback
            print(f'[ERROR] 创建作业失败: {str(e)}')
            print(traceback.format_exc())
            return error(ErrorCode.INTERNAL_ERROR, f'创建失败: {str(e)}')


class TeacherAssignmentDetailView(APIView):
    """作业详情"""
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            assignment = Assignment.objects.get(pk=pk)
            if assignment.course.teacher != request.user and not request.user.is_admin():
                return error(ErrorCode.FORBIDDEN, '无权访问')
            return ok(AssignmentDetailSerializer(assignment).data)
        except Assignment.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '作业不存在')

    def put(self, request, pk):
        try:
            assignment = Assignment.objects.get(pk=pk)
            if assignment.course.teacher != request.user and not request.user.is_admin():
                return error(ErrorCode.FORBIDDEN, '无权访问')

            if 'title' in request.data:
                assignment.title = request.data['title']
            if 'description' in request.data:
                assignment.description = request.data['description']
            if 'deadline' in request.data:
                assignment.deadline = request.data['deadline']
            if 'assignedTo' in request.data:
                assignment.assigned_to = request.data['assignedTo']
            assignment.save()

            # 更新题目
            if 'questions' in request.data:
                assignment.questions.all().delete()
                questions_data = request.data['questions']
                assignment.total_score = len(questions_data)
                for idx, q_data in enumerate(questions_data):
                    AssignmentQuestion.objects.create(
                        assignment=assignment,
                        type=normalize_question_type(q_data.get('type')),
                        content=q_data.get('content'),
                        options=q_data.get('options', []),
                        answer=q_data.get('answer', []),
                        score=1,
                        order=idx,
                        allow_file_upload=q_data.get('allowFileUpload', False),
                        code_language=q_data.get('codeLanguage', ''),
                        code_template=q_data.get('codeTemplate', ''),
                        code_answer=q_data.get('codeAnswer', '')
                    )
                assignment.save(update_fields=['total_score'])

            return ok({'id': str(assignment.id)}, '更新成功')
        except Assignment.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '作业不存在')

    def delete(self, request, pk):
        try:
            assignment = Assignment.objects.get(pk=pk)
            if assignment.course.teacher != request.user and not request.user.is_admin():
                return error(ErrorCode.FORBIDDEN, '无权访问')
            assignment.delete()
            return ok(message='删除成功')
        except Assignment.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '作业不存在')


class TeacherPublishAssignmentView(APIView):
    """发布作业"""
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        try:
            assignment = Assignment.objects.get(pk=pk)
            if assignment.course.teacher != request.user and not request.user.is_admin():
                return error(ErrorCode.FORBIDDEN, '无权访问')

            scheduled_at = request.data.get('scheduledPublishAt')
            if scheduled_at:
                assignment.status = 'SCHEDULED'
                assignment.scheduled_publish_at = scheduled_at
            else:
                assignment.status = 'PUBLISHED'
            assignment.save()
            log_publish_assignment(request.user, assignment, request)

            # 发送通知给作业分配的学生
            if assignment.status == 'PUBLISHED':
                from notifications.models import Notification
                from userauth.models import User
                course = assignment.course

                # 确定目标学生
                assigned_to = assignment.assigned_to or ['ALL']
                if 'ALL' in assigned_to:
                    # 所有加入课程的学生
                    joins = CourseJoinRecord.objects.filter(course=course)
                    target_users = [join.user for join in joins]
                else:
                    # 指定的学生
                    target_users = User.objects.filter(id__in=assigned_to)

                # 创建通知
                deadline_str = assignment.deadline.strftime('%Y-%m-%d %H:%M') if assignment.deadline else '无截止日期'
                for user in target_users:
                    Notification.objects.create(
                        user=user,
                        title=f'新作业：{assignment.title}',
                        content=f'课程《{course.title}》发布了新作业，截止日期：{deadline_str}',
                        type='ASSIGNMENT',
                        course=course,
                        course_title=course.title,
                        sender_name=request.user.name,
                        link=f'/student/assignments/{assignment.id}'
                    )

            return ok(message='发布成功')
        except Assignment.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '作业不存在')


class TeacherAssignmentSubmissionsView(APIView):
    """作业提交列表"""
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            assignment = Assignment.objects.get(pk=pk)
            if assignment.course.teacher != request.user and not request.user.is_admin():
                return error(ErrorCode.FORBIDDEN, '无权访问')

            submissions = AssignmentSubmission.objects.filter(
                assignment=assignment
            ).select_related('student').order_by('-submitted_at')
            submission_map = {str(sub.student_id): sub for sub in submissions}

            from userauth.models import User
            student_ids = set(
                str(user_id) for user_id in CourseJoinRecord.objects.filter(
                    course=assignment.course
                ).values_list('user_id', flat=True)
            )
            student_ids.update(submission_map.keys())

            students = User.objects.filter(id__in=student_ids)
            student_map = {str(student.id): student for student in students}
            total_questions = question_count(assignment)

            result = []
            for student_id in student_ids:
                student = student_map.get(student_id)
                sub = submission_map.get(student_id)
                status = 'NOT_SUBMITTED'
                if sub:
                    status = 'GRADED' if sub.graded_at else 'SUBMITTED'

                result.append({
                    'studentId': student_id,
                    'studentName': student.name if student else '未知学生',
                    'submittedAt': sub.submitted_at.isoformat() if sub and sub.submitted_at else None,
                    'answers': SubmissionSerializer(sub).data['answers'] if sub else [],
                    'totalScore': sub.total_score if sub else None,
                    'correctCount': correct_count(assignment, sub.answers) if sub else None,
                    'questionCount': total_questions,
                    'reviewCount': review_count(assignment, sub.answers) if sub else 0,
                    'aiCheckedCount': ai_checked_count(assignment, sub.answers) if sub else 0,
                    'aiFailedCount': ai_failed_count(assignment, sub.answers) if sub else 0,
                    'feedback': sub.feedback if sub else '',
                    'gradedAt': sub.graded_at.isoformat() if sub and sub.graded_at else None,
                    'status': status
                })

            result.sort(key=lambda item: item.get('submittedAt') or '', reverse=True)
            paginator = CustomPagination()
            page = paginator.paginate_queryset(result, request)
            return paginator.get_paginated_response(page)
        except Assignment.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '作业不存在')


class TeacherGradeSubmissionView(APIView):
    """批改作业"""
    permission_classes = [IsAuthenticated]

    def post(self, request, assignment_id, student_id):
        try:
            assignment = Assignment.objects.get(pk=assignment_id)
            if assignment.course.teacher != request.user and not request.user.is_admin():
                return error(ErrorCode.FORBIDDEN, '无权访问')

            submission = AssignmentSubmission.objects.get(
                assignment=assignment,
                student_id=student_id
            )

            results = request.data.get('results', [])
            question_ids = {str(question.id) for question in assignment.questions.all()}
            result_ids = {
                str(item.get('questionId') or item.get('question_id'))
                for item in results
                if item.get('questionId') or item.get('question_id')
            }
            if question_ids != result_ids:
                return error(ErrorCode.BAD_REQUEST, '请完成所有题目的正确/错误判断')

            submission.answers = merge_correctness_results(assignment, submission.answers, results)
            submission.total_score = correct_count(assignment, submission.answers)
            submission.feedback = request.data.get('feedback', '')
            submission.graded_at = timezone.now()
            submission.save()

            return ok({
                'correctCount': correct_count(assignment, submission.answers),
                'questionCount': question_count(assignment)
            }, '批改成功')
        except Assignment.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '作业不存在')
        except AssignmentSubmission.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '提交记录不存在')


class TeacherAutoGradeView(APIView):
    """AI 批量判断"""
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        try:
            assignment = Assignment.objects.get(pk=pk)
            if assignment.course.teacher != request.user and not request.user.is_admin():
                return error(ErrorCode.FORBIDDEN, '无权访问')

            submissions = AssignmentSubmission.objects.filter(assignment=assignment)
            checked_count = 0
            graded_count = 0
            total_review_count = 0
            total_failed_count = 0

            for submission in submissions:
                if submission.graded_at:
                    continue
                result = judge_submission_answers(assignment, submission.answers)
                submission.answers = result['answers']
                submission.total_score = correct_count(assignment, submission.answers)
                submission.graded_at = timezone.now()
                total_review_count += result['reviewCount']
                total_failed_count += result['failedCount']
                checked_count += 1
                graded_count += 1
                submission.save()

            return ok({
                'checkedCount': checked_count,
                'gradedCount': graded_count,
                'reviewCount': total_review_count,
                'failedCount': total_failed_count,
            }, 'AI 批量判断完成')
        except Assignment.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '作业不存在')


class TeacherNotificationListView(APIView):
    """通知列表"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not (request.user.is_teacher() or request.user.is_admin()):
            return error(ErrorCode.FORBIDDEN, '权限不足')

        from notifications.models import Notification
        notifications = Notification.objects.filter(
            sender_name=request.user.name
        )

        q = request.query_params.get('q', '').strip()
        if q:
            notifications = notifications.filter(
                Q(title__icontains=q) |
                Q(content__icontains=q) |
                Q(course_title__icontains=q)
            )

        course_id = request.query_params.get('courseId') or request.query_params.get('course_id')
        if course_id:
            notifications = notifications.filter(course_id=course_id)

        notification_type = request.query_params.get('type')
        if notification_type:
            notifications = notifications.filter(type=notification_type)

        sort_order = request.query_params.get('sortOrder')
        notifications = notifications.order_by('created_at' if sort_order == 'asc' else '-created_at')

        paginator = CustomPagination()
        page = paginator.paginate_queryset(notifications, request)

        data = []
        for n in page:
            data.append({
                'id': str(n.id),
                'title': n.title,
                'content': n.content,
                'courseId': str(n.course_id) if n.course_id else None,
                'courseTitle': n.course_title,
                'type': n.type,
                'link': n.link,
                'assignmentId': str(n.assignment_id) if n.assignment_id else None,
                'createdAt': n.created_at.isoformat()
            })
        return paginator.get_paginated_response(data)


class TeacherSendNotificationView(APIView):
    """发送通知"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if not (request.user.is_teacher() or request.user.is_admin()):
            return error(ErrorCode.FORBIDDEN, '权限不足')

        from notifications.models import Notification

        # CamelCaseJSONParser 会将 camelCase 转换为 snake_case
        course_id = request.data.get('courseId') or request.data.get('course_id')
        title = request.data.get('title')
        content = request.data.get('content')
        recipient_mode = request.data.get('recipientMode') or request.data.get('recipient_mode', 'COURSE')  # COURSE | CUSTOM | ALL
        recipient_user_ids = request.data.get('recipientUserIds') or request.data.get('recipient_user_ids', [])

        # 参数校验
        if not course_id:
            return error(ErrorCode.BAD_REQUEST, '课程ID不能为空')
        if not title:
            return error(ErrorCode.BAD_REQUEST, '通知标题不能为空')
        if not content:
            return error(ErrorCode.BAD_REQUEST, '通知内容不能为空')

        try:
            course = Course.objects.get(pk=course_id)
            if course.teacher != request.user and not request.user.is_admin():
                return error(ErrorCode.FORBIDDEN, '无权访问')

            # 根据 recipientMode 确定目标用户
            if recipient_mode == 'ALL':
                # 全部学员 - 发送给所有学生
                from userauth.models import User
                target_users = User.objects.filter(roles__contains=['Student'])
            elif recipient_mode == 'CUSTOM':
                # 自选学员 - 发送给指定的用户列表
                if not recipient_user_ids:
                    return error(ErrorCode.BAD_REQUEST, '请选择接收通知的学员')
                from userauth.models import User
                target_users = User.objects.filter(id__in=recipient_user_ids)
            else:
                # 该课程学员 - 发送给已加入该课程的学生
                joins = CourseJoinRecord.objects.filter(course=course)
                target_users = [join.user for join in joins]

            # 检查是否有目标用户
            if not target_users:
                return error(ErrorCode.BAD_REQUEST, '没有符合条件的接收用户')

            # 创建通知
            sent_count = 0
            for user in target_users:
                Notification.objects.create(
                    user=user,
                    title=title,
                    content=content,
                    type='COURSE',
                    course=course,
                    course_title=course.title,
                    sender_name=request.user.name,
                    link=f'/courses/{course_id}'
                )
                sent_count += 1

            log_publish_notification(request.user, course, request)
            return ok({'sent': sent_count}, '发送成功')
        except Course.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '课程不存在')


class TeacherNotificationDetailView(APIView):
    """通知详情"""
    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):
        from notifications.models import Notification
        try:
            notification = Notification.objects.get(pk=pk)
            if notification.sender_name != request.user.name and not request.user.is_admin():
                return error(ErrorCode.FORBIDDEN, '无权访问')
            notification.delete()
            return ok(message='删除成功')
        except Notification.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '通知不存在')


# Student URLs
class StudentAssignmentListView(APIView):
    """学生作业列表"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not request.user.is_student() and not request.user.is_admin():
            return error(ErrorCode.FORBIDDEN, '权限不足')

        keyword = request.query_params.get('keyword', '')
        status_filter = request.query_params.get('status')

        # 获取学生可以看到的作业
        joined_courses = CourseJoinRecord.objects.filter(user=request.user).values_list('course_id', flat=True)
        public_courses = Course.objects.filter(type='PUBLIC').values_list('id', flat=True)
        accessible_courses = list(joined_courses) + list(public_courses)

        assignments = Assignment.objects.filter(
            course_id__in=accessible_courses,
            status='PUBLISHED'
        ).select_related('course')

        if keyword:
            assignments = assignments.filter(
                Q(title__icontains=keyword) |
                Q(description__icontains=keyword) |
                Q(course__title__icontains=keyword)
            )

        # 获取提交记录
        submissions = AssignmentSubmission.objects.filter(
            student=request.user
        ).select_related('assignment')
        submission_map = {str(sub.assignment_id): sub for sub in submissions}

        result = []
        for assignment in assignments:
            sub = submission_map.get(str(assignment.id))

            # 计算状态
            status = 'PENDING'
            if sub:
                if sub.graded_at:
                    status = 'GRADED'
                else:
                    status = 'SUBMITTED'
            elif assignment.deadline and assignment.deadline < timezone.now():
                status = 'OVERDUE'

            if status_filter and status != status_filter:
                continue

            # 返回前端期望的 flat 结构
            result.append({
                'assignmentId': str(assignment.id),
                'courseId': str(assignment.course_id),
                'courseTitle': assignment.course.title,
                'title': assignment.title,
                'description': assignment.description,
                'deadline': assignment.deadline.isoformat() if assignment.deadline else None,
                'totalScore': assignment.total_score,
                'status': status,
                'submittedAt': sub.submitted_at.isoformat() if sub else None,
                'score': sub.total_score if sub else None,
                'correctCount': correct_count(assignment, sub.answers) if sub else None,
                'questionCount': question_count(assignment),
                'createdAt': assignment.created_at.isoformat(),
            })

        # 排序
        sort_by = request.query_params.get('sortBy', 'createdAt')
        sort_order = request.query_params.get('sortOrder', 'desc')

        if sort_by == 'createdAt':
            result.sort(key=lambda x: x['createdAt'], reverse=(sort_order == 'desc'))
        elif sort_by == 'deadline':
            result.sort(key=lambda x: x['deadline'] or '', reverse=(sort_order == 'desc'))

        # 分页
        page_size = int(request.query_params.get('pageSize', 10))
        page = int(request.query_params.get('page', 1))
        start = (page - 1) * page_size
        end = start + page_size
        paginated_result = result[start:end]

        return ok({
            'list': paginated_result,
            'page': page,
            'pageSize': page_size,
            'total': len(result)
        })


class StudentAssignmentDetailView(APIView):
    """学生作业详情"""
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            assignment = Assignment.objects.get(pk=pk)

            # 检查是否有权限查看
            if assignment.status != 'PUBLISHED':
                return error(ErrorCode.FORBIDDEN, '作业未发布')

            # 检查是否在分配列表中
            assigned_to = assignment.assigned_to or ['ALL']
            if isinstance(assigned_to, str):
                assigned_to = [assigned_to]
            if 'ALL' not in assigned_to and str(request.user.id) not in assigned_to:
                return error(ErrorCode.FORBIDDEN, '无权查看该作业')

            # 获取提交记录
            try:
                submission = AssignmentSubmission.objects.get(
                    assignment=assignment,
                    student=request.user
                )
            except AssignmentSubmission.DoesNotExist:
                submission = None

            return ok({
                'assignment': AssignmentDetailSerializer(assignment).data,
                'submission': SubmissionSerializer(submission).data if submission else None
            })
        except Assignment.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '作业不存在')


class StudentSubmitAssignmentView(APIView):
    """提交作业"""
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        try:
            assignment = Assignment.objects.get(pk=pk)

            if assignment.status != 'PUBLISHED':
                return error(ErrorCode.BAD_REQUEST, '作业未发布')

            if assignment.deadline and assignment.deadline < timezone.now():
                return error(ErrorCode.BAD_REQUEST, '作业已截止')

            # 检查是否已提交
            submission, created = AssignmentSubmission.objects.get_or_create(
                assignment=assignment,
                student=request.user,
                defaults={'answers': request.data.get('answers', [])}
            )

            if not created:
                submission.answers = request.data.get('answers', [])
                submission.total_score = None
                submission.graded_at = None
                submission.feedback = ''
                submission.save()

            # 客观题自动判断正确性，但不直接标记为已批改
            self._auto_grade(submission, assignment)

            # 记录提交作业日志
            log_submit_assignment(request.user, assignment, submission, request)

            return ok(SubmissionSerializer(submission).data, '提交成功')
        except Assignment.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '作业不存在')

    def _auto_grade(self, submission, assignment):
        """自动判断客观题正确性"""
        submission.answers = apply_objective_correctness(assignment, submission.answers)
        submission.save(update_fields=['answers'])


class StudentAssignmentCommentsView(APIView):
    """作业评论"""
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            assignment = Assignment.objects.get(pk=pk)
            comments = AssignmentComment.objects.filter(
                assignment=assignment
            ).select_related('user').order_by('created_at')

            # 构建评论树
            comment_list = []
            comment_map = {}

            # 第一遍：创建所有评论的映射
            for comment in comments:
                data = CommentSerializer(comment).data
                data['replies'] = []
                data['replyCount'] = 0
                comment_map[str(comment.id)] = data

            # 第二遍：构建父子关系
            orphaned_replies = []  # 存储找不到父评论的回复
            for comment in comments:
                data = comment_map[str(comment.id)]
                if comment.parent_id:
                    parent = comment_map.get(str(comment.parent_id))
                    if parent:
                        parent['replies'].append(data)
                        parent['replyCount'] += 1
                    else:
                        # 父评论不存在（可能被删除或过滤），作为顶级评论显示
                        orphaned_replies.append(data)
                else:
                    comment_list.append(data)

            # 将孤儿回复添加到列表末尾
            comment_list.extend(orphaned_replies)

            return ok(comment_list)
        except Assignment.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '作业不存在')

    def post(self, request, pk):
        try:
            assignment = Assignment.objects.get(pk=pk)

            content = request.data.get('content')
            if not content:
                return error(ErrorCode.BAD_REQUEST, '内容不能为空')

            # CamelCaseJSONParser 会将 camelCase 转换为 snake_case
            parent_id = request.data.get('parentId') or request.data.get('parent_id')

            comment = AssignmentComment.objects.create(
                assignment=assignment,
                user=request.user,
                content=content,
                parent_id=parent_id
            )

            # 发送通知给被回复者
            if parent_id:
                try:
                    parent_comment = AssignmentComment.objects.get(pk=parent_id)
                    from notifications.models import Notification
                    Notification.objects.create(
                        user=parent_comment.user,
                        title='评论回复',
                        content=f'{request.user.name} 回复了您的评论：{parent_comment.content[:50]}{"..." if len(parent_comment.content) > 50 else ""}',
                        type='COMMENT_REPLY',
                        course=assignment.course,
                        course_title=assignment.course.title,
                        sender_name=request.user.name,
                        link=f'/student/assignments/{assignment.id}'
                    )
                except AssignmentComment.DoesNotExist:
                    pass

            # 返回完整的评论数据（包含 replies 和 replyCount）
            response_data = CommentSerializer(comment).data
            response_data['replies'] = []
            response_data['replyCount'] = 0
            return ok(response_data, '评论成功')
        except Assignment.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '作业不存在')


class StudentCourseListView(APIView):
    """学生课程列表"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not request.user.is_student() and not request.user.is_admin():
            return error(ErrorCode.FORBIDDEN, '权限不足')

        keyword = request.query_params.get('keyword', '')
        sort_by = request.query_params.get('sortBy', 'lastLearnedAt')
        sort_order = request.query_params.get('sortOrder', 'desc')

        # 获取学生加入的课程（我的课程只显示已加入的课程）
        joined_courses = CourseJoinRecord.objects.filter(
            user=request.user
        ).select_related('course')

        courses = [join.course for join in joined_courses]

        # 搜索过滤
        if keyword:
            courses = [c for c in courses if keyword.lower() in c.title.lower()]

        # 获取学习记录
        from learning.models import LearningRecord
        records = LearningRecord.objects.filter(user=request.user)
        record_map = {str(r.course_id): r for r in records}

        result = []
        for course in courses:
            record = record_map.get(str(course.id))

            # 计算进度
            total_lessons = course.total_lessons
            completed_lessons = records.filter(
                course=course,
                progress_pct=100
            ).count()

            progress_pct = int(completed_lessons / total_lessons * 100) if total_lessons > 0 else 0

            # 返回前端期望的 flat 结构
            result.append({
                'courseId': str(course.id),
                'courseTitle': course.title,
                'coverUrl': course.cover_url,
                'teacherName': course.teacher.name,
                'type': course.type,
                'progressPct': progress_pct,
                'completedLessons': completed_lessons,
                'totalLessons': total_lessons,
                'lastLearnedAt': record.updated_at.isoformat() if record else course.created_at.isoformat(),
                'courseCreatedAt': course.created_at.isoformat()
            })

        # 排序
        if sort_by == 'lastLearnedAt':
            result.sort(key=lambda x: x['lastLearnedAt'], reverse=(sort_order == 'desc'))
        elif sort_by == 'courseCreatedAt':
            result.sort(key=lambda x: x['courseCreatedAt'], reverse=(sort_order == 'desc'))

        # 分页
        page_size = int(request.query_params.get('pageSize', 10))
        page = int(request.query_params.get('page', 1))
        start = (page - 1) * page_size
        end = start + page_size
        paginated_result = result[start:end]

        return ok({
            'list': paginated_result,
            'page': page,
            'pageSize': page_size,
            'total': len(result)
        })
