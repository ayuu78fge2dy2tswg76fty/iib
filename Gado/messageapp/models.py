from django.db import models
from django.contrib.auth.models import User
from usersapp.models import userka

class Message(models.Model):
    # Sender can be either a User (Customer) or an Admin
    sender_user = models.ForeignKey(userka, on_delete=models.CASCADE, related_name='sent_messages', null=True, blank=True)
    sender_admin = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_admin_messages', null=True, blank=True)
    
    # Receiver can be either a User (Customer) or an Admin
    receiver_user = models.ForeignKey(userka, on_delete=models.CASCADE, related_name='received_messages', null=True, blank=True)
    receiver_admin = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_admin_messages', null=True, blank=True)
    
    message = models.TextField(null=True, blank=True)
    attachment = models.FileField(upload_to='static/message_attachments/', null=True, blank=True)
    is_read = models.BooleanField(default=False)
    is_from_admin = models.BooleanField(default=False)
    is_broadcast = models.BooleanField(default=False)
    
    # Contact Form Fields (For unregistered users)
    is_contact_form = models.BooleanField(default=False)
    contact_name = models.CharField(max_length=255, null=True, blank=True)
    contact_email = models.EmailField(null=True, blank=True)
    contact_phone = models.CharField(max_length=20, null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        sender = "GadoStore" if self.is_from_admin else (self.sender_user.username if self.sender_user else "System")
        return f"From {sender}: {self.message[:20] if self.message else 'Attachment'}..."

    class Meta:
        ordering = ['-created_at']

    @staticmethod
    def has_any_unread_for_admin():
        return Message.objects.filter(is_read=False, is_from_admin=False).exists()
