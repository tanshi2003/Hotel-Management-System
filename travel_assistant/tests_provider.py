from django.test import SimpleTestCase, override_settings
from unittest.mock import patch

from .services import AssistantNotConfigured, generate_assistant_reply


class GeminiProviderTests(SimpleTestCase):
    @override_settings(TRAVEL_AI_API_KEY='')
    def test_missing_key_is_explicit(self):
        with self.assertRaises(AssistantNotConfigured):
            generate_assistant_reply([{'role': 'user', 'content': 'Plan a trip'}])

    @override_settings(TRAVEL_AI_API_KEY='secret', TRAVEL_AI_PROVIDER='gemini', TRAVEL_AI_MODEL='test-model')
    @patch('travel_assistant.services.requests.post')
    def test_parses_gemini_text_response(self, post):
        class Response:
            def raise_for_status(self):
                return None

            def json(self):
                return {'candidates': [{'content': {'parts': [{'text': 'Day one: explore.'}]}}]}

        post.return_value = Response()
        result = generate_assistant_reply([{'role': 'user', 'content': 'Plan Jaipur'}])
        self.assertEqual(result, 'Day one: explore.')
        self.assertIn('test-model:generateContent', post.call_args.args[0])
