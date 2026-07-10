from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated, IsAdminUser
from django.shortcuts import get_object_or_404

from .models import Conversation, Message, SupportTicket
from .serializers import (
    RegisterSerializer,
    UserSerializer,
    ConversationSerializer,
    ConversationListSerializer,
    ChatInputSerializer,
    SupportTicketSerializer,
)
from .ai_engine import get_ai_response


# ─────────────────────────────────────────────
#  Auth
# ─────────────────────────────────────────────

class RegisterView(generics.CreateAPIView):
    """
    POST /api/register/
    Register a new user account.
    """
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]


class MeView(APIView):
    """
    GET /api/me/
    Return the currently authenticated user's profile
    (used by the frontend to check is_staff status).
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)


# ─────────────────────────────────────────────
#  Chat
# ─────────────────────────────────────────────

class SendMessageView(APIView):
    """
    POST /api/chat/
    Send a user message, receive an AI reply.
    Body: { message: str, conversation_id?: int }
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChatInputSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        user_message = serializer.validated_data['message']
        conversation_id = serializer.validated_data.get('conversation_id')

        # Get existing or create new conversation
        if conversation_id:
            conversation = get_object_or_404(
                Conversation, id=conversation_id, user=request.user
            )
        else:
            conversation = Conversation.objects.create(
                user=request.user,
                title=user_message[:60]
            )

        # Persist user message
        Message.objects.create(
            conversation=conversation,
            role='user',
            content=user_message
        )

        # Build history for AI context
        history = list(
            conversation.messages.values('role', 'content')
        )

        # Get AI reply
        ai_reply = get_ai_response(history)

        # Persist AI message
        Message.objects.create(
            conversation=conversation,
            role='assistant',
            content=ai_reply
        )

        return Response({
            'conversation_id': conversation.id,
            'reply': ai_reply,
        }, status=status.HTTP_200_OK)


# ─────────────────────────────────────────────
#  Conversations
# ─────────────────────────────────────────────

class ConversationListView(generics.ListAPIView):
    """
    GET /api/conversations/
    List current user's conversations (admins see all).
    """
    serializer_class = ConversationListSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.is_staff:
            return Conversation.objects.all()
        return Conversation.objects.filter(user=user)


class ConversationDetailView(generics.RetrieveAPIView):
    """
    GET /api/conversations/<id>/
    Retrieve a single conversation with all its messages.
    """
    serializer_class = ConversationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.is_staff:
            return Conversation.objects.all()
        return Conversation.objects.filter(user=user)


class ResolveConversationView(APIView):
    """
    PATCH /api/conversations/<id>/resolve/
    Mark a conversation as resolved.
    """
    permission_classes = [IsAuthenticated]

    def patch(self, request, pk):
        conversation = get_object_or_404(
            Conversation, id=pk, user=request.user
        )
        conversation.is_resolved = True
        conversation.save()
        return Response({'status': 'resolved', 'id': conversation.id})


class DeleteConversationView(APIView):
    """
    DELETE /api/conversations/<id>/
    Delete a conversation (only owner can delete).
    """
    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):
        conversation = get_object_or_404(
            Conversation, id=pk, user=request.user
        )
        conversation.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


# ─────────────────────────────────────────────
#  Support Tickets
# ─────────────────────────────────────────────

class EscalateToTicketView(APIView):
    """
    POST /api/conversations/<id>/escalate/
    Create a support ticket from a conversation.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        conversation = get_object_or_404(
            Conversation, id=pk, user=request.user
        )
        if hasattr(conversation, 'ticket'):
            return Response(
                {'detail': 'Ticket already exists for this conversation.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        ticket = SupportTicket.objects.create(
            conversation=conversation,
            priority=request.data.get('priority', 'medium')
        )
        return Response(SupportTicketSerializer(ticket).data,
                        status=status.HTTP_201_CREATED)


# ─────────────────────────────────────────────
#  Admin
# ─────────────────────────────────────────────

class AdminConversationView(generics.ListAPIView):
    """
    GET /api/admin/conversations/
    Admin only — view all conversations.
    """
    serializer_class = ConversationListSerializer
    permission_classes = [IsAdminUser]
    queryset = Conversation.objects.all()


class AdminTicketView(generics.ListAPIView):
    """
    GET /api/admin/tickets/
    Admin only — view all support tickets.
    """
    serializer_class = SupportTicketSerializer
    permission_classes = [IsAdminUser]
    queryset = SupportTicket.objects.all()
