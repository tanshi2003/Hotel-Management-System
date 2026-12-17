import json
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import ChatMessage, Conversation


class TravelAssistantApiTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(email='guest@example.com', password='Strong-test-password-123')
        self.client.force_login(self.user)

    def test_guest_can_create_conversation(self):
        response = self.client.post(
            reverse('travel_assistant:conversations'),
            data=json.dumps({'title': 'Jaipur trip'}),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Conversation.objects.filter(user=self.user).count(), 1)

    def test_guest_cannot_read_another_users_conversation(self):
        other = get_user_model().objects.create_user(email='other@example.com', password='Strong-test-password-123')
        conversation = Conversation.objects.create(user=other)
        response = self.client.get(reverse('travel_assistant:messages', args=[conversation.public_id]))
        self.assertEqual(response.status_code, 404)

    def test_chat_rejects_empty_message(self):
        conversation = Conversation.objects.create(user=self.user)
        response = self.client.post(
            reverse('travel_assistant:chat', args=[conversation.public_id]),
            data=json.dumps({'message': '   '}),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 400)

    @override_settings(TRAVEL_AI_API_KEY='test-key')
    @patch('travel_assistant.views.generate_assistant_reply', return_value='Here is a thoughtful Jaipur itinerary.')
    def test_chat_persists_both_messages(self, mocked_reply):
        conversation = Conversation.objects.create(user=self.user)
        response = self.client.post(
            reverse('travel_assistant:chat', args=[conversation.public_id]),
            data=json.dumps({'message': 'Plan a weekend in Jaipur.'}),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(ChatMessage.objects.filter(conversation=conversation).count(), 2)
        self.assertEqual(response.json()['message']['role'], 'assistant')

    def test_chat_reports_missing_provider_key(self):
        conversation = Conversation.objects.create(user=self.user)
        with override_settings(TRAVEL_AI_API_KEY=''):
            response = self.client.post(
                reverse('travel_assistant:chat', args=[conversation.public_id]),
                data=json.dumps({'message': 'Plan a trip.'}),
                content_type='application/json',
            )
        self.assertEqual(response.status_code, 503)
