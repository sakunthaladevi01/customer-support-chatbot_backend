from django.test import TestCase
from django.contrib.auth.models import User
from rest_framework.test import APIClient
from unittest.mock import patch
from .models import Conversation, Message


class AuthTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_register(self):
        res = self.client.post('/api/register/', {
            'username': 'newuser',
            'password': 'securepass123',
            'email': 'new@example.com'
        })
        self.assertEqual(res.status_code, 201)
        self.assertTrue(User.objects.filter(username='newuser').exists())

    def test_login_returns_tokens(self):
        User.objects.create_user('tester', password='pass1234')
        res = self.client.post('/api/token/', {
            'username': 'tester',
            'password': 'pass1234'
        })
        self.assertEqual(res.status_code, 200)
        self.assertIn('access', res.data)
        self.assertIn('refresh', res.data)


class ChatTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user('chatuser', password='pass1234')
        res = self.client.post('/api/token/', {
            'username': 'chatuser',
            'password': 'pass1234'
        })
        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {res.data['access']}"
        )

    @patch('chatbot.views.get_ai_response', return_value='Hello! How can I help?')
    def test_creates_conversation_on_first_message(self, mock_ai):
        res = self.client.post('/api/chat/', {'message': 'Hi there!'})
        self.assertEqual(res.status_code, 200)
        self.assertIn('conversation_id', res.data)
        self.assertEqual(res.data['reply'], 'Hello! How can I help?')
        self.assertEqual(Conversation.objects.count(), 1)
        self.assertEqual(Message.objects.count(), 2)  # user + bot

    @patch('chatbot.views.get_ai_response', return_value='Sure, I can help.')
    def test_continues_existing_conversation(self, mock_ai):
        conv = Conversation.objects.create(user=self.user, title='Test')
        res = self.client.post('/api/chat/', {
            'message': 'Follow-up question',
            'conversation_id': conv.id
        })
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data['conversation_id'], conv.id)

    def test_list_conversations(self):
        Conversation.objects.create(user=self.user, title='Chat 1')
        Conversation.objects.create(user=self.user, title='Chat 2')
        res = self.client.get('/api/conversations/')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.data), 2)

    def test_resolve_conversation(self):
        conv = Conversation.objects.create(user=self.user, title='Test')
        res = self.client.patch(f'/api/conversations/{conv.id}/resolve/')
        self.assertEqual(res.status_code, 200)
        conv.refresh_from_db()
        self.assertTrue(conv.is_resolved)
