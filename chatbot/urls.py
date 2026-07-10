from django.urls import path
from .views import (
    RegisterView,
    MeView,
    SendMessageView,
    ConversationListView,
    ConversationDetailView,
    ResolveConversationView,
    DeleteConversationView,
    EscalateToTicketView,
    AdminConversationView,
    AdminTicketView,
)

urlpatterns = [
    # Auth
    path('register/', RegisterView.as_view(), name='register'),
    path('me/', MeView.as_view(), name='me'),

    # Chat
    path('chat/', SendMessageView.as_view(), name='send-message'),

    # Conversations
    path('conversations/', ConversationListView.as_view(), name='conversations'),
    path('conversations/<int:pk>/', ConversationDetailView.as_view(), name='conversation-detail'),
    path('conversations/<int:pk>/resolve/', ResolveConversationView.as_view(), name='resolve'),
    path('conversations/<int:pk>/delete/', DeleteConversationView.as_view(), name='delete-conversation'),
    path('conversations/<int:pk>/escalate/', EscalateToTicketView.as_view(), name='escalate'),

    # Admin
    path('admin/conversations/', AdminConversationView.as_view(), name='admin-conversations'),
    path('admin/tickets/', AdminTicketView.as_view(), name='admin-tickets'),
]
