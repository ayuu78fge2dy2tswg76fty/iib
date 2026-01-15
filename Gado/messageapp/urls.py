from django.urls import path
from . import views

urlpatterns = [
    # User-side URLs
    path('inbox/', views.user_inbox, name='user_inbox'),
    path('send-api/', views.send_message_api, name='send_message_api'),
    
    # Admin-side URLs
    path('owner/inbox/', views.admin_inbox, name='admin_inbox'),
    path('owner/reply-api/', views.admin_reply_api, name='admin_reply_api'),
    path('owner/broadcast-api/', views.admin_broadcast_api, name='admin_broadcast_api'),
    path('owner/clear-chat-api/', views.admin_clear_chat_api, name='admin_clear_chat_api'),
    path('api/history/<str:customer_id>/', views.get_message_history_api, name='messages_history_api'),
]
