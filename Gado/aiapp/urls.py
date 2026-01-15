from django.urls import path
from . import views

urlpatterns = [
    path('chat/', views.chat_api, name='ai_chat'),
    path('generate-image/', views.generate_image_api, name='ai_generate_image'),
    path('improve-prompt/', views.improve_prompt_api, name='ai_improve_prompt'),
    path('history/', views.get_history_api, name='ai_history'),
]
