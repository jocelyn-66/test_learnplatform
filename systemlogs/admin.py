from django.contrib import admin
from .models import SystemLog


@admin.register(SystemLog)
class SystemLogAdmin(admin.ModelAdmin):
    list_display = ['user_name', 'user_role', 'action', 'target_type', 'target_name', 'created_at']
    list_filter = ['action', 'user_role', 'created_at']
    search_fields = ['user_name', 'target_name', 'details']
    ordering = ['-created_at']
    
    readonly_fields = [f.name for f in SystemLog._meta.fields]
    
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False
    
    def has_delete_permission(self, request, obj=None):
        return False
