from rest_framework import serializers
from productapp.models import Product
from catogories.models import Category
from ordersapp.models import Order, OrderItem
from usersapp.models import userka

class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'name', 'description']

class ProductSerializer(serializers.ModelSerializer):
    category_name = serializers.ReadOnlyField(source='category.name')
    
    class Meta:
        model = Product
        fields = ['id', 'name', 'image', 'description', 'price', 'quantity', 'category', 'category_name', 'available']

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = userka
        fields = ['id', 'name', 'email', 'phone_number', 'username', 'password', 'address', 'gender', 'profile_picture']
        extra_kwargs = {
            'password': {'write_only': True}
        }

    def validate_email(self, value):
        if userka.objects.filter(email=value).exists():
            raise serializers.ValidationError("emailkan hore aya lo isticmalay")
        return value

    def validate_phone_number(self, value):
        if value and userka.objects.filter(phone_number=value).exists():
            raise serializers.ValidationError("numberkan horay loisticmalay")
        return value

class OrderItemSerializer(serializers.ModelSerializer):
    product_name = serializers.ReadOnlyField(source='product.name')
    
    class Meta:
        model = OrderItem
        fields = ['id', 'product', 'product_name', 'quantity', 'price_at_order']

class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True)
    user_name = serializers.ReadOnlyField(source='user.name')
    
    class Meta:
        model = Order
        fields = [
            'id', 'user', 'user_name', 'phone_number', 'address', 'email', 
            'order_date', 'total_price', 'status', 'payment_method', 'items'
        ]

    def create(self, validated_data):
        items_data = validated_data.pop('items')
        order = Order.objects.create(**validated_data)
        for item_data in items_data:
            OrderItem.objects.create(order=order, **item_data)
        return order
