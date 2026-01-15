from productapp.models import Product

from .models import Notification

def cart_processor(request):
    cart = request.session.get('cart', {})
    cart_count = sum(cart.values())
    
    cart_items = []
    total_cart_price = 0
    
    for product_id, quantity in cart.items():
        try:
            product = Product.objects.get(id=product_id)
            item_total = product.price * quantity
            total_cart_price += item_total
            cart_items.append({
                'product': product,
                'quantity': quantity,
                'total_price': item_total
            })
        except Product.DoesNotExist:
            continue
            
    return {
        'cart_count': cart_count,
        'cart_items': cart_items,
        'total_cart_price': total_cart_price
    }

def notification_processor(request):
    user_id = request.session.get('user_id')
    if user_id:
        notifications = Notification.objects.filter(user_id=user_id, is_read=False)[:5]
        unread_count = Notification.objects.filter(user_id=user_id, is_read=False).count()
        return {
            'notifications': notifications,
            'unread_notifications_count': unread_count
        }
    return {
        'notifications': [],
        'unread_notifications_count': 0
    }
