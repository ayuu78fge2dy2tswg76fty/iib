from django.urls import path
from .views import (
    ProductListView, CategoryListView, ProductDetailView,
    OrderCreateView, OrderListView, RegisterView, LoginView,
    UserStatsView, UserProfileUpdateView, ForgotPasswordAPIView,
    VerifyOTPAPIView, ResetPasswordAPIView
)

urlpatterns = [
    path('products/', ProductListView.as_view(), name='api-product-list'),
    path('categories/', CategoryListView.as_view(), name='api-category-list'),
    path('products/<int:pk>/', ProductDetailView.as_view(), name='api-product-detail'),
    path('orders/', OrderListView.as_view(), name='api-order-list'),
    path('orders/create/', OrderCreateView.as_view(), name='api-order-create'),
    path('register/', RegisterView.as_view(), name='api-register'),
    path('login/', LoginView.as_view(), name='api-login'),
    path('user-stats/<int:user_id>/', UserStatsView.as_view(), name='api-user-stats'),
    path('profile-update/<int:pk>/', UserProfileUpdateView.as_view(), name='api-profile-update'),
    path('forgot-password/', ForgotPasswordAPIView.as_view(), name='api-forgot-password'),
    path('verify-otp/', VerifyOTPAPIView.as_view(), name='api-verify-otp'),
    path('reset-password/', ResetPasswordAPIView.as_view(), name='api-reset-password'),
]
