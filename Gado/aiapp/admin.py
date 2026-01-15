from django.contrib import admin
from .models import AIConversation, AIMessage, GeneratedImage

@admin.register(AIConversation)
class AIConversationAdmin(admin.ModelAdmin):
    list_display = ['id', 'get_user', 'created_at', 'updated_at', 'is_active']
    list_filter = ['is_active', 'created_at']
    search_fields = ['admin_user__username', 'customer_user__username']
    
    def get_user(self, obj):
        return obj.admin_user or obj.customer_user
    get_user.short_description = 'User'

@admin.register(AIMessage)
class AIMessageAdmin(admin.ModelAdmin):
    list_display = ['id', 'conversation', 'role', 'timestamp', 'content_preview']
    list_filter = ['role', 'timestamp']
    search_fields = ['content']
    
    def content_preview(self, obj):
        return obj.content[:100] + '...' if len(obj.content) > 100 else obj.content
    content_preview.short_description = 'Content'

@admin.register(GeneratedImage)
class GeneratedImageAdmin(admin.ModelAdmin):
    list_display = ['id', 'prompt_preview', 'created_at', 'saved_to_product']
    list_filter = ['saved_to_product', 'created_at']
    search_fields = ['prompt']
    
    def prompt_preview(self, obj):
        return obj.prompt[:80] + '...' if len(obj.prompt) > 80 else obj.prompt
    prompt_preview.short_description = 'Prompt'
