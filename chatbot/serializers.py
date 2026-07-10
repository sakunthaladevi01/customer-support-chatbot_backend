from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Conversation, Message, SupportTicket


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'is_staff']


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ['username', 'email', 'password']

    def create(self, validated_data):
        return User.objects.create_user(
            username=validated_data['username'],
            email=validated_data.get('email', ''),
            password=validated_data['password'],
        )


class MessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Message
        fields = ['id', 'role', 'content', 'created_at']
        read_only_fields = ['id', 'created_at']


class ConversationSerializer(serializers.ModelSerializer):
    messages = MessageSerializer(many=True, read_only=True)
    user = UserSerializer(read_only=True)

    class Meta:
        model = Conversation
        fields = ['id', 'title', 'created_at', 'updated_at',
                  'is_resolved', 'user', 'messages']
        read_only_fields = ['id', 'created_at', 'updated_at', 'user']


class ConversationListSerializer(serializers.ModelSerializer):
    """Lightweight — no nested messages, just last message preview."""
    user = UserSerializer(read_only=True)
    last_message = serializers.SerializerMethodField()
    message_count = serializers.SerializerMethodField()

    class Meta:
        model = Conversation
        fields = ['id', 'title', 'created_at', 'updated_at',
                  'is_resolved', 'user', 'last_message', 'message_count']

    def get_last_message(self, obj):
        last = obj.messages.last()
        if last:
            return {'role': last.role, 'content': last.content[:100]}
        return None

    def get_message_count(self, obj):
        return obj.messages.count()


class ChatInputSerializer(serializers.Serializer):
    """Validates incoming chat messages from the React frontend."""
    message = serializers.CharField(max_length=2000)
    conversation_id = serializers.IntegerField(required=False, allow_null=True)


class SupportTicketSerializer(serializers.ModelSerializer):
    conversation = ConversationListSerializer(read_only=True)
    assigned_to = UserSerializer(read_only=True)

    class Meta:
        model = SupportTicket
        fields = ['id', 'conversation', 'assigned_to', 'status',
                  'priority', 'notes', 'created_at', 'updated_at']
