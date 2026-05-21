import base64
import io
import json
import mimetypes
import re
import urllib.error
import urllib.request
from typing import Any
from urllib.parse import urlparse

from django.conf import settings


AI_REVIEW_CONFIDENCE_THRESHOLD = 0.75
AI_CONTEXT_LIMIT = 6000
AI_ANSWER_LIMIT = 4000
IMAGE_FETCH_TIMEOUT = 60


def content_to_text(content: Any) -> str:
    """提取 LangChain 消息内容中的文本。"""
    if content is None:
        return ''
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict):
                text = item.get('text') or item.get('content')
                if text:
                    parts.append(str(text))
        return '\n'.join(parts)
    return str(content)


def _truncate_text(value: Any, limit: int) -> str:
    text = content_to_text(value).strip()
    if len(text) <= limit:
        return text
    return f'{text[:limit]}...'


def title_from_message(message: str) -> str:
    normalized = re.sub(r'\s+', ' ', message).strip()
    if not normalized:
        return '新的答疑会话'
    return normalized[:20] + ('...' if len(normalized) > 20 else '')


def build_assistant_messages(message: str, history: list[dict], context: dict) -> list[tuple[str, str]]:
    context_text = _truncate_text(json.dumps(context or {}, ensure_ascii=False), AI_CONTEXT_LIMIT)
    system_prompt = (
        '你是在线课程学习平台中的 AI 答疑助手。'
        '你需要用简洁、准确、适合学生理解的中文回答问题。'
        '如果当前学习上下文里包含课程、课时或作业信息，请优先结合这些信息回答。'
        '如果上下文不足，请明确说明你是基于通用知识回答，不要编造课程中不存在的内容。'
    )
    messages: list[tuple[str, str]] = [('system', f'{system_prompt}\n\n当前学习上下文：\n{context_text}')]

    recent_history = list(history or [])[-12:]
    if recent_history:
        last = recent_history[-1]
        if last.get('role') == 'user' and str(last.get('content', '')).strip() == message.strip():
            recent_history = recent_history[:-1]

    for item in recent_history:
        role = item.get('role')
        content = _truncate_text(item.get('content', ''), 1200)
        if role in {'user', 'assistant'} and content:
            messages.append((role, content))

    messages.append(('human', message))
    return messages


def stream_chat_model(messages: list[tuple[str, str]]):
    from utils.llm import chat_model

    for chunk in chat_model.stream(messages):
        text = content_to_text(getattr(chunk, 'content', chunk))
        if text:
            yield text


def _extract_json_object(text: str) -> dict | None:
    text = text.strip()
    if not text:
        return None
    try:
        value = json.loads(text)
        return value if isinstance(value, dict) else None
    except json.JSONDecodeError:
        pass

    match = re.search(r'\{.*\}', text, re.S)
    if not match:
        return None
    try:
        value = json.loads(match.group(0))
        return value if isinstance(value, dict) else None
    except json.JSONDecodeError:
        return None


def _normalize_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    text = str(value).strip().lower()
    return text in {'true', 'yes', 'y', '1', '正确', '对', '是'}


def _normalize_confidence(value: Any) -> float:
    try:
        confidence = float(value)
    except (TypeError, ValueError):
        return 0.0
    if confidence > 1:
        confidence = confidence / 100
    return max(0.0, min(1.0, confidence))


def judge_answer_with_ai(question, student_answer: Any) -> dict:
    from utils.llm import chat_model

    reference_answer = question.code_answer if question.type == 'CODE' else question.answer
    prompt_payload = {
        'questionType': question.type,
        'questionContent': question.content,
        'options': question.options or [],
        'referenceAnswer': reference_answer,
        'studentAnswer': student_answer,
        'codeLanguage': question.code_language,
    }
    prompt = (
        '你是在线学习平台的作业批改助手，只判断学生答案是否正确，不需要打分。'
        '请严格输出 JSON，不要输出 Markdown，不要输出多余解释。'
        'JSON 格式必须是：'
        '{"isCorrect": true/false, "confidence": 0到1之间的小数, "feedback": "给老师看的简短判断理由"}。'
        '如果没有参考答案，请根据题目意思、学生答案的完整性和合理性判断是否正确。'
        '如果题意或答案不足以确定，请给出最合理判断，并降低 confidence。'
        f'\n\n题目与答案：\n{json.dumps(prompt_payload, ensure_ascii=False)}'
    )

    response = chat_model.invoke([
        ('system', '你是严谨的中文作业批改助手。'),
        ('human', prompt),
    ])
    parsed = _extract_json_object(content_to_text(getattr(response, 'content', response)))
    if not parsed:
        raise ValueError('AI 返回结果不是有效 JSON')

    is_correct = _normalize_bool(parsed.get('isCorrect') if 'isCorrect' in parsed else parsed.get('is_correct'))
    confidence = _normalize_confidence(parsed.get('confidence'))
    feedback = content_to_text(parsed.get('feedback') or parsed.get('reason') or '').strip()
    return {
        'isCorrect': is_correct,
        'aiJudged': True,
        'aiConfidence': confidence,
        'aiFeedback': feedback or ('AI 判断正确' if is_correct else 'AI 判断错误'),
        'needsTeacherReview': confidence < AI_REVIEW_CONFIDENCE_THRESHOLD,
        'judgedBy': 'ai',
    }


def build_cover_prompt(title: str, description: str = '') -> str:
    return (
        '为在线课程生成一张高质量 16:9 横版课程封面图。'
        '画面要清晰、现代、适合作为学习平台课程卡片封面；主体居中，边缘留出安全区，避免重要内容贴边。'
        '不要包含文字、水印、二维码、品牌标识或界面截图。'
        '输出图片本身，或返回可下载图片 URL/base64。'
        f'\n课程标题：{title}'
        f'\n课程简介：{description or "无"}'
    )


def _walk_values(value: Any):
    if value is None:
        return
    if isinstance(value, (str, bytes)):
        yield value
        return
    if hasattr(value, 'model_dump'):
        try:
            yield from _walk_values(value.model_dump())
            return
        except Exception:
            pass
    if hasattr(value, 'dict'):
        try:
            yield from _walk_values(value.dict())
            return
        except Exception:
            pass
    if isinstance(value, dict):
        for item in value.values():
            yield from _walk_values(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from _walk_values(item)
    else:
        yield value


def _decode_data_url(value: str) -> tuple[bytes, str] | None:
    match = re.match(r'^data:(image/[^;]+);base64,(.+)$', value, re.S)
    if not match:
        return None
    return base64.b64decode(match.group(2)), match.group(1)


def _decode_base64_image(value: str) -> tuple[bytes, str] | None:
    compact = ''.join(value.strip().split())
    if len(compact) < 100:
        return None
    try:
        data = base64.b64decode(compact, validate=True)
    except Exception:
        return None
    if data.startswith(b'\x89PNG\r\n\x1a\n'):
        return data, 'image/png'
    if data.startswith(b'\xff\xd8\xff'):
        return data, 'image/jpeg'
    if data.startswith(b'RIFF') and b'WEBP' in data[:16]:
        return data, 'image/webp'
    return None


def _fetch_image_url(url: str) -> tuple[bytes, str]:
    request = urllib.request.Request(url, headers={'User-Agent': 'learn-platform-ai/1.0'})
    with urllib.request.urlopen(request, timeout=IMAGE_FETCH_TIMEOUT) as response:
        data = response.read()
        content_type = response.headers.get('Content-Type', '').split(';')[0].strip()
    if not content_type.startswith('image/'):
        guessed, _ = mimetypes.guess_type(url)
        content_type = guessed if guessed and guessed.startswith('image/') else 'image/png'
    return data, content_type


def _looks_like_image_url(url: str) -> bool:
    parsed = urlparse(url)
    host = parsed.netloc.lower()
    path = parsed.path.lower()
    if re.search(r'\.(png|jpe?g|webp|gif|bmp)(\?|$)', url, re.I):
        return True
    if any(keyword in host for keyword in ['dashscope', 'oss-', 'aliyuncs', 'aliyun']):
        return True
    if any(keyword in path for keyword in ['/image', '/images', '/img', 'output', 'result']):
        return True
    return False


def extract_image_from_model_response(response: Any) -> tuple[bytes, str]:
    candidates = []
    raw_values = [
        getattr(response, 'content', response),
        getattr(response, 'additional_kwargs', None),
        getattr(response, 'response_metadata', None),
        getattr(response, 'data', None),
    ]

    for key in ['generations', 'llm_output']:
        value = getattr(response, key, None)
        if value is not None:
            raw_values.append(value)

    for raw in raw_values:
        for value in _walk_values(raw):
            if isinstance(value, str):
                candidates.append(value)

    for value in candidates:
        decoded = _decode_data_url(value)
        if decoded:
            return decoded

    for value in candidates:
        for url in re.findall(r'https?://[^\s"\'<>]+', value):
            cleaned_url = url.rstrip(').,，。]')
            if _looks_like_image_url(cleaned_url):
                return _fetch_image_url(cleaned_url)

    for value in candidates:
        decoded = _decode_base64_image(value)
        if decoded:
            return decoded

    sample = ' | '.join(item[:160] for item in candidates[:5] if item.strip())
    if sample:
        raise ValueError(f'AI 模型没有返回可解析的图片，返回内容片段：{sample}')
    raise ValueError('AI 模型没有返回可解析的图片，返回内容为空')


def _image_model_name(image_model: Any) -> str:
    return (
        getattr(image_model, 'model_name', None)
        or getattr(image_model, 'model', None)
        or 'wan2.7-image'
    )


def _image_model_api_key(image_model: Any) -> str:
    api_key = getattr(image_model, 'openai_api_key', None)
    if hasattr(api_key, 'get_secret_value'):
        api_key = api_key.get_secret_value()
    api_key = str(api_key or '').strip()
    if not api_key:
        raise ValueError('DASHSCOPE_API_KEY 未配置，无法生成 AI 封面')
    return api_key


def _post_dashscope_image_request(endpoint: str, api_key: str, payload: dict) -> dict:
    request = urllib.request.Request(
        endpoint,
        data=json.dumps(payload, ensure_ascii=False).encode('utf-8'),
        headers={
            'Authorization': f'Bearer {api_key}',
            'Content-Type': 'application/json',
        },
        method='POST',
    )
    timeout = getattr(settings, 'AI_COVER_REQUEST_TIMEOUT', 180)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read().decode('utf-8', errors='replace')
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode('utf-8', errors='replace')
        raise ValueError(f'DashScope 图片接口请求失败：{exc.code} {detail[:500]}') from exc
    except urllib.error.URLError as exc:
        raise ValueError(f'DashScope 图片接口连接失败：{exc.reason}') from exc

    try:
        result = json.loads(body)
    except json.JSONDecodeError as exc:
        raise ValueError(f'DashScope 图片接口返回非 JSON 内容：{body[:300]}') from exc

    if result.get('code') and not result.get('output'):
        message = result.get('message') or result.get('code')
        raise ValueError(f'DashScope 图片接口返回错误：{message}')
    return result


def _generate_image_response(image_model: Any, prompt: str) -> Any:
    endpoint = getattr(
        settings,
        'DASHSCOPE_IMAGE_ENDPOINT',
        'https://dashscope.aliyuncs.com/api/v1/services/aigc/multimodal-generation/generation',
    )
    model_name = _image_model_name(image_model)
    api_key = _image_model_api_key(image_model)
    payload = {
        'model': model_name,
        'input': {
            'messages': [
                {
                    'role': 'user',
                    'content': [
                        {'text': prompt[:5000]},
                    ],
                },
            ],
        },
        'parameters': {
            'size': getattr(settings, 'AI_COVER_IMAGE_SIZE', '1024*576'),
            'n': 1,
            'watermark': False,
            'thinking_mode': getattr(settings, 'AI_COVER_THINKING_MODE', False),
        },
    }
    return _post_dashscope_image_request(endpoint, api_key, payload)


def _fit_image_size_limit(data: bytes, content_type: str, max_size: int) -> tuple[bytes, str]:
    if len(data) <= max_size:
        return data, content_type

    try:
        from PIL import Image

        image = Image.open(io.BytesIO(data))
        if image.mode not in {'RGB', 'L'}:
            image = image.convert('RGB')
    except Exception as exc:
        raise ValueError('AI 生成图片超过大小限制，且图片压缩失败') from exc

    max_dimension = max(image.size)
    for target_dimension in [1600, 1280, 1024, 800]:
        current = image
        if max_dimension > target_dimension:
            scale = target_dimension / max_dimension
            size = (max(1, int(image.width * scale)), max(1, int(image.height * scale)))
            current = image.resize(size, Image.LANCZOS)

        for quality in [92, 84, 76, 68, 60]:
            output = io.BytesIO()
            current.save(output, format='WEBP', quality=quality, method=6)
            compressed = output.getvalue()
            if len(compressed) <= max_size:
                return compressed, 'image/webp'

        for quality in [90, 82, 74, 66, 58]:
            output = io.BytesIO()
            current.save(output, format='JPEG', quality=quality, optimize=True)
            compressed = output.getvalue()
            if len(compressed) <= max_size:
                return compressed, 'image/jpeg'

    raise ValueError('AI 生成图片超过大小限制')


def generate_cover_image(title: str, description: str = '') -> tuple[bytes, str]:
    from utils.llm import image_model

    response = _generate_image_response(image_model, build_cover_prompt(title, description))
    data, content_type = extract_image_from_model_response(response)
    max_size = getattr(settings, 'AI_COVER_MAX_BYTES', 5 * 1024 * 1024)
    data, content_type = _fit_image_size_limit(data, content_type, max_size)
    if len(data) > max_size:
        raise ValueError('AI 生成图片超过大小限制')
    return data, content_type
