import logging
import requests
from django.conf import settings

from .prompts import TRAVEL_CONCIERGE_PROMPT

logger = logging.getLogger(__name__)


class AssistantNotConfigured(Exception):
    pass


class AssistantProviderError(Exception):
    pass


def generate_assistant_reply(messages):
    """Call the configured Gemini-compatible REST provider without exposing its key."""
    provider = getattr(settings, 'TRAVEL_AI_PROVIDER', 'gemini').lower()
    api_key = getattr(settings, 'TRAVEL_AI_API_KEY', '')
    model = getattr(settings, 'TRAVEL_AI_MODEL', 'gemini-2.5-flash')
    if not api_key:
        raise AssistantNotConfigured('The travel assistant has not been configured yet.')

    if provider != 'gemini':
        raise AssistantNotConfigured(f'Unsupported travel assistant provider: {provider}')

    # Gemini REST content format. Only a bounded, server-loaded history is sent.
    contents = []
    for item in messages:
        contents.append({
            'role': 'user' if item['role'] == 'user' else 'model',
            'parts': [{'text': item['content']}],
        })

    url = f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent'
    payload = {
        'system_instruction': {'parts': [{'text': TRAVEL_CONCIERGE_PROMPT}]},
        'contents': contents,
        'generationConfig': {
            'temperature': 0.65,
            'maxOutputTokens': 1200,
            'responseMimeType': 'text/plain',
        },
    }
    try:
        response = requests.post(
            url,
            params={'key': api_key},
            json=payload,
            timeout=(5, 35),
        )
        response.raise_for_status()
        data = response.json()
        candidates = data.get('candidates') or []
        parts = (candidates[0].get('content') or {}).get('parts') or []
        answer = '\n'.join(part.get('text', '') for part in parts).strip()
        if not answer:
            raise AssistantProviderError('The assistant returned an empty response.')
        return answer
    except requests.Timeout as exc:
        logger.warning('Travel assistant provider timed out')
        raise AssistantProviderError('The travel assistant is taking too long. Please try again.') from exc
    except requests.RequestException as exc:
        logger.exception('Travel assistant provider request failed')
        raise AssistantProviderError('The travel assistant is temporarily unavailable.') from exc
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        logger.exception('Unexpected travel assistant provider response')
        raise AssistantProviderError('The travel assistant returned an unexpected response.') from exc
