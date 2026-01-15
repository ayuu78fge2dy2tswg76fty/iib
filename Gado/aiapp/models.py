from django.db import models
from django.contrib.auth.models import User
from usersapp.models import userka

class AIConversation(models.Model):
    """Store AI conversation sessions"""
    admin_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='ai_conversations', null=True, blank=True)
    customer_user = models.ForeignKey(userka, on_delete=models.CASCADE, related_name='ai_conversations', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['-updated_at']
        
    def __str__(self):
        user = self.admin_user or self.customer_user
        return f"Conversation {self.id} - {user.username if user else 'Unknown'}"

class AIMessage(models.Model):
    """Individual messages in a conversation"""
    ROLE_CHOICES = [
        ('user', 'User'),
        ('assistant', 'Assistant'),
        ('system', 'System'),
    ]
    
    conversation = models.ForeignKey(AIConversation, on_delete=models.CASCADE, related_name='messages')
    role = models.CharField(max_length=10, choices=ROLE_CHOICES)
    content = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)
    metadata = models.JSONField(default=dict, blank=True)  # For images, sources, etc.
    
    class Meta:
        ordering = ['timestamp']
        
    def __str__(self):
        return f"{self.role}: {self.content[:50]}"

class GeneratedImage(models.Model):
    """Track AI-generated images"""
    conversation = models.ForeignKey(AIConversation, on_delete=models.CASCADE, related_name='images', null=True, blank=True)
    prompt = models.TextField()
    image_url = models.URLField(max_length=500, blank=True)
    image_file = models.ImageField(upload_to='ai_generated/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    saved_to_product = models.BooleanField(default=False)
    
    class Meta:
        ordering = ['-created_at']
        
    def __str__(self):
        return f"Image: {self.prompt[:50]}"
