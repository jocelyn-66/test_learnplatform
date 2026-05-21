from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate
from django.core.mail import send_mail
from django.utils import timezone
from django.db.models import Q, CharField
from django.db.models.functions import Cast
import random
import time

from .models import User, VerificationCode, Role
from .serializers import (
    UserSerializer, LoginRequestSerializer, RegisterRequestSerializer,
    UpdateUserSerializer, UpdateEmailSerializer, ChangePasswordSerializer,
    SendVerificationCodeSerializer, AdminCreateUserSerializer,
    AdminUpdateUserSerializer, AdminResetPasswordSerializer
)
from .permissions import IsAdmin
from .tasks import send_verification_code_email
from utils.response import ok, error, ErrorCode
from utils.pagination import CustomPagination
from utils.logger import log_login, log_logout, log_register


class LoginView(APIView):
    """用户登录"""
    permission_classes = [AllowAny]
    
    def post(self, request):
        serializer = LoginRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return error(ErrorCode.BAD_REQUEST, '参数错误')

        email = serializer.validated_data.get('username')
        password = serializer.validated_data.get('password')
        user = authenticate(request, email=email, password=password)
        if user is None:
            return error(ErrorCode.INVALID_CREDENTIALS, '邮箱或密码错误', status_code=401)
        if user.disabled:
            return error(ErrorCode.FORBIDDEN, '账号已被禁用', status_code=403)
        refresh = RefreshToken.for_user(user)
        log_login(user, request)
        return ok({
            'token': str(refresh.access_token),
            'refreshToken': str(refresh),
            'user': {
                'id': str(user.id),
                'name': user.name,
                'email': user.email,
                'roles': user.roles,
            }
        })


class LogoutView(APIView):
    """用户登出"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        # 记录登出日志
        log_logout(request.user, request)
        # 这里可以添加token黑名单逻辑
        return ok(message='登出成功')


class RegisterView(APIView):
    """用户注册"""
    permission_classes = [AllowAny]
    
    def post(self, request):
        serializer = RegisterRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return error(ErrorCode.BAD_REQUEST, str(serializer.errors))
        
        email = serializer.validated_data.get('email')
        password = serializer.validated_data.get('password')
        name = serializer.validated_data.get('username') or email.split('@')[0]
        code = serializer.validated_data.get('verification_code')
        role = serializer.validated_data.get('role')
        
        # 验证验证码
        try:
            verification = VerificationCode.objects.filter(
                email=email,
                code=code
            ).latest('created_at')
            
            current_time = int(time.time() * 1000)
            if current_time > verification.expires_at:
                return error(ErrorCode.BAD_REQUEST, '验证码已过期')
        except VerificationCode.DoesNotExist:
            return error(ErrorCode.BAD_REQUEST, '验证码错误')
        
        # 检查用户是否已存在
        if User.objects.filter(email=email).exists():
            return error(ErrorCode.USER_EXISTS, '该邮箱已注册')
        
        # 创建用户
        roles = [role] if role in ['Student', 'Teacher'] else ['Student']
        user = User.objects.create_user(
            username=email,
            email=email,
            password=password,
            name=name,
            roles=roles
        )
        
        refresh = RefreshToken.for_user(user)

        # 记录注册日志
        log_register(user, request)

        return ok({
            'token': str(refresh.access_token),
            'refreshToken': str(refresh),
            'user': {
                'id': str(user.id),
                'name': user.name,
                'email': user.email,
                'roles': user.roles,
            }
        }, '注册成功')


class CurrentUserView(APIView):
    """获取/更新当前用户信息"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        user = request.user
        return ok({
            'id': str(user.id),
            'name': user.name,
            'email': user.email,
            'roles': user.roles,
            'username': user.username,
            'disabled': user.disabled,
            'createdAt': user.created_at.isoformat(),
            'updatedAt': user.updated_at.isoformat(),
        })
    
    def put(self, request):
        serializer = UpdateUserSerializer(data=request.data)
        if not serializer.is_valid():
            return error(ErrorCode.BAD_REQUEST, '参数错误')
        
        user = request.user
        name = serializer.validated_data.get('name')
        
        if name:
            user.name = name
            user.save()
        
        return ok({
            'id': str(user.id),
            'name': user.name,
            'email': user.email,
            'roles': user.roles,
        }, '更新成功')


class ChangePasswordView(APIView):
    """修改密码"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        if not serializer.is_valid():
            return error(ErrorCode.BAD_REQUEST, '参数错误')
        
        user = request.user
        old_password = serializer.validated_data.get('oldPassword')
        new_password = serializer.validated_data.get('newPassword')
        
        if not user.check_password(old_password):
            return error(ErrorCode.BAD_REQUEST, '原密码错误')
        
        user.set_password(new_password)
        user.save()
        
        return ok(message='密码修改成功')


class UpdateEmailView(APIView):
    """更新邮箱"""
    permission_classes = [IsAuthenticated]
    
    def put(self, request):
        serializer = UpdateEmailSerializer(data=request.data)
        if not serializer.is_valid():
            return error(ErrorCode.BAD_REQUEST, '参数错误')
        
        user = request.user
        new_email = serializer.validated_data.get('email')
        code = serializer.validated_data.get('verification_code')
        
        # 验证验证码
        try:
            verification = VerificationCode.objects.filter(
                email=new_email,
                code=code
            ).latest('created_at')
            
            current_time = int(time.time() * 1000)
            if current_time > verification.expires_at:
                return error(ErrorCode.BAD_REQUEST, '验证码已过期')
        except VerificationCode.DoesNotExist:
            return error(ErrorCode.BAD_REQUEST, '验证码错误')
        
        # 检查邮箱是否已被使用
        if User.objects.filter(email=new_email).exclude(id=user.id).exists():
            return error(ErrorCode.USER_EXISTS, '该邮箱已被使用')
        
        user.email = new_email
        user.username = new_email
        user.save()
        
        return ok({
            'id': str(user.id),
            'name': user.name,
            'email': user.email,
            'roles': user.roles,
        }, '邮箱更新成功')


class SendVerificationCodeView(APIView):
    """发送验证码"""
    permission_classes = [AllowAny]
    
    def post(self, request):
        serializer = SendVerificationCodeSerializer(data=request.data)
        if not serializer.is_valid():
            return error(ErrorCode.BAD_REQUEST, '参数错误')
        
        email = serializer.validated_data.get('email')
        
        # 生成6位验证码
        code = ''.join([str(random.randint(0, 9)) for _ in range(6)])
        
        # 保存验证码
        current_time = int(time.time() * 1000)
        expires_at = current_time + 10 * 60 * 1000  # 10分钟过期
        
        VerificationCode.objects.create(
            email=email,
            code=code,
            created_at=current_time,
            expires_at=expires_at
        )
        try:
            send_verification_code_email.delay(email, code)
            return ok(True, message='验证码正在发送，请查收邮箱')
        except Exception:
            pass

        try:
            send_mail(
                subject='【在线学习平台】验证码',
                message=f'您的验证码是：{code}，10分钟内有效。',
                from_email=None,
                recipient_list=[email],
                fail_silently=False,
            )
            return ok(True, message='验证码已发送')
        except Exception as e:
            return error(ErrorCode.INTERNAL_ERROR, f'邮件发送失败: {str(e)}')


# 管理员视图
class AdminUserListView(APIView):
    """管理员获取用户列表"""
    permission_classes = [IsAuthenticated, IsAdmin]
    
    def get(self, request):
        queryset = User.objects.all().order_by('-created_at')
        
        # 搜索
        q = (request.query_params.get('q') or '').strip()
        if q:
            queryset = queryset.annotate(id_text=Cast('id', CharField())).filter(
                Q(name__icontains=q) | 
                Q(email__icontains=q) |
                Q(username__icontains=q) |
                Q(id_text__icontains=q)
            )
        
        # 分页
        paginator = CustomPagination()
        page = paginator.paginate_queryset(queryset, request)
        serializer = UserSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)
    
    def post(self, request):
        """管理员创建用户"""
        serializer = AdminCreateUserSerializer(data=request.data)
        if not serializer.is_valid():
            return error(ErrorCode.BAD_REQUEST, '参数错误')
        
        email = serializer.validated_data.get('email')
        
        if User.objects.filter(email=email).exists():
            return error(ErrorCode.USER_EXISTS, '该邮箱已注册')
        
        user = User.objects.create_user(
            username=email,
            email=email,
            password=serializer.validated_data.get('password'),
            name=serializer.validated_data.get('name'),
            roles=serializer.validated_data.get('roles', ['Student'])
        )
        
        return ok(UserSerializer(user).data, '创建成功')


class AdminUserDetailView(APIView):
    """管理员操作用户"""
    permission_classes = [IsAuthenticated, IsAdmin]
    
    def get(self, request, pk):
        try:
            user = User.objects.get(pk=pk)
            return ok(UserSerializer(user).data)
        except User.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '用户不存在')
    
    def put(self, request, pk):
        try:
            user = User.objects.get(pk=pk)
        except User.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '用户不存在')
        
        serializer = AdminUpdateUserSerializer(data=request.data)
        if not serializer.is_valid():
            return error(ErrorCode.BAD_REQUEST, '参数错误')
        
        if 'name' in serializer.validated_data:
            user.name = serializer.validated_data['name']
        if 'email' in serializer.validated_data:
            email = serializer.validated_data['email']
            if User.objects.filter(email=email).exclude(id=user.id).exists():
                return error(ErrorCode.USER_EXISTS, '该邮箱已被使用')
            user.email = email
            user.username = email
        if 'roles' in serializer.validated_data:
            user.roles = serializer.validated_data['roles']
        
        user.save()
        return ok(UserSerializer(user).data, '更新成功')
    
    def delete(self, request, pk):
        try:
            user = User.objects.get(pk=pk)
            if user == request.user:
                return error(ErrorCode.BAD_REQUEST, '不能删除自己')
            user.delete()
            return ok(message='删除成功')
        except User.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '用户不存在')


class AdminDisableUserView(APIView):
    """管理员禁用用户"""
    permission_classes = [IsAuthenticated, IsAdmin]
    
    def post(self, request, pk):
        try:
            user = User.objects.get(pk=pk)
            if user == request.user:
                return error(ErrorCode.BAD_REQUEST, '不能禁用自己')
            user.disabled = True
            user.save()
            return ok(message='禁用成功')
        except User.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '用户不存在')


class AdminEnableUserView(APIView):
    """管理员启用用户"""
    permission_classes = [IsAuthenticated, IsAdmin]
    
    def post(self, request, pk):
        try:
            user = User.objects.get(pk=pk)
            user.disabled = False
            user.save()
            return ok(message='启用成功')
        except User.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '用户不存在')


class AdminResetPasswordView(APIView):
    """管理员重置密码"""
    permission_classes = [IsAuthenticated, IsAdmin]
    
    def post(self, request, pk):
        try:
            user = User.objects.get(pk=pk)
        except User.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '用户不存在')
        
        serializer = AdminResetPasswordSerializer(data=request.data)
        if not serializer.is_valid():
            return error(ErrorCode.BAD_REQUEST, '参数错误')
        
        user.set_password(serializer.validated_data.get('newPassword'))
        user.save()
        return ok(message='密码重置成功')
