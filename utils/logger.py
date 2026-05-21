"""
系统日志记录工具函数
"""
from systemlogs.models import SystemLog, LogAction


def log_user_action(user, action: LogAction, target_type: str = '', target_id: str = '',
                   target_name: str = '', details: str = '', request=None):
    """
    记录用户操作日志

    Args:
        user: 用户对象
        action: 操作类型 (LogAction)
        target_type: 目标类型
        target_id: 目标ID
        target_name: 目标名称
        details: 详情描述
        request: HTTP请求对象，用于获取IP地址
    """
    try:
        ip = None
        if request:
            # 获取真实IP地址（考虑代理）
            x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
            if x_forwarded_for:
                ip = x_forwarded_for.split(',')[0].strip()
            else:
                ip = request.META.get('REMOTE_ADDR')

        SystemLog.objects.create(
            user=user,
            user_name=user.name or user.username or str(user.id),
            user_role=user.roles[0] if user.roles else 'Student',
            action=action,
            target_type=target_type,
            target_id=target_id,
            target_name=target_name,
            details=details,
            ip=ip
        )
    except Exception:
        # 日志记录失败不应影响主业务流程
        pass


def log_login(user, request=None):
    """记录登录日志"""
    log_user_action(
        user=user,
        action=LogAction.LOGIN,
        target_type='user',
        target_id=str(user.id),
        target_name=user.name or user.username,
        details=f'用户 {user.name or user.username} 登录系统',
        request=request
    )


def log_logout(user, request=None):
    """记录登出日志"""
    log_user_action(
        user=user,
        action=LogAction.LOGOUT,
        target_type='user',
        target_id=str(user.id),
        target_name=user.name or user.username,
        details=f'用户 {user.name or user.username} 登出系统',
        request=request
    )


def log_register(user, request=None):
    """记录注册日志"""
    log_user_action(
        user=user,
        action=LogAction.REGISTER,
        target_type='user',
        target_id=str(user.id),
        target_name=user.name or user.username,
        details=f'新用户 {user.name or user.username} 注册',
        request=request
    )


def log_publish_course(user, course, request=None):
    """记录发布课程日志"""
    log_user_action(
        user=user,
        action=LogAction.PUBLISH_COURSE,
        target_type='course',
        target_id=str(course.id),
        target_name=course.title,
        details=f'发布课程《{course.title}》',
        request=request
    )


def log_update_course(user, course, request=None):
    """记录更新课程日志"""
    log_user_action(
        user=user,
        action=LogAction.UPDATE_COURSE,
        target_type='course',
        target_id=str(course.id),
        target_name=course.title,
        details=f'更新课程《{course.title}》',
        request=request
    )


def log_create_chapter(user, chapter, request=None):
    """记录创建章节日志"""
    log_user_action(
        user=user,
        action=LogAction.CREATE_CHAPTER,
        target_type='chapter',
        target_id=str(chapter.id),
        target_name=chapter.title,
        details=f'创建章节《{chapter.title}》',
        request=request
    )


def log_create_lesson(user, lesson, request=None):
    """记录创建课时日志"""
    log_user_action(
        user=user,
        action=LogAction.CREATE_LESSON,
        target_type='lesson',
        target_id=str(lesson.id),
        target_name=lesson.title,
        details=f'创建课时《{lesson.title}》',
        request=request
    )


def log_publish_assignment(user, assignment, request=None):
    """记录发布作业日志"""
    log_user_action(
        user=user,
        action=LogAction.PUBLISH_ASSIGNMENT,
        target_type='assignment',
        target_id=str(assignment.id),
        target_name=assignment.title,
        details=f'发布作业《{assignment.title}》',
        request=request
    )


def log_submit_assignment(user, assignment, submission, request=None):
    """记录提交作业日志"""
    log_user_action(
        user=user,
        action=LogAction.SUBMIT_ASSIGNMENT,
        target_type='submission',
        target_id=str(submission.id),
        target_name=assignment.title,
        details=f'提交作业《{assignment.title}》',
        request=request
    )


def log_publish_notification(user, notification, request=None):
    """记录发布通知日志"""
    log_user_action(
        user=user,
        action=LogAction.PUBLISH_NOTIFICATION,
        target_type='notification',
        target_id=str(notification.id),
        target_name=notification.title,
        details=f'发布通知《{notification.title}》',
        request=request
    )


def log_view_course(user, course, request=None):
    """记录查看课程日志"""
    log_user_action(
        user=user,
        action=LogAction.VIEW_COURSE,
        target_type='course',
        target_id=str(course.id),
        target_name=course.title,
        details=f'查看课程《{course.title}》',
        request=request
    )


def log_view_assignment(user, assignment, request=None):
    """记录查看作业日志"""
    log_user_action(
        user=user,
        action=LogAction.VIEW_ASSIGNMENT,
        target_type='assignment',
        target_id=str(assignment.id),
        target_name=assignment.title,
        details=f'查看作业《{assignment.title}》',
        request=request
    )


def log_join_course(user, course, request=None):
    """记录加入课程日志"""
    log_user_action(
        user=user,
        action=LogAction.JOIN_COURSE,
        target_type='course',
        target_id=str(course.id),
        target_name=course.title,
        details=f'加入课程《{course.title}》',
        request=request
    )
