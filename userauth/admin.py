from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, VerificationCode


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ['email', 'name', 'username', 'roles', 'disabled', 'created_at']
    list_filter = ['disabled', 'roles', 'created_at']
    search_fields = ['email', 'name', 'username']
    ordering = ['-created_at']
    
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('个人信息', {'fields': ('username', 'name', 'roles')}),
        ('权限', {'fields': ('disabled', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('重要日期', {'fields': ('last_login', 'created_at', 'updated_at')}),
    )
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'username', 'name', 'password1', 'password2', 'roles'),
        }),
    )
    
    readonly_fields = ['created_at', 'updated_at']


@admin.register(VerificationCode)
class VerificationCodeAdmin(admin.ModelAdmin):
    list_display = ['email', 'code', 'created_at', 'expires_at']
    list_filter = ['created_at']
    search_fields = ['email', 'code']
    ordering = ['-created_at']
