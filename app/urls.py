from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    
    # Chat URLs
    path('chats/', views.chat_list_view, name='chat_list'),
    path('chat/<str:room_id>/', views.chat_room_view, name='chat_room'),
    path('start-chat/<str:username>/', views.start_chat_view, name='start_chat'),
    
    # Auth URLs
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    
    # Profile URLs
    path('profile/', views.profile_view, name='my_profile'),
    path('profile/<str:username>/', views.profile_view, name='profile'),
    path('update-profile/', views.update_profile_view, name='update_profile'),
    
    # Friend URLs
    path('send-friend-request/<str:username>/', views.send_friend_request_view, name='send_friend_request'),
    path('accept-friend-request/<int:request_id>/', views.accept_friend_request_view, name='accept_friend_request'),
    path('decline-friend-request/<int:request_id>/', views.decline_friend_request_view, name='decline_friend_request'),
    path('friend-requests/', views.pending_friend_requests_view, name='friend_requests'),
    
    # Search
    path('search-users/', views.search_users_view, name='search_users'),
]
