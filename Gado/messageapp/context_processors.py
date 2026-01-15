from .models import Message
from usersapp.models import userka

def message_processor(request):
    unread_messages_count = 0
    has_admin_unread = False
    
    # Check for Customer
    user_id = request.session.get('user_id')
    if user_id:
        try:
            user = userka.objects.get(id=user_id)
            has_admin_unread = Message.objects.filter(receiver_user=user, is_read=False, is_from_admin=True).exists()
        except userka.DoesNotExist:
            pass
            
    # Check for Admin
    admin_id = request.session.get('admin_id')
    if admin_id:
        has_admin_unread_for_admin = Message.objects.filter(is_read=False, is_from_admin=False).exists()
    else:
        has_admin_unread_for_admin = False
        
    return {
        'has_unread_messages': has_admin_unread,
        'has_any_customer_messages': has_admin_unread_for_admin,
    }
