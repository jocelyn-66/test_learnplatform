from rest_framework import permissions
from courses.models import Course


class IsAdmin(permissions.BasePermission):
    """管理员权限"""
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.is_admin()


class IsTeacher(permissions.BasePermission):
    """老师权限"""
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.is_teacher()


class IsStudent(permissions.BasePermission):
    """学生权限"""
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.is_student()


class IsCourseTeacher(permissions.BasePermission):
    """课程老师权限"""
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        if request.user.is_admin():
            return True
        return request.user.is_teacher()
    
    def has_object_permission(self, request, view, obj):
        if request.user.is_admin():
            return True
        if hasattr(obj, 'teacher'):
            return obj.teacher == request.user
        if hasattr(obj, 'course'):
            return obj.course.teacher == request.user
        return False


class IsCourseStudent(permissions.BasePermission):
    """课程学生权限"""
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        return True
    
    def has_object_permission(self, request, view, obj):
        from courses.models import CourseJoinRecord
        
        if request.user.is_admin() or request.user.is_teacher():
            return True
        
        course = None
        if hasattr(obj, 'course'):
            course = obj.course
        elif isinstance(obj, Course):
            course = obj
        
        if course:
            if course.type == 'PUBLIC':
                return True
            return CourseJoinRecord.objects.filter(
                user=request.user, 
                course=course
            ).exists()
        return False


class CanViewCourse(permissions.BasePermission):
    """可以查看课程的权限"""
    def has_permission(self, request, view):
        return request.user.is_authenticated
    
    def has_object_permission(self, request, view, obj):
        from courses.models import CourseJoinRecord
        
        user = request.user
        
        # 管理员可以查看所有
        if user.is_admin():
            return True
        
        # 老师可以查看自己的课程
        if obj.teacher == user:
            return True
        
        # 公开课程所有人可以查看
        if obj.type == 'PUBLIC':
            return True
        
        # 私有课程需要加入
        return CourseJoinRecord.objects.filter(
            user=user, 
            course=obj
        ).exists()


class CanLearnCourse(permissions.BasePermission):
    """可以学习课程的权限"""
    def has_permission(self, request, view):
        return request.user.is_authenticated
    
    def has_object_permission(self, request, view, obj):
        from courses.models import CourseJoinRecord
        
        user = request.user
        
        # 管理员可以学习所有
        if user.is_admin():
            return True
        
        # 老师可以学习自己的课程
        if hasattr(obj, 'course'):
            course = obj.course
        else:
            course = obj
        
        if course.teacher == user:
            return True
        
        # 公开课程可以直接学习
        if course.type == 'PUBLIC':
            return True
        
        # 私有课程需要加入
        return CourseJoinRecord.objects.filter(
            user=user, 
            course=course
        ).exists()
