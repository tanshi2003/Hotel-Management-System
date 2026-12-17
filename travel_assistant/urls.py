from django.urls import path

from .views import ConversationListCreateView, ConversationMessagesView, TravelChatView

app_name = 'travel_assistant'

urlpatterns = [
    path('conversations/', ConversationListCreateView.as_view(), name='conversations'),
    path('conversations/<uuid:conversation_id>/messages/', ConversationMessagesView.as_view(), name='messages'),
    path('conversations/<uuid:conversation_id>/chat/', TravelChatView.as_view(), name='chat'),
]
