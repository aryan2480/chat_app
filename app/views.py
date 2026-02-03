from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.models import User
from django.views.decorators.csrf import csrf_exempt
from django.db.models import Q, Max
from django.utils import timezone
import json
import uuid

from .models import UserProfile, ChatRoom, Message, FriendRequest, Friendship, MoodAnalytics


def get_mood_emoji(mood):
    """Return emoji for mood"""
    emojis = {
        'happy': '😄',
        'sad': '😔',
        'angry': '😡',
        'chill': '😌',
    }
    return emojis.get(mood, '😌')


def index(request):
    """Landing page with mood selection"""
    return render(request, 'app/index.html')

@login_required
def chat_list_view(request):
    """List all chat rooms and pending friend requests for the user"""
    # 1. Update user online status
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    profile.is_online = True
    profile.save()
    
    # 2. Get pending friend requests for User2 to see
    # This matches the 'requests' variable in your chat_list.html
    pending_requests = FriendRequest.objects.filter(
        to_user=request.user,
        status='pending'
    ).select_related('from_user', 'from_user__profile')
    
    # 3. Get all chat rooms for this user
    chat_rooms = request.user.chat_rooms.all().order_by('-updated_at')
    
    # 4. Annotate with last message info
    rooms_with_info = []
    for room in chat_rooms:
        last_message = room.messages.last()
        unread_count = room.messages.filter(is_read=False).exclude(sender=request.user).count()
        other_user = room.get_other_participant(request.user)
        
        rooms_with_info.append({
            'room': room,
            'last_message': last_message,
            'unread_count': unread_count,
            'other_user': other_user,
            'other_user_online': other_user.profile.is_online if hasattr(other_user, 'profile') else False,
        })
    
    # Ensure the context keys 'rooms_with_info' and 'requests' match your HTML
    return render(request, 'app/chat_list.html', {
        'rooms_with_info': rooms_with_info, 
        'requests': pending_requests
    })


@login_required
def chat_room_view(request, room_id):
    """Display chat room with WebSocket support"""
    room = get_object_or_404(ChatRoom, room_id=room_id)
    
    # Verify user has access
    if request.user not in room.participants.all():
        return redirect('chat_list')

    # Get other user
    other_user = room.get_other_participant(request.user)
    
    # Mark messages as read
    room.messages.filter(sender=other_user, is_read=False).update(is_read=True)
    
    # Get all messages
    messages = room.messages.all().order_by('created_at')
    
    # Update user online status
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    profile.is_online = True
    profile.save()
    
    context = {
        'room': room,
        'room_id': room_id,
        'other_user': other_user,
        'messages': messages,
    }
    
    return render(request, 'app/chat_room_websocket.html', context)


@login_required
def start_chat_view(request, username):
    """Start or get existing chat room with a user"""
    try:
        other_user = User.objects.get(username=username)
    except User.DoesNotExist:
        return redirect('chat_list')
    
    if other_user == request.user:
        return redirect('chat_list')
    
    # 1. Look for an existing room that has BOTH users as participants
    room = ChatRoom.objects.filter(participants=request.user).filter(participants=other_user).first()
    
    # 2. If no room exists, create a new one
    if not room:
        room = ChatRoom.objects.create(
            room_id=str(uuid.uuid4()),
        )
        # Add both users to the participants Many-to-Many field
        room.participants.add(request.user, other_user)
    
    return redirect('chat_room', room_id=room.room_id)


def register_view(request):
    if request.method == 'POST':
        # 1. Get ALL fields from the form
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '').strip()
        confirm_password = request.POST.get('confirm_password', '').strip()
        emoji = request.POST.get('emoji', '😊') # Get selected emoji
        bio = request.POST.get('bio', '').strip() # Get bio
        
        # 2. Validation
        if not all([username, email, password, confirm_password]):
            return render(request, 'app/register.html', {'error': 'All fields are required'})
        
        if password != confirm_password:
            return render(request, 'app/register.html', {'error': 'Passwords do not match'})
        
        if User.objects.filter(username=username).exists():
            return render(request, 'app/register.html', {'error': 'Username already taken'})
        
        # 3. Create User AND Profile
        user = User.objects.create_user(username=username, email=email, password=password)
        profile = UserProfile.objects.create(user=user, emoji=emoji, bio=bio) # Save custom data
        
        login(request, user)
        return redirect('chat_list')
    
    return render(request, 'app/register.html')


def login_view(request):
    """User login"""
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '').strip()
        
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return redirect('chat_list')
        else:
            return render(request, 'app/login.html', {'error': 'Invalid username or password'})
    
    return render(request, 'app/login.html')


@login_required
def logout_view(request):
    """User logout"""
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    profile.is_online = False
    profile.save()
    
    logout(request)
    return redirect('index')


@login_required
def profile_view(request, username=None):
    """View user profile"""
    if username is None:
        user = request.user
    else:
        user = get_object_or_404(User, username=username)
    
    profile = UserProfile.objects.get_or_create(user=user)[0]
    
    # Check friendship status
    friendship = None
    friend_request = None
    
    if user != request.user:
        friendship = Friendship.objects.filter(
            (Q(user1=request.user) & Q(user2=user)) |
            (Q(user1=user) & Q(user2=request.user))
        ).first()
        
        friend_request = FriendRequest.objects.filter(
            from_user=request.user,
            to_user=user,
            status='pending'
        ).first()
    
    context = {
        'profile_user': user,
        'profile': profile,
        'is_own_profile': user == request.user,
        'friendship': friendship,
        'friend_request': friend_request,
    }
    
    return render(request, 'app/profile.html', context)


@login_required
@require_http_methods(["POST"])
def send_friend_request_view(request, username):
    """Send a friend request"""
    to_user = get_object_or_404(User, username=username)
    
    if to_user == request.user:
        return JsonResponse({'error': 'Cannot send request to yourself'}, status=400)
    
    # Check if already friends
    friendship = Friendship.objects.filter(
        (Q(user1=request.user) & Q(user2=to_user)) |
        (Q(user1=to_user) & Q(user2=request.user))
    ).exists()
    
    if friendship:
        return JsonResponse({'error': 'Already friends'}, status=400)
    
    # Check if request already exists
    existing_request = FriendRequest.objects.filter(
        from_user=request.user,
        to_user=to_user,
        status='pending'
    ).exists()
    
    if existing_request:
        return JsonResponse({'error': 'Request already sent'}, status=400)
    
    FriendRequest.objects.create(
        from_user=request.user,
        to_user=to_user,
        status='pending'
    )
    
    return JsonResponse({'success': True})


@login_required
@require_http_methods(["POST"])
def accept_friend_request_view(request, request_id):
    """Accept a friend request"""
    friend_request = get_object_or_404(FriendRequest, id=request_id, to_user=request.user)
    
    if friend_request.status != 'pending':
        return JsonResponse({'error': 'Invalid request'}, status=400)
    
    friend_request.status = 'accepted'
    friend_request.save()
    
    Friendship.objects.create(
        user1=friend_request.from_user,
        user2=friend_request.to_user
    )
    
    return JsonResponse({'success': True})


@login_required
@require_http_methods(["POST"])
def decline_friend_request_view(request, request_id):
    """Decline a friend request"""
    friend_request = get_object_or_404(FriendRequest, id=request_id, to_user=request.user)
    
    if friend_request.status != 'pending':
        return JsonResponse({'error': 'Invalid request'}, status=400)
    
    friend_request.status = 'declined'
    friend_request.save()
    
    return JsonResponse({'success': True})


@login_required
def pending_friend_requests_view(request):
    """Get pending friend requests"""
    requests = FriendRequest.objects.filter(
        to_user=request.user,
        status='pending'
    ).select_related('from_user')
    
    return render(request, 'app/friend_requests.html', {'requests': requests})


@login_required
@require_http_methods(["POST"])
def update_profile_view(request):
    """Update user profile"""
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    
    bio = request.POST.get('bio', '').strip()
    emoji = request.POST.get('emoji', '😌').strip()
    
    if len(bio) > 500:
        return JsonResponse({'error': 'Bio too long'}, status=400)
    
    profile.bio = bio
    profile.emoji = emoji
    profile.save()
    
    return JsonResponse({'success': True})


@login_required
def search_users_view(request):
    """Search for users"""
    query = request.GET.get('q', '').strip()
    
    if len(query) < 2:
        return JsonResponse({'results': []})
    
    users = User.objects.filter(
        Q(username__icontains=query) |
        Q(first_name__icontains=query) |
        Q(last_name__icontains=query)
    ).exclude(id=request.user.id)[:10]
    
    results = []
    for user in users:
        profile = UserProfile.objects.get_or_create(user=user)[0]
        
        # Check friendship status
        friendship = Friendship.objects.filter(
            (Q(user1=request.user) & Q(user2=user)) |
            (Q(user1=user) & Q(user2=request.user))
        ).exists()
        
        results.append({
            'id': user.id,
            'username': user.username,
            'name': user.get_full_name() or user.username,
            'emoji': profile.emoji,
            'bio': profile.bio,
            'is_friend': friendship,
        })
    
    return JsonResponse({'results': results})
