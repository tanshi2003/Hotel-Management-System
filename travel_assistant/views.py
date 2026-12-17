import json

from django.conf import settings
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.utils.text import Truncator
from django.views import View

from .models import ChatMessage, Conversation
from .services import (
    AssistantNotConfigured,
    AssistantProviderError,
    generate_assistant_reply,
)

MAX_MESSAGE_LENGTH = 4000
MAX_HISTORY_MESSAGES = 16


def _json_body(request):
    try:
        data = json.loads(request.body or '{}')
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None
    return data if isinstance(data, dict) else None


class ConversationListCreateView(LoginRequiredMixin, View):
    def get(self, request):
        conversations = Conversation.objects.filter(user=request.user).only(
            'public_id', 'title', 'created_at', 'updated_at'
        )[:50]
        return JsonResponse({'conversations': [
            {
                'id': str(item.public_id),
                'title': item.title,
                'createdAt': item.created_at.isoformat(),
                'updatedAt': item.updated_at.isoformat(),
            } for item in conversations
        ]})

    def post(self, request):
        data = _json_body(request)
        if data is None:
            return JsonResponse({'error': 'Send a valid JSON object.'}, status=400)
        title = str(data.get('title') or 'New travel plan').strip()[:120]
        conversation = Conversation.objects.create(user=request.user, title=title or 'New travel plan')
        return JsonResponse({'id': str(conversation.public_id), 'title': conversation.title}, status=201)


class ConversationMessagesView(LoginRequiredMixin, View):
    def get(self, request, conversation_id):
        conversation = get_object_or_404(
            Conversation.objects.filter(user=request.user), public_id=conversation_id
        )
        messages = conversation.messages.all()[:100]
        return JsonResponse({'conversationId': str(conversation.public_id), 'messages': [
            {'id': message.pk, 'role': message.role, 'content': message.content,
             'createdAt': message.created_at.isoformat()}
            for message in messages
        ]})


class TravelChatView(LoginRequiredMixin, View):
    http_method_names = ['post']

    def post(self, request, conversation_id):
        data = _json_body(request)
        if data is None:
            return JsonResponse({'error': 'Send a valid JSON object.'}, status=400)
        message = data.get('message')
        if not isinstance(message, str) or not message.strip():
            return JsonResponse({'error': 'Message cannot be empty.'}, status=400)
        message = message.strip()
        if len(message) > MAX_MESSAGE_LENGTH:
            return JsonResponse({'error': f'Message must be {MAX_MESSAGE_LENGTH} characters or fewer.'}, status=400)

        conversation = get_object_or_404(
            Conversation.objects.filter(user=request.user), public_id=conversation_id
        )
        ChatMessage.objects.create(conversation=conversation, role=ChatMessage.Role.USER, content=message)
        history = list(conversation.messages.order_by('-created_at', '-pk')[:MAX_HISTORY_MESSAGES])
        history.reverse()
        payload = [{'role': item.role, 'content': item.content} for item in history]

        try:
            answer = generate_assistant_reply(payload)
        except AssistantNotConfigured as exc:
            # Keep the user message so it is not lost, but clearly report setup status.
            return JsonResponse({'error': str(exc), 'code': 'assistant_not_configured'}, status=503)
        except AssistantProviderError as exc:
            return JsonResponse({'error': str(exc), 'code': 'assistant_unavailable'}, status=502)

        assistant_message = ChatMessage.objects.create(
            conversation=conversation,
            role=ChatMessage.Role.ASSISTANT,
            content=answer,
        )
        if conversation.messages.count() == 2 and conversation.title == 'New travel plan':
            conversation.title = Truncator(message).chars(72)
        conversation.save(update_fields=['title', 'updated_at'])
        return JsonResponse({
            'conversationId': str(conversation.public_id),
            'message': {
                'id': assistant_message.pk,
                'role': assistant_message.role,
                'content': assistant_message.content,
                'createdAt': assistant_message.created_at.isoformat(),
            },
        }, status=200)
