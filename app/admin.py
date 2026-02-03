from django.contrib import admin
from .models import UserProfile, ChatRoom, Message, FriendRequest, Friendship, MoodAnalytics


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'emoji', 'current_mood', 'is_online', 'last_seen', 'created_at')
    list_filter = ('current_mood', 'is_online')
    search_fields = ('user__username', 'bio')


@admin.register(ChatRoom)
class ChatRoomAdmin(admin.ModelAdmin):
    list_display = ('room_id', 'name', 'is_group', 'created_at', 'updated_at')
    list_filter = ('is_group', 'created_at')
    search_fields = ('name', 'room_id')
    filter_horizontal = ('participants',)


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ('sender', 'room', 'mood', 'is_read', 'created_at', 'short_content')
    list_filter = ('mood', 'is_read', 'created_at')
    search_fields = ('sender__username', 'content')
    
    def short_content(self, obj):
        return obj.content[:50] + '...' if len(obj.content) > 50 else obj.content
    short_content.short_description = 'Content'


@admin.register(FriendRequest)
class FriendRequestAdmin(admin.ModelAdmin):
    list_display = ('from_user', 'to_user', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('from_user__username', 'to_user__username')


@admin.register(Friendship)
class FriendshipAdmin(admin.ModelAdmin):
    list_display = ('user1', 'user2', 'created_at')
    search_fields = ('user1__username', 'user2__username')


@admin.register(MoodAnalytics)
class MoodAnalyticsAdmin(admin.ModelAdmin):
    list_display = ('user', 'mood', 'recorded_at')
    list_filter = ('mood', 'recorded_at')
    search_fields = ('user__username',)
