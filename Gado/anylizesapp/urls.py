from django.urls import path
from . import views

urlpatterns = [
    path('', views.analytics_dashboard, name='analytics_dashboard'),
    path('export/excel/', views.export_analytics_excel, name='export_analytics_excel'),
]
