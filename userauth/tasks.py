import logging

from celery import shared_task
from django.core.mail import send_mail


logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=2)
def send_verification_code_email(self, email: str, code: str) -> bool:
    try:
        send_mail(
            subject='【在线学习平台】验证码',
            message=f'您的验证码是：{code}，10分钟内有效。',
            from_email=None,
            recipient_list=[email],
            fail_silently=False,
        )
    except Exception as exc:
        logger.exception('Failed to send verification code email to %s', email)
        raise self.retry(exc=exc, countdown=10)

    return True
