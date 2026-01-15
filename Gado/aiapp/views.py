from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.models import User
from adminapp.decorators import admin_required
from .models import AIConversation, AIMessage, GeneratedImage
from .ai_service import AIService
import json

@csrf_exempt
@admin_required
def chat_api(request):
    """Handle chat messages with AI"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            message = data.get('message', '').strip()
            conversation_id = data.get('conversation_id')
            
            if not message:
                return JsonResponse({'success': False, 'error': 'Message is empty'})
            
            admin_id = request.session.get('admin_id')
            admin = User.objects.get(id=admin_id)
            
            # Get or create conversation
            if conversation_id:
                conversation = AIConversation.objects.get(id=conversation_id, admin_user=admin)
            else:
                conversation = AIConversation.objects.create(admin_user=admin)
            
            # Save user message
            AIMessage.objects.create(
                conversation=conversation,
                role='user',
                content=message
            )
            
            # Get AI response
            ai_service = AIService()
            response = ai_service.get_response(message, conversation)
            
            # Save AI response
            AIMessage.objects.create(
                conversation=conversation,
                role='assistant',
                content=response
            )
            
            return JsonResponse({
                'success': True,
                'response': response,
                'conversation_id': conversation.id
            })
            
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    
    return JsonResponse({'success': False, 'error': 'Invalid request method'})

@csrf_exempt
@admin_required
def generate_image_api(request):
    """Generate image from prompt"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            prompt = data.get('prompt', '').strip()
            style = data.get('style', 'realistic')
            
            if not prompt:
                return JsonResponse({'success': False, 'error': 'Prompt is empty'})
            
            admin_id = request.session.get('admin_id')
            admin = User.objects.get(id=admin_id)
            
            # Create conversation for this image generation
            conversation = AIConversation.objects.create(admin_user=admin)
            
            # Generate image
            ai_service = AIService()
            image_data = ai_service.generate_image(prompt, style)
            
            # Save to database
            generated_image = GeneratedImage.objects.create(
                conversation=conversation,
                prompt=prompt,
                image_url=image_data.get('url', ''),
                metadata={'style': style}
            )
            
            return JsonResponse({
                'success': True,
                'image_url': image_data.get('url'),
                'image_id': generated_image.id,
                'prompt': prompt
            })
            
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    
    return JsonResponse({'success': False, 'error': 'Invalid request method'})

@csrf_exempt
@admin_required
def improve_prompt_api(request):
    """Improve/enhance image generation prompt"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            prompt = data.get('prompt', '').strip()
            
            if not prompt:
                return JsonResponse({'success': False, 'error': 'Prompt is empty'})
            
            ai_service = AIService()
            improved = ai_service.improve_prompt(prompt)
            
            return JsonResponse({
                'success': True,
                'improved_prompt': improved
            })
            
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    
    return JsonResponse({'success': False, 'error': 'Invalid request method'})

@admin_required
def get_history_api(request):
    """Get conversation history"""
    try:
        admin_id = request.session.get('admin_id')
        admin = User.objects.get(id=admin_id)
        
        conversations = AIConversation.objects.filter(admin_user=admin, is_active=True)[:5]
        
        history = []
        for conv in conversations:
            messages = []
            for msg in conv.messages.all():
                messages.append({
                    'role': msg.role,
                    'content': msg.content,
                    'timestamp': msg.timestamp.strftime('%Y-%m-%d %H:%M:%S')
                })
            
            history.append({
                'id': conv.id,
                'created_at': conv.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                'messages': messages
            })
        
        return JsonResponse({'success': True, 'conversations': history})
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})
