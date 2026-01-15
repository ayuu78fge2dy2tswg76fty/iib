from django.urls import path
from . import views

urlpatterns = [
    path('', views.expense_list, name='expense_list'),
    path('add/', views.expense_add, name='expense_add'),
    path('edit/<int:id>/', views.expense_edit, name='expense_edit'),
    path('delete/<int:id>/', views.expense_delete, name='expense_delete'),
    path('export/excel/', views.export_expenses_excel, name='export_expenses_excel'),
]
