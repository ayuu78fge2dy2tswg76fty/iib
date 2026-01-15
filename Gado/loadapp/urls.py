from django.urls import path
from . import views

urlpatterns = [
    path('loans/', views.loan_list, name='loan_list'),
    path('loans/create/', views.loan_create, name='loan_create'),
    path('loans/<int:id>/update/', views.loan_update, name='loan_update'),
    path('loans/<int:id>/delete/', views.loan_delete, name='loan_delete'),
    path('loans/<int:id>/api/', views.loan_detail_api, name='api_loan_detail'),
    path('loans/<int:id>/send-reminder/', views.send_reminder, name='loan_send_reminder'),
    
    # Customer URLs
    path('my-loads/', views.my_loads, name='my_loads'),
    path('my-loads/<int:id>/pay/', views.pay_load, name='pay_load'),
]
