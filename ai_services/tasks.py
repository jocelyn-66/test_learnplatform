import logging
import os
import uuid

from celery import shared_task
from django.conf import settings

from .services import generate_cover_image


logger = logging.getLogger(__name__)


def _extension_from_content_type(content_type: str) -> str:
    normalized = (content_type or '').split(';', 1)[0].strip().lower()
    if normalized == 'image/jpeg':
        return 'jpg'
    if normalized == 'image/webp':
        return 'webp'
    return 'png'


@shared_task(bind=True, max_retries=1)
def generate_ai_course_cover(self, title: str, description: str = '') -> dict:
    self.update_state(state='STARTED')
    try:
        data, content_type = generate_cover_image(title, description)
        extension = _extension_from_content_type(content_type)
        filename = f'{uuid.uuid4()}.{extension}'
        cover_dir = os.path.join(settings.MEDIA_ROOT, 'covers', 'ai')
        os.makedirs(cover_dir, exist_ok=True)
        filepath = os.path.join(cover_dir, filename)

        with open(filepath, 'wb') as output:
            output.write(data)

        media_url = settings.MEDIA_URL.rstrip('/')
        return {
            'imageUrl': f'{media_url}/covers/ai/{filename}',
            'contentType': content_type,
            'fileName': f'ai-course-cover.{extension}',
        }
    except Exception as exc:
        logger.exception('Failed to generate AI course cover for title: %s', title)
        raise self.retry(exc=exc, countdown=10)
