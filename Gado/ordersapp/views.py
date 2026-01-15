from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import JsonResponse

# Create your views here.

from .models import Order, OrderItem, Notification
from productapp.models import Product
from usersapp.models import userka

def order_v(request):
    user_id = request.session.get('user_id')
    if not user_id:
        return redirect('user_login')
    orders = Order.objects.filter(user_id=user_id)[:4]
    return render(request, 'ordersapp/orders.html', {'orders': orders})

def add_to_cart(request, product_id):
    cart = request.session.get('cart', {})
    cart[str(product_id)] = cart.get(str(product_id), 0) + 1
    request.session['cart'] = cart
    messages.success(request, "Item added to cart!")
    return redirect('product_list')

def cart_v(request):
    user_id = request.session.get('user_id')
    if not user_id:
        return redirect('user_login')
    return render(request, 'ordersapp/cart.html')

def remove_from_cart(request, product_id):
    cart = request.session.get('cart', {})
    if str(product_id) in cart:
        del cart[str(product_id)]
        request.session['cart'] = cart
    return redirect('cart_v')

def clear_cart(request):
    request.session['cart'] = {}
    return redirect('cart_v')

def checkout_v(request):
    user_id = request.session.get('user_id')
    if not user_id:
        return redirect('user_login')
        
    user = get_object_or_404(userka, id=user_id)
    cart = request.session.get('cart', {})
    
    if not cart:
        messages.warning(request, "Your cart is empty.")
        return redirect('product_list')

    if request.method == 'POST':
        phone = request.POST.get('phone')
        address = request.POST.get('address')
        
        payment_method = request.POST.get('payment_method', 'cash')
        
        total_price = 0
        for product_id, quantity in cart.items():
            product = get_object_or_404(Product, id=product_id)
            total_price += product.price * int(quantity)

        # Loan Permission Check
        if payment_method == 'loan' and not user.allow_load:
            messages.error(request, "laguma ogala inad dayn qadato")
            return redirect('checkout_v')

        # SifaloPay Processing
        if payment_method in ['edahab', 'sahal']:
            from .sifalo_service import SifaloPayClient
            # Use a temporary order ID or timestamp for the API since valid Order ID doesn't exist yet
            # Alternatively, create Order first with 'pending' status then process. 
            # Better approach: Create Order as Pending -> Process Payment -> Update Actions
            
            # Let's keep the flow simple: Create Order first (Pending)
            # If payment fails, we can delete it or mark as Failed (but requirements say simple flow)
            pass 

        order = Order.objects.create(
            user=user,
            phone_number=phone,
            address=address,
            email=user.email,
            payment_method=payment_method,
            card_number=request.POST.get('card_number') if payment_method == 'card' else None,
            card_expiry=request.POST.get('card_expiry') if payment_method == 'card' else None,
            card_cvv=request.POST.get('card_cvv') if payment_method == 'card' else None,
            total_price=total_price # Save total immediately
        )
        
        for product_id, quantity in cart.items():
            product = get_object_or_404(Product, id=product_id)
            # total_price calculated above
            OrderItem.objects.create(
                order=order,
                product=product,
                quantity=quantity,
                price_at_order=product.price
            )
            
        # Process Payment After Order Creation (to have Order ID)
        order.save()
            
        request.session['cart'] = {}
        messages.success(request, "Your order has been placed successfully!")
        return redirect('order_v')
        
    return render(request, 'ordersapp/checkout.html', {'user': user})

def order_detail_json_v(request, order_id):
    user_id = request.session.get('user_id')
    if not user_id:
        return JsonResponse({'error': 'Unauthorized'}, status=401)
        
    order = get_object_or_404(Order, id=order_id, user_id=user_id)
    items = []
    for item in order.items.all():
        items.append({
            'product_name': item.product.name,
            'quantity': item.quantity,
            'price': float(item.price_at_order),
            'total': float(item.get_total_price()),
            'image_url': item.product.image.url if item.product.image else None
        })
        
    data = {
        'id': order.id,
        'items': items,
        'total_price': float(order.total_price),
        'status': order.status,
        'status_display': order.get_status_display(),
        'order_date': order.order_date.strftime("%d %b, %Y"),
        'address': order.address,
        'phone': order.phone_number,
        'is_starred': order.is_starred,
        'payment_method': order.payment_method,
        'payment_method_display': order.get_payment_method_display()
    }
    return JsonResponse(data)

def check_orders_status_v(request):
    user_id = request.session.get('user_id')
    if not user_id:
        return JsonResponse({'error': 'Unauthorized'}, status=401)
        
    orders = Order.objects.filter(user_id=user_id).values('id', 'status')
    status_map = dict(Order.STATUS_CHOICES)
    
    order_data = []
    for o in orders:
        order_data.append({
            'id': o['id'],
            'status': o['status'],
            'status_display': status_map.get(o['status'], o['status'])
        })
        
    return JsonResponse({'orders': order_data})

def toggle_star_v(request, order_id):
    user_id = request.session.get('user_id')
    if not user_id:
        return JsonResponse({'error': 'Unauthorized'}, status=401)
        
    order = get_object_or_404(Order, id=order_id, user_id=user_id)
    order.is_starred = not order.is_starred
    order.save()
    
    return JsonResponse({
        'success': True, 
        'is_starred': order.is_starred
    })

def mark_notification_read_v(request, note_id):
    user_id = request.session.get('user_id')
    if not user_id:
        return JsonResponse({'success': False}, status=401)
    
    note = get_object_or_404(Notification, id=note_id, user_id=user_id)
    note.is_read = True
    note.save()
    return JsonResponse({'success': True})

def mark_all_notifications_read_v(request):
    user_id = request.session.get('user_id')
    if not user_id:
        return JsonResponse({'success': False}, status=401)
    
    Notification.objects.filter(user_id=user_id, is_read=False).update(is_read=True)
    return JsonResponse({'success': True})

def delete_notification_v(request, note_id):
    user_id = request.session.get('user_id')
    if not user_id:
        return JsonResponse({'success': False}, status=401)
    
    note = get_object_or_404(Notification, id=note_id, user_id=user_id)
    note.delete()
    return JsonResponse({'success': True})

def delete_all_notifications_v(request):
    user_id = request.session.get('user_id')
    if not user_id:
        return JsonResponse({'success': False}, status=401)
    
    Notification.objects.filter(user_id=user_id).delete()
    return JsonResponse({'success': True})

def advanced_notifications_v(request):
    user_id = request.session.get('user_id')
    if not user_id:
        return redirect('user_login')
    
    user = get_object_or_404(userka, id=user_id)
    all_notifications = Notification.objects.filter(user=user).order_by('-created_at')
    
    return render(request, 'ordersapp/notifications.html', {
        'user': user,
        'notifications': all_notifications
    })

def reorder_api(request, order_id):
    user_id = request.session.get('user_id')
    if not user_id:
        return JsonResponse({'success': False, 'message': 'Unauthorized'}, status=401)
        
    old_order = get_object_or_404(Order, id=order_id, user_id=user_id)
    
    # Create new order with basic details from old order
    new_order = Order.objects.create(
        user=old_order.user,
        phone_number=old_order.phone_number,
        address=old_order.address,
        email=old_order.email,
        payment_method=old_order.payment_method, 
        total_price=0 # Will calc below
    )
    
    current_total = 0
    
    for item in old_order.items.all():
         # Use current product price
         price = item.product.price
         OrderItem.objects.create(
             order=new_order,
             product=item.product,
             quantity=item.quantity,
             price_at_order=price
         )
         current_total += price * item.quantity
    
    new_order.total_price = current_total
    new_order.save()
    
    Notification.objects.create(
        user=new_order.user,
        order=new_order,
        message=f"Reorder successful! Order #{new_order.id} has been placed.",
        category='success'
    )
    
    messages.success(request, "Reorder successful!")
    return JsonResponse({'success': True, 'new_order_id': new_order.id})

