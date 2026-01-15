from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from django.db.models import Sum
from productapp.models import Product
from catogories.models import Category
from ordersapp.models import Order, OrderItem
from usersapp.models import userka
from .serializers import (
    ProductSerializer, CategorySerializer, 
    UserSerializer, OrderSerializer
)

class ProductListView(generics.ListAPIView):
    # Only show available products with stock > 0 to customers
    queryset = Product.objects.filter(available=True, quantity__gt=0)
    serializer_class = ProductSerializer
    permission_classes = [permissions.AllowAny]

class CategoryListView(generics.ListAPIView):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [permissions.AllowAny]

class ProductDetailView(generics.RetrieveAPIView):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    permission_classes = [permissions.AllowAny]

class OrderCreateView(generics.CreateAPIView):
    queryset = Order.objects.all()
    serializer_class = OrderSerializer
    permission_classes = [permissions.AllowAny] # In production, change to IsAuthenticated

    def perform_create(self, serializer):
        # Additional logic if needed (e.g., calculating total price)
        serializer.save()

class OrderListView(generics.ListAPIView):
    serializer_class = OrderSerializer
    permission_classes = [permissions.AllowAny] # In production, filter by user

    def get_queryset(self):
        user_id = self.request.query_params.get('user_id')
        if user_id:
            return Order.objects.filter(user_id=user_id)
        return Order.objects.none()

class RegisterView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = UserSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response({'errors': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

class LoginView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        username = request.data.get('username')
        password = request.data.get('password')
        try:
            user = userka.objects.get(username=username, password=password)
            serializer = UserSerializer(user)
            return Response(serializer.data)
        except userka.DoesNotExist:
            return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)

class UserStatsView(APIView):
    permission_classes = [permissions.AllowAny] # In production, use IsAuthenticated

    def get(self, request, user_id):
        try:
            user = userka.objects.get(pk=user_id)
            user_orders = Order.objects.filter(user=user)
            active_orders_count = user_orders.filter(status__in=['pending', 'shipped']).count()
            total_spent = user_orders.aggregate(Sum('total_price'))['total_price__sum'] or 0
            total_items_bought = OrderItem.objects.filter(order__user=user).aggregate(Sum('quantity'))['quantity__sum'] or 0
            
            return Response({
                'active_orders': active_orders_count,
                'total_spent': total_spent,
                'items_bought': total_items_bought
            })
        except userka.DoesNotExist:
            return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)

class UserProfileUpdateView(generics.UpdateAPIView):
    queryset = userka.objects.all()
    serializer_class = UserSerializer
    permission_classes = [permissions.AllowAny]

class ForgotPasswordAPIView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        from usersapp.utils import create_otp_for_user, send_otp_email
        from django.db.models import Q
        identifier = request.data.get('email')
        try:
            user = userka.objects.filter(Q(email=identifier) | Q(phone_number=identifier)).first()
            if user:
                otp_code = create_otp_for_user(user)
                if user.email:
                    send_otp_email(user, otp_code)
                return Response({'message': 'OTP sent successfully'})
            return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class VerifyOTPAPIView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        from django.utils import timezone
        from usersapp.models import PasswordResetOTP
        from django.db.models import Q
        identifier = request.data.get('email')
        otp_input = request.data.get('otp')
        user = userka.objects.filter(Q(email=identifier) | Q(phone_number=identifier)).first()
        if user:
            otp_record = PasswordResetOTP.objects.filter(
                user=user, is_used=False, expires_at__gt=timezone.now()
            ).order_by('-created_at').first()
            if otp_record and otp_record.otp_code == otp_input:
                return Response({'message': 'OTP verified'})
        return Response({'error': 'Invalid or expired OTP'}, status=status.HTTP_400_BAD_REQUEST)

class ResetPasswordAPIView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        from django.utils import timezone
        from usersapp.models import PasswordResetOTP
        from django.db.models import Q
        identifier = request.data.get('email')
        otp_input = request.data.get('otp')
        new_password = request.data.get('new_password')
        user = userka.objects.filter(Q(email=identifier) | Q(phone_number=identifier)).first()
        if user:
            otp_record = PasswordResetOTP.objects.filter(
                user=user, is_used=False, expires_at__gt=timezone.now()
            ).order_by('-created_at').first()
            if otp_record and otp_record.otp_code == otp_input:
                otp_record.is_used = True
                otp_record.save()
                user.password = new_password
                user.save()
                return Response({'message': 'Password reset successfully'})
        return Response({'error': 'Invalid session or OTP'}, status=status.HTTP_400_BAD_REQUEST)
