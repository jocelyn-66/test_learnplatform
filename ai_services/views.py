import json

from celery.result import AsyncResult
from django.http import StreamingHttpResponse
from django.utils import timezone
from djangorestframework_camel_case.render import CamelCaseJSONRenderer
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from utils.response import ErrorCode, error, ok

from .models import AiConversation, AiMessage
from .renderers import EventStreamRenderer
from .services import stream_chat_model, build_assistant_messages, title_from_message
from .tasks import generate_ai_course_cover


def _conversation_payload(conversation: AiConversation) -> dict:
    last_message = conversation.messages.order_by('-created_at').first()
    preview = ''
    if last_message:
        preview = last_message.content.strip().replace('\n', ' ')
        if len(preview) > 42:
            preview = f'{preview[:42]}...'

    return {
        'id': str(conversation.id),
        'title': conversation.title,
        'createdAt': conversation.created_at.isoformat(),
        'updatedAt': conversation.updated_at.isoformat(),
        'contextLabel': conversation.context_label,
        'messageCount': conversation.messages.count(),
        'lastMessagePreview': preview,
    }


def _message_payload(message: AiMessage) -> dict:
    return {
        'id': str(message.id),
        'role': message.role,
        'content': message.content,
        'status': message.status,
        'createdAt': message.created_at.isoformat(),
    }


def _sse(event: str, data: dict) -> str:
    return f'event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n'


class AiConversationListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        conversations = AiConversation.objects.filter(user=request.user).order_by('-updated_at')[:30]
        return ok([_conversation_payload(conversation) for conversation in conversations])

    def post(self, request):
        title = (request.data.get('title') or '新的答疑会话').strip()[:120]
        context_label = (request.data.get('contextLabel') or request.data.get('context_label') or '').strip()[:200]
        conversation = AiConversation.objects.create(
            user=request.user,
            title=title or '新的答疑会话',
            context_label=context_label,
        )
        return ok(_conversation_payload(conversation), '创建成功')


class AiConversationMessagesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            conversation = AiConversation.objects.get(pk=pk, user=request.user)
        except AiConversation.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '会话不存在')

        messages = conversation.messages.order_by('created_at')
        return ok([_message_payload(message) for message in messages])


class AiConversationDeleteView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):
        try:
            conversation = AiConversation.objects.get(pk=pk, user=request.user)
        except AiConversation.DoesNotExist:
            return error(ErrorCode.NOT_FOUND, '会话不存在')

        conversation.delete()
        return ok(message='删除成功')


class AiAssistantStreamChatView(APIView):
    permission_classes = [IsAuthenticated]
    renderer_classes = [EventStreamRenderer, CamelCaseJSONRenderer]

    def post(self, request):
        message = (request.data.get('message') or '').strip()
        if not message:
            return error(ErrorCode.BAD_REQUEST, '问题不能为空')

        context = request.data.get('context') or {}
        history = request.data.get('messages') or []
        conversation_id = request.data.get('conversationId') or request.data.get('conversation_id')
        context_label = ''
        if isinstance(context, dict):
            route = context.get('route') if isinstance(context.get('route'), dict) else {}
            context_label = route.get('path') or ''

        if conversation_id:
            try:
                conversation = AiConversation.objects.get(pk=conversation_id, user=request.user)
            except AiConversation.DoesNotExist:
                return error(ErrorCode.NOT_FOUND, '会话不存在')
        else:
            conversation = AiConversation.objects.create(
                user=request.user,
                title=title_from_message(message),
                context_label=context_label[:200],
            )

        if conversation.title == '新的答疑会话':
            conversation.title = title_from_message(message)
        if context_label and not conversation.context_label:
            conversation.context_label = context_label[:200]
        conversation.save(update_fields=['title', 'context_label', 'updated_at'])

        AiMessage.objects.create(
            conversation=conversation,
            role='user',
            content=message,
            status='sent',
            metadata={'context': context},
        )
        conversation.updated_at = timezone.now()
        conversation.save(update_fields=['updated_at'])

        model_messages = build_assistant_messages(message, history, context)

        def event_stream():
            answer_parts = []
            yield _sse('meta', {
                'conversationId': str(conversation.id),
                'title': conversation.title,
            })

            try:
                for delta in stream_chat_model(model_messages):
                    answer_parts.append(delta)
                    yield _sse('delta', {'delta': delta})

                answer = ''.join(answer_parts).strip()
                if not answer:
                    answer = '我暂时没有生成有效回答，请换个问法再试一次。'
                AiMessage.objects.create(
                    conversation=conversation,
                    role='assistant',
                    content=answer,
                    status='sent',
                )
                conversation.updated_at = timezone.now()
                conversation.save(update_fields=['updated_at'])
                yield _sse('done', {'conversationId': str(conversation.id)})
            except Exception as exc:
                if answer_parts:
                    AiMessage.objects.create(
                        conversation=conversation,
                        role='assistant',
                        content=''.join(answer_parts),
                        status='error',
                        metadata={'error': str(exc)},
                    )
                yield _sse('error', {'message': f'AI 答疑生成失败：{exc}'})

        response = StreamingHttpResponse(event_stream(), content_type='text/event-stream; charset=utf-8')
        response['Cache-Control'] = 'no-cache'
        response['X-Accel-Buffering'] = 'no'
        return response


class AiCourseCoverGenerateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if not (request.user.is_teacher() or request.user.is_admin()):
            return error(ErrorCode.FORBIDDEN, '权限不足', status_code=403)

        title = (request.data.get('title') or '').strip()
        description = (request.data.get('description') or '').strip()
        if not title:
            return error(ErrorCode.BAD_REQUEST, '课程标题不能为空')

        try:
            task = generate_ai_course_cover.delay(title, description)
        except Exception as exc:
            return error(ErrorCode.INTERNAL_ERROR, f'AI 封面任务创建失败：{exc}', status_code=500)

        return ok({
            'taskId': task.id,
            'status': 'PENDING',
        }, 'AI 封面生成任务已创建')


class AiCourseCoverGenerateStatusView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, task_id):
        if not (request.user.is_teacher() or request.user.is_admin()):
            return error(ErrorCode.FORBIDDEN, '权限不足', status_code=403)

        task = AsyncResult(task_id)
        payload = {
            'taskId': task_id,
            'status': task.state,
        }

        if task.successful():
            result = task.result if isinstance(task.result, dict) else {}
            payload.update(result)
        elif task.failed():
            payload['message'] = str(task.result or 'AI 封面生成失败')

        return ok(payload)
