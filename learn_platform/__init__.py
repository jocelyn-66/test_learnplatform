# Celery应用将在需要时导入
from .celery import app as celery_app

__all__ = ('celery_app',)
