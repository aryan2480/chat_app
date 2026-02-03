import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.utils import timezone
from .models import ChatRoom, Message
import asyncio


class ChatConsumer(AsyncWebsocketConsumer):
    """
    WebSocket consumer for real-time chat between two users.
    Handles connection, disconnection, and message broadcasting.
    """

    async def connect(self):
        """Handle WebSocket connection"""
        self.room_id = self.scope['url_route']['kwargs']['room_id']
        self.room_group_name = f'chat_{self.room_id}'
        self.user = self.scope["user"]

        # Verify user is part of this chat room
        has_access = await self.user_has_access()
        if not has_access:
            await self.close()
            return

        # Join the room group
        await self.channel_layer.group_add(self.room_group_name, self.channel_name)
        await self.accept()

        # Mark user as online
        await self.update_user_online_status(True)

        # Notify others that user is online
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'user_online',
                'username': self.user.username,
            }
        )

    async def disconnect(self, close_code):
        """Handle WebSocket disconnection"""
        # Mark user as offline
        await self.update_user_online_status(False)

        # Notify others that user is offline
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'user_offline',
                'username': self.user.username,
            }
        )

        # Leave room group
        await self.channel_layer.group_discard(self.room_group_name, self.channel_name)

    async def receive(self, text_data):
        """Handle incoming WebSocket messages"""
        try:
            data = json.loads(text_data)
            message_text = data.get('message', '').strip()
            mood = data.get('mood', 'chill')

            if not message_text:
                return

            # Save message to database
            message = await self.save_message(message_text, mood)

            # Broadcast message to room group
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'chat_message',
                    'message': message_text,
                    'username': self.user.username,
                    'mood': mood,
                    'timestamp': message.created_at.isoformat(),
                    'user_id': self.user.id,
                }
            )
        except json.JSONDecodeError:
            pass
        except Exception as e:
            print(f"Error in receive: {e}")

    async def chat_message(self, event):
        """Handle chat message events"""
        await self.send(text_data=json.dumps({
            'type': 'chat_message',
            'message': event['message'],
            'username': event['username'],
            'mood': event['mood'],
            'timestamp': event['timestamp'],
            'user_id': event['user_id'],
            'is_own': event['user_id'] == self.user.id,
        }))

    async def user_online(self, event):
        """Notify that a user is online"""
        await self.send(text_data=json.dumps({
            'type': 'user_online',
            'username': event['username'],
        }))

    async def user_offline(self, event):
        """Notify that a user is offline"""
        await self.send(text_data=json.dumps({
            'type': 'user_offline',
            'username': event['username'],
        }))

    async def typing_indicator(self, event):
        """Handle typing indicators"""
        await self.send(text_data=json.dumps({
            'type': 'typing_indicator',
            'username': event['username'],
        }))

    @database_sync_to_async
    def user_has_access(self):
        """Verify user is part of this chat room"""
        try:
            room = ChatRoom.objects.get(room_id=self.room_id)
            return self.user in [room.user1, room.user2]
        except ChatRoom.DoesNotExist:
            return False

    @database_sync_to_async
    def save_message(self, message_text, mood):
        """Save message to database"""
        room = ChatRoom.objects.get(room_id=self.room_id)
        return Message.objects.create(
            room=room,
            sender=self.user,
            message=message_text,
            mood=mood,
        )

    @database_sync_to_async
    def update_user_online_status(self, is_online):
        """Update user's online status"""
        user = self.user
        user.profile.is_online = is_online
        user.profile.save()


class TypingConsumer(AsyncWebsocketConsumer):
    """Handle typing indicators without saving to database"""

    async def connect(self):
        self.room_id = self.scope['url_route']['kwargs']['room_id']
        self.room_group_name = f'typing_{self.room_id}'
        self.user = self.scope["user"]

        await self.channel_layer.group_add(self.room_group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.room_group_name, self.channel_name)

    async def receive(self, text_data):
        try:
            data = json.loads(text_data)
            is_typing = data.get('is_typing', False)

            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'typing_update',
                    'username': self.user.username,
                    'is_typing': is_typing,
                }
            )
        except json.JSONDecodeError:
            pass

    async def typing_update(self, event):
        await self.send(text_data=json.dumps({
            'type': 'typing_indicator',
            'username': event['username'],
            'is_typing': event['is_typing'],
        }))
