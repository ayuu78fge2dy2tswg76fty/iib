from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.contrib import messages
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from .decorators import admin_required, permission_required, super_admin_required
from usersapp.models import userka
from productapp.models import Product
from ordersapp.models import Order
from django.db.models import Count, Sum, F, Q
from django.utils import timezone
from datetime import timedelta
from django.views.decorators.csrf import csrf_exempt
import random
from django.core.mail import send_mail
from django.conf import settings
from .models import AuditLog, AdminActionOTP

def admin_login(request):
    # This view is now largely redundant due to coreapp gateway, 
    # but keeping it for direct access if needed.
    if request.session.get('admin_id'):
        return redirect('admin_dashboard')
        
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        if user is not None and user.is_staff:
            request.session['admin_id'] = user.id
            request.session['admin_name'] = user.get_full_name() or user.username
            # messages.success(request, f"Welcome, {request.session['admin_name']}!")
            return redirect('admin_dashboard')
        else:
            messages.error(request, "Invalid admin credentials.")
            
    return render(request, 'adminapp/login.html')

def admin_logout(request):
    if 'admin_id' in request.session:
        del request.session['admin_id']
    if 'admin_name' in request.session:
        del request.session['admin_name']
    # messages.success(request, "Logged out successfully.")
    return redirect('user_login')


@admin_required
def admin_dashboard(request):
    admin = get_object_or_404(User, id=request.session['admin_id'])
    
    # Dashboard Statistics
    stats = {
        'total_users': userka.objects.count(),
        'total_products': Product.objects.count(),
        'total_orders': Order.objects.count(),
        'pending_orders': Order.objects.filter(status='pending').count(),
        'delivered_orders': Order.objects.filter(status='delivered').count(),
    }
    
    # Recent Orders
    recent_orders = Order.objects.all().order_by('-order_date')[:5]
    
    context = {
        'admin': admin,
        'stats': stats,
        'recent_orders': recent_orders,
    }
    return render(request, 'adminapp/dashboard.html', context)

# Category Management
@permission_required('can_manage_products')
def category_list(request):
    from catogories.models import Category
    admin = User.objects.get(id=request.session['admin_id'])
    query = request.GET.get('q', '')
    categories = Category.objects.all().order_by('-created_at')
    
    if query:
        categories = categories.filter(name__icontains=query)

    return render(request, 'adminapp/categories/list.html', {
        'categories': categories,
        'query': query,
        'admin': admin
    })

@permission_required('can_manage_products')
def category_add(request):
    from catogories.models import Category
    admin = get_object_or_404(User, id=request.session['admin_id'])
    if request.method == 'POST':
        name = request.POST.get('name')
        description = request.POST.get('description')
        Category.objects.create(name=name, description=description)
        messages.success(request, "Category created successfully.")
        return redirect('admin_category_list')
    return render(request, 'adminapp/categories/form.html', {'category': None, 'title': 'Add Category', 'admin': admin})

@permission_required('can_manage_products')
def category_edit(request, id):
    from catogories.models import Category
    admin = get_object_or_404(User, id=request.session['admin_id'])
    category = get_object_or_404(Category, id=id)
    if request.method == 'POST':
        category.name = request.POST.get('name')
        category.description = request.POST.get('description')
        category.save()
        messages.success(request, "Category updated successfully.")
        return redirect('admin_category_list')
    return render(request, 'adminapp/categories/form.html', {'category': category, 'title': 'Edit Category', 'admin': admin})

@permission_required('can_manage_products')
def category_delete(request, id):
    from catogories.models import Category
    # Security check
    admin = get_object_or_404(User, id=request.session['admin_id'])
    if not admin.is_superuser:
        messages.error(request, "Only Super Admins have access to delete.")
        return redirect('admin_category_list')
        
    category = get_object_or_404(Category, id=id)
    category.delete()
    messages.success(request, "Category deleted successfully.")
    return redirect('admin_category_list')

# Product Management
@permission_required('can_manage_products')
def product_list(request):
    from productapp.models import Product
    from django.db.models import Sum, Value
    from django.db.models.functions import Coalesce

    admin = User.objects.get(id=request.session['admin_id'])
    query = request.GET.get('q', '')
    
    # Authenticate sold count (Sum of quantities in OrderItem)
    # The error message indicated 'orderitem' is the correct related name
    products = Product.objects.annotate(
        total_sold=Coalesce(Sum('orderitem__quantity'), Value(0))
    ).order_by('-created_at')
    
    if query:
        products = products.filter(name__icontains=query) | products.filter(description__icontains=query)

    return render(request, 'adminapp/products/list.html', {
        'products': products,
        'query': query,
        'admin': admin
    })

@permission_required('can_manage_products')
def product_add(request):
    from productapp.models import Product
    from catogories.models import Category
    categories = Category.objects.all()
    if request.method == 'POST':
        name = request.POST.get('name')
        price = request.POST.get('price')
        quantity = request.POST.get('quantity')
        description = request.POST.get('description')
        category_id = request.POST.get('category')
        image = request.FILES.get('image')
        original_price = request.POST.get('original_price')
        discount = request.POST.get('discount')
        available = request.POST.get('available') == 'on'
        
        category = get_object_or_404(Category, id=category_id)
        
        Product.objects.create(
            name=name, price=price, quantity=quantity,
            original_price=original_price, discount=discount,
            description=description, category=category,
            image=image, available=available
        )
        messages.success(request, "Product added successfully.")
        return redirect('admin_product_list')
        
    admin = get_object_or_404(User, id=request.session['admin_id'])
    return render(request, 'adminapp/products/form.html', {'product': None, 'categories': categories, 'title': 'Add Product', 'admin': admin})

@permission_required('can_manage_products')
def product_edit(request, id):
    from productapp.models import Product
    from catogories.models import Category
    product = get_object_or_404(Product, id=id)
    categories = Category.objects.all()
    
    if request.method == 'POST':
        product.name = request.POST.get('name')
        product.price = request.POST.get('price')
        product.quantity = request.POST.get('quantity')
        product.description = request.POST.get('description')
        product.original_price = request.POST.get('original_price')
        product.discount = request.POST.get('discount')
        product.available = request.POST.get('available') == 'on'
        
        category_id = request.POST.get('category')
        product.category = get_object_or_404(Category, id=category_id)
        
        if 'image' in request.FILES:
            product.image = request.FILES['image']
            
        product.save()
        messages.success(request, "Product updated successfully.")
        return redirect('admin_product_list')
    
    admin = get_object_or_404(User, id=request.session['admin_id'])
    return render(request, 'adminapp/products/form.html', {'product': product, 'categories': categories, 'title': 'Edit Product', 'admin': admin})

@permission_required('can_manage_products')
def product_delete(request, id):
    from productapp.models import Product
    # Security check
    admin = get_object_or_404(User, id=request.session['admin_id'])
    if not admin.is_superuser:
        messages.error(request, "Only Super Admins have access to delete.")
        return redirect('admin_product_list')

    product = get_object_or_404(Product, id=id)
    product.delete()
    messages.success(request, "Product deleted successfully.")
    return redirect('admin_product_list')

# Order Management
@permission_required('can_manage_orders')
def order_list(request):
    from ordersapp.models import Order
    admin = User.objects.get(id=request.session['admin_id'])
    status_filter = request.GET.get('status')
    query = request.GET.get('q', '')
    
    # Prefetch items and product to avoid N+1 queries when showing images
    orders = Order.objects.all().prefetch_related('items__product').order_by('-order_date')
    
    if status_filter:
        orders = orders.filter(status=status_filter)
        
    if query:
        # Search by order ID, username, customer name, or phone
        if query.isdigit():
             orders = orders.filter(id=query) | orders.filter(phone_number__icontains=query)
        else:
             orders = orders.filter(user__username__icontains=query) | orders.filter(user__name__icontains=query) | orders.filter(phone_number__icontains=query)

    # Annotate/Attach first item image for the list view
    # We do this in python to keep it simple, or we could use Subquery but that's complex for images.
    # Since we paginated usually (but here we don't yet), iterating over all might be heavy if thousands.
    # For now, let's just rely on the template accessing 'order.items.first.product.image.url' safely.
    # The prefetch_related above optimizes the db hits.
        
    # Apply Masking for non-superusers
    if not admin.is_superuser:
        for o in orders:
            if o.user:
                o.user.username = mask_personal_info(o.user.username)
            o.email = mask_personal_info(o.email, is_email=True)

    return render(request, 'adminapp/orders/list.html', {
        'orders': orders, 
        'current_status': status_filter,
        'query': query,
        'admin': admin
    })

@permission_required('can_manage_orders')
def order_status_update(request, id, status):
    from django.core.mail import send_mail
    from django.conf import settings
    order = get_object_or_404(Order, id=id)
    
    valid_statuses = ['pending', 'shipped', 'delivered', 'canceled']
    if status in valid_statuses:
        # Trigger stock reduction if status is 'shipped' and not previously deducted
        # (Note: Stock logic was consolidated/fixed earlier, ensuring here we trigger email)
        
        if status == 'shipped':
            # 1. Stock Deduction Logic (if needed explicitly here or relying on model method call previously discussed)
            # Retaining previous logic if present, or just adding email. Assuming previous logic was removed by user edit, re-adding minimal safety check if needed, but focusing on email.
            
            # 2. Email Notification
            if order.email:
                subject = f"Your Order #{order.id} has been Shipped! - Gado Store"
                
                # Prepare email with inline images using Content-ID (CID)
                # This ensures images are visible even on localhost/offline
                from django.core.mail import EmailMultiAlternatives
                from email.mime.image import MIMEImage
                import os
                
                email_from = settings.EMAIL_HOST_USER
                recipient_list = [order.email]
                
                # 1. Build Items HTML with CID references
                items_html = ""
                images_to_attach = []
                
                for i, item in enumerate(order.items.all()):
                    # Generate unique CID for each image
                    img_cid = f"product_img_{item.id}"
                    img_src = "https://via.placeholder.com/80?text=Gado+Store" # Fallback
                    
                    # Check if image exists locally to attach
                    if item.product.image and hasattr(item.product.image, 'path'):
                        try:
                            # Verify file exists
                            if os.path.exists(item.product.image.path):
                                img_src = f"cid:{img_cid}"
                                images_to_attach.append({
                                    'cid': img_cid,
                                    'path': item.product.image.path,
                                    'name': os.path.basename(item.product.image.path)
                                })
                        except:
                            # Fallback to URL if path access fails (e.g. S3 storage)
                            if hasattr(item.product.image, 'url'):
                                img_src = item.product.image.url
                    
                    items_html += f"""
                    <tr>
                        <td style="padding: 15px 0; border-bottom: 1px solid #f1f5f9; width: 60px;">
                            <img src="{img_src}" alt="{item.product.name}" style="width: 60px; height: 60px; object-fit: cover; border-radius: 8px; border: 1px solid #e2e8f0; display: block;">
                        </td>
                        <td style="padding: 15px 0 15px 15px; border-bottom: 1px solid #f1f5f9;">
                            <h4 style="margin: 0; color: #1e293b; font-size: 14px; font-weight: 600;">{item.product.name}</h4>
                            <p style="margin: 4px 0 0; color: #64748b; font-size: 13px;">Qty: {item.quantity} &times; ${item.price_at_order}</p>
                        </td>
                        <td style="padding: 15px 0; border-bottom: 1px solid #f1f5f9; text-align: right;">
                            <strong style="color: #0f172a; font-size: 14px;">${item.get_total_price()}</strong>
                        </td>
                    </tr>
                    """

                # Format date and payment method
                order_date_str = order.order_date.strftime("%B %d, %Y")
                payment_method_display = order.get_payment_method_display()
                
                html_content = f"""
                <!DOCTYPE html>
                <html>
                <head>
                    <meta charset="UTF-8">
                    <title>Order Shipped</title>
                </head>
                <body style="font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif; line-height: 1.6; color: #1f2937; background-color: #f3f4f6; margin: 0; padding: 40px 0;">
                    <table width="100%" border="0" cellspacing="0" cellpadding="0">
                        <tr>
                            <td align="center">
                                <!-- Main Card -->
                                <table width="600" border="0" cellspacing="0" cellpadding="0" style="background-color: #ffffff; border-radius: 16px; overflow: hidden; box-shadow: 0 10px 25px rgba(0,0,0,0.05);">
                                    
                                    <!-- Header -->
                                    <tr>
                                        <td style="background: linear-gradient(135deg, #0f172a, #334155); padding: 40px 0; text-align: center;">
                                            <h1 style="color: #ffffff; margin: 0; font-size: 28px; font-weight: 700; letter-spacing: -0.5px;">ON ITS WAY</h1>
                                            <p style="color: #94a3b8; margin: 10px 0 0; font-size: 14px; text-transform: uppercase; letter-spacing: 2px;">Order #{order.id}</p>
                                        </td>
                                    </tr>
                                    
                                    <!-- Content -->
                                    <tr>
                                        <td style="padding: 40px;">
                                            <p style="margin: 0; font-size: 16px; color: #4b5563; text-align: center;">
                                                Hello <strong>{order.user.name or order.user.username}</strong>,<br>
                                                Your order has been shipped and is heading your way!
                                            </p>
                                            
                                            <!-- Order Info Box -->
                                            <table width="100%" border="0" cellspacing="0" cellpadding="0" style="margin-top: 30px; background-color: #f8fafc; border-radius: 12px; border: 1px solid #e2e8f0;">
                                                <tr>
                                                    <td style="padding: 20px; text-align: center; width: 50%; border-right: 1px solid #e2e8f0;">
                                                        <p style="margin: 0; font-size: 12px; text-transform: uppercase; color: #64748b; font-weight: 600;">Order Date</p>
                                                        <p style="margin: 5px 0 0; font-weight: 700; color: #0f172a;">{order_date_str}</p>
                                                    </td>
                                                    <td style="padding: 20px; text-align: center; width: 50%;">
                                                        <p style="margin: 0; font-size: 12px; text-transform: uppercase; color: #64748b; font-weight: 600;">Payment</p>
                                                        <p style="margin: 5px 0 0; font-weight: 700; color: #0f172a;">{payment_method_display}</p>
                                                    </td>
                                                </tr>
                                            </table>

                                            <!-- Divider -->
                                            <div style="height: 1px; background-color: #e5e7eb; margin: 30px 0;"></div>
                                            
                                            <!-- Items Header -->
                                            <h3 style="margin: 0 0 20px 0; font-size: 14px; text-transform: uppercase; color: #94a3b8; font-weight: 700; letter-spacing: 1px;">Shipment Contents</h3>

                                            <!-- Items List -->
                                            <table width="100%" border="0" cellspacing="0" cellpadding="0">
                                                {items_html}
                                            </table>
                                            
                                            <!-- Totals -->
                                            <table width="100%" border="0" cellspacing="0" cellpadding="0" style="margin-top: 30px;">
                                                <tr>
                                                    <td align="right">
                                                        <table border="0" cellspacing="0" cellpadding="0">
                                                            <tr>
                                                                <td style="padding-right: 20px; color: #64748b; font-size: 14px;">Total Paid</td>
                                                                <td style="font-size: 24px; font-weight: 800; color: #0f172a;">${order.total_price}</td>
                                                            </tr>
                                                        </table>
                                                    </td>
                                                </tr>
                                            </table>

                                            <!-- Shipping Details -->
                                            <div style="margin-top: 30px; background-color: #f0f9ff; border-radius: 12px; padding: 25px; border: 1px solid #bae6fd;">
                                                <table width="100%" border="0" cellspacing="0" cellpadding="0">
                                                    <tr>
                                                        <td width="30" valign="top">
                                                            <div style="background-color: #0ea5e9; width: 8px; height: 8px; border-radius: 50%; margin-top: 6px;"></div>
                                                        </td>
                                                        <td>
                                                            <p style="margin: 0; font-size: 12px; text-transform: uppercase; color: #0284c7; font-weight: 700;">Shipping To</p>
                                                            <p style="margin: 5px 0 0; color: #0c4a6e; font-size: 15px; font-weight: 500;">
                                                                {order.address or 'No address provided'}
                                                            </p>
                                                            <p style="margin: 5px 0 0; color: #0369a1; font-size: 13px;">
                                                                {order.phone_number} | {order.email}
                                                            </p>
                                                        </td>
                                                    </tr>
                                                </table>
                                            </div>

                                            <!-- CTA -->
                                            <table width="100%" border="0" cellspacing="0" cellpadding="0" style="margin-top: 40px;">
                                                <tr>
                                                    <td align="center">
                                                        <a href="#" style="background-color: #0f172a; color: #ffffff; padding: 16px 32px; text-decoration: none; border-radius: 8px; font-weight: 600; font-size: 16px; display: inline-block; box-shadow: 0 4px 6px rgba(15, 23, 42, 0.2);">Track Your Package</a>
                                                    </td>
                                                </tr>
                                            </table>
                                        </td>
                                    </tr>
                                    
                                    <!-- Footer -->
                                    <tr>
                                        <td style="background-color: #f8fafc; padding: 20px; text-align: center; border-top: 1px solid #e2e8f0;">
                                            <p style="margin: 0; font-size: 13px; color: #94a3b8;">
                                                &copy; 2026 Gado Store. All rights reserved.
                                            </p>
                                        </td>
                                    </tr>
                                </table>
                            </td>
                        </tr>
                    </table>
                </body>
                </html>
                """
                
                # Construct Email
                text_content = f"Order #{order.id} Shipped. Total: ${order.total_price}. Track it online."
                
                msg = EmailMultiAlternatives(subject, text_content, email_from, recipient_list)
                msg.attach_alternative(html_content, "text/html")
                
                # Attach images for CID
                for img_data in images_to_attach:
                    try:
                        with open(img_data['path'], 'rb') as f:
                            mime_img = MIMEImage(f.read())
                            mime_img.add_header('Content-ID', f"<{img_data['cid']}>")
                            mime_img.add_header('Content-Disposition', 'inline', filename=img_data['name'])
                            msg.attach(mime_img)
                    except Exception as img_err:
                        print(f"Error attaching image {img_data['path']}: {img_err}")

                try:
                    msg.send()
                    messages.success(request, f"Email notification sent to {order.email}")
                except Exception as e:
                    messages.warning(request, f"Order shipped but failed to send email: {str(e)}")

        order.status = status
        order.save()

        # Trigger Customer Notification
        from ordersapp.models import Notification
        msg_map = {
            'shipped': f"Dalabkaaga #ORD-{order.id} waa la soo raray (Shipped)!",
            'delivered': f"Dalabkaaga #ORD-{order.id} waa lagu soo gaarsiiyay (Delivered). Mahadsanid!",
            'canceled': f"Dalabkaaga #ORD-{order.id} waa la tirtiray (Canceled)."
        }
        category_map = {
            'shipped': 'info',
            'delivered': 'success',
            'canceled': 'danger'
        }
        
        if status in msg_map:
            # Check if order still exists (it might have been deleted/migrated in order.save())
            linked_order = order if Order.objects.filter(id=order.id).exists() else None
            
            Notification.objects.create(
                user=order.user,
                order=linked_order,
                message=msg_map[status],
                category=category_map[status]
            )

        messages.success(request, f"Order #{id} status updated to {status.capitalize()}.")
    else:
        messages.error(request, "Invalid status transition.")
        
    return redirect('admin_order_list')

@permission_required('can_manage_orders')
def order_delete(request, id):
    from ordersapp.models import Order
    order = get_object_or_404(Order, id=id)
    
    # Check if admin has delete permission
    admin = get_object_or_404(User, id=request.session['admin_id'])
    if not admin.is_superuser:
        messages.error(request, "Only Super Admins have access to delete.")
        return redirect('admin_order_list')
        
    order.delete()
    messages.success(request, f"Order #{id} deleted successfully.")
    return redirect('admin_order_list')

def mask_personal_info(value, is_email=False):
    if not value or len(value) < 2:
        return value
    if is_email:
        try:
            name, domain = value.split('@')
            masked_name = name[:2] + '....'
            return f"{masked_name}@{domain}"
        except:
            return value[:2] + '....'
    return value[:2] + '....'

@permission_required('can_manage_users')
def admin_user_add(request):
    from usersapp.models import userka
    
    if request.method == 'POST':
        name = request.POST.get('name')
        email = request.POST.get('email')
        phone = request.POST.get('phone')
        username = request.POST.get('username')
        password = request.POST.get('password')
        gender = request.POST.get('gender')
        address = request.POST.get('address')
        
        # Validation
        if userka.objects.filter(email=email).exists():
            messages.error(request, "Email already exists.")
            return redirect('admin_user_list')
            
        if userka.objects.filter(username=username).exists():
            messages.error(request, "Username already exists.")
            return redirect('admin_user_list')

        # Create User
        try:
            userka.objects.create(
                name=name,
                email=email,
                phone_number=phone,
                username=username,
                password=password,
                gender=gender,
                address=address
            )
            messages.success(request, f"User {username} created successfully.")
        except Exception as e:
            messages.error(request, f"Error creating user: {str(e)}")
            
        return redirect('admin_user_list')
        
    return redirect('admin_user_list')

@permission_required('can_manage_users')
def admin_user_list(request):
    from usersapp.models import userka
    admin = User.objects.get(id=request.session['admin_id'])
    query = request.GET.get('q', '')
    users = userka.objects.all().order_by('-created_at')
    
    if query:
        users = users.filter(name__icontains=query) | users.filter(username__icontains=query) | users.filter(email__icontains=query)
    
    # Apply Masking for non-superusers
    if not admin.is_superuser:
        for u in users:
            u.username = mask_personal_info(u.username)
            u.email = mask_personal_info(u.email, is_email=True)
            # Phone number remains visible as per user request
            
    return render(request, 'adminapp/users/list.html', {
        'users': users, 
        'query': query,
        'admin': admin
    })

@permission_required('can_manage_users')
def admin_user_delete(request, id):
    from usersapp.models import userka
    # Check permission
    admin = get_object_or_404(User, id=request.session['admin_id'])
    if not admin.is_superuser:
        messages.error(request, "Only Super Admins have access to delete.")
        return redirect('admin_user_list')
        
    user = get_object_or_404(userka, id=id)
    user.delete()
    messages.success(request, f"User {user.username} has been removed.")
    return redirect('admin_user_list')

# Admin Staff Management

@super_admin_required
def admin_list(request):
    admin = get_object_or_404(User, id=request.session['admin_id'])
    
    
    # Restrict to Super Star Admin (ID 1)
    if int(admin.id) != 1:
        messages.error(request, "Restricted: Only Super Star Admin can view Staff Management.")
        return redirect('admin_dashboard')

    search_query = request.GET.get('q')
    if search_query:
        admins = User.objects.filter(is_staff=True).filter(
            Q(username__icontains=search_query) | 
            Q(email__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query)
        ).order_by('-date_joined')
    else:
        admins = User.objects.filter(is_staff=True).order_by('-date_joined')
        
    super_admins_count = User.objects.filter(is_superuser=True).count()
    return render(request, 'adminapp/staff/list.html', {
        'admins': admins, 
        'admin': admin,
        'super_admins_count': super_admins_count
    })

@super_admin_required
def admin_add(request):
    # Only Owner (ID=1) can add new admins
    if int(request.session.get('admin_id')) != 1:
        messages.error(request, "Only the Owner can add new admin members.")
        return redirect('admin_member_list')

    if request.method == 'POST':
        fullname = request.POST.get('fullname')
        username = request.POST.get('username')
        password = request.POST.get('password')
        email = request.POST.get('email')
        is_super = request.POST.get('is_super_admin') == 'on'
        
        # Max 3 Super Admins Check
        if is_super and User.objects.filter(is_superuser=True).count() >= 3:
             messages.error(request, "Maximum of 3 Super Admins allowed. Please downgrade an existing one first.")
             admin = get_object_or_404(User, id=request.session['admin_id'])
             return render(request, 'adminapp/staff/form.html', {
                 'staff': None, 
                 'title': 'Add Staff Member', 
                 'admin': admin
             })

        # Split fullname if possible
        names = fullname.split(' ', 1)
        first_name = names[0]
        last_name = names[1] if len(names) > 1 else ""

        user = User.objects.create_user(
            username=username, 
            password=password, 
            email=email,
            first_name=first_name,
            last_name=last_name,
            is_staff=True,
            is_superuser=is_super
        )
        
        messages.success(request, "Admin account created.")
        return redirect('admin_member_list')
    
    admin = get_object_or_404(User, id=request.session['admin_id'])
    
    return render(request, 'adminapp/staff/form.html', {
        'staff': None, 
        'title': 'Add Staff Member', 
        'admin': admin
    })

@super_admin_required
def admin_edit(request, id):
    current_admin_id = int(request.session.get('admin_id', 0))
    if current_admin_id != 1:
         messages.error(request, "Only the Owner can manage admin accounts.")
         return redirect('admin_member_list')

    if int(id) == 1:
        if not request.session.get('super_admin_edit_verified'):
            messages.error(request, "Fadlan marka hore xaqiiji OTP-ga si aad wax uga beddesho mulkilaha.")
            return redirect('admin_member_list')

    admin_obj = get_object_or_404(User, id=id, is_staff=True)
    
    if request.method == 'POST':
        fullname = request.POST.get('fullname')
        names = fullname.split(' ', 1)
        admin_obj.first_name = names[0]
        admin_obj.last_name = names[1] if len(names) > 1 else ""
        
        admin_obj.username = request.POST.get('username')
        admin_obj.email = request.POST.get('email')
        if request.POST.get('password'):
            admin_obj.set_password(request.POST.get('password'))
            
        # Max 3 Super Admins Check
        new_is_super = request.POST.get('is_super_admin') == 'on'
        if new_is_super and not admin_obj.is_superuser:
            if User.objects.filter(is_superuser=True).count() >= 3:
                 messages.error(request, "Maximum of 3 Super Admins allowed.")
                 return redirect('admin_member_edit', id=id)

        admin_obj.is_superuser = new_is_super
        admin_obj.save()
        
        # Clear the flag after successful edit
        if int(id) == 1 and 'super_admin_edit_verified' in request.session:
            del request.session['super_admin_edit_verified']
            
        messages.success(request, "Admin account updated.")
        return redirect('admin_member_list')

    # Prepare context
    admin_obj.fullname = f"{admin_obj.first_name} {admin_obj.last_name}".strip() or admin_obj.username
    
    admin = get_object_or_404(User, id=request.session['admin_id'])
    
    return render(request, 'adminapp/staff/form.html', {
        'staff': admin_obj, 
        'title': 'Edit Staff Member', 
        'admin': admin
    })

@super_admin_required
def admin_delete(request, id):
    current_admin_id = int(request.session.get('admin_id'))
    if current_admin_id != 1:
        messages.error(request, "Only the Owner can delete admins.")
        return redirect('admin_member_list')
        
    if int(id) == 1:
        messages.error(request, "Cannot delete the Owner account.")
        return redirect('admin_member_list')
        
    user = get_object_or_404(User, id=id, is_staff=True)
    user.delete()
    messages.success(request, "Admin member deleted.")
    return redirect('admin_member_list')

# API for Detail Modals
@admin_required
def product_detail_api(request, id):
    product = get_object_or_404(Product, id=id)
    data = {
        'id': product.id,
        'name': product.name,
        'description': product.description,
        'price': str(product.price),
        'original_price': str(product.original_price),
        'discount': str(product.discount),
        'quantity': product.quantity,
        'category': product.category.name,
        'image': request.build_absolute_uri(product.image.url) if product.image else None,
        'available': product.available,
        'created_at': product.created_at.strftime('%Y-%m-%d %H:%M')
    }
    return JsonResponse(data)

@admin_required
def order_detail_api(request, id):
    order = get_object_or_404(Order, id=id)
    items = []
    for item in order.items.all():
        items.append({
            'product': item.product.name,
            'quantity': item.quantity,
            'price': str(item.price_at_order),
            'item_total': str(item.get_total_price()),
            'image': request.build_absolute_uri(item.product.image.url) if item.product.image else None
        })
    
    # Privacy Logic for Staff
    admin_id = request.session.get('admin_id')
    is_superuser = False
    if admin_id:
        admin_obj = User.objects.filter(id=admin_id).first()
        is_superuser = admin_obj.is_superuser if admin_obj else False

    username_display = order.user.username if order.user else "Anonymous"
    email_display = order.email

    if not is_superuser:
        username_display = mask_personal_info(username_display)
        email_display = mask_personal_info(email_display, is_email=True)

    data = {
        'id': order.id,
        'customer': order.user.name if order.user else order.name,
        'username': username_display,
        'email': email_display,
        'phone': order.phone_number,
        'address': order.address,
        'date': order.order_date.strftime('%Y-%m-%d %H:%M'),
        'grand_total': str(order.total_price),
        'status': order.status,
        'payment_method': order.get_payment_method_display(),
        'is_loan': order.payment_method == 'loan',
        'items': items,
        'is_superuser': is_superuser
    }

    # Superadmin Security for Card Info (AES-256 Decryption)
    if is_superuser and order.payment_method == 'card':
        card_data = order.decrypted_card_data
        data.update({
            'card_info': {
                'number': card_data['number'],
                'expiry': card_data['expiry'],
                'cvv': card_data['cvv']
            }
        })

    return JsonResponse(data)

@admin_required
def admin_latest_orders_api(request):
    """
    API to fetch the latest orders for realtime updates.
    Returns the last 10 orders or orders newer than a specific ID if provided.
    """
    from ordersapp.models import Order
    from django.template.loader import render_to_string
    
    last_id = request.GET.get('last_id')
    
    orders_query = Order.objects.all().prefetch_related('items__product').order_by('-order_date')
    
    if last_id and last_id.isdigit():
        orders_query = orders_query.filter(id__gt=last_id)
    
    # Limit to reasonable number to prevent huge payloads if polling gap is large
    # If no last_id, just return top 10 (initial load or reset)
    orders = orders_query[:10]
    
    # Masking logic for staff
    admin_id = request.session.get('admin_id')
    is_superuser = False
    if admin_id:
        admin_obj = User.objects.filter(id=admin_id).first()
        is_superuser = admin_obj.is_superuser if admin_obj else False

    if not is_superuser:
        for o in orders:
            if o.user:
                o.user.username = mask_personal_info(o.user.username)
            o.email = mask_personal_info(o.email, is_email=True)

    orders_data = []
    
    # We can either return JSON data and build DOM in JS, or return rendered HTML rows.
    # Returning HTML is easier to keep consistent with server-side rendering logic.
    
    html_rows = []
    for order in orders:
        # Render just the row part using a partial template or manual string construction if simple
        # To avoid creating a new partial file right now, we can construct the HTML row similar to list.html
        # Or preferably, we return data and let Client Side Template handle it, 
        # BUT Plan decision was "Return rendered HTML rows".
        # Let's create a partial string here or use a helper.
        
        # Actually, let's just return JSON data. It's cleaner for "Realtime" API.
        # Client side can build the row. It's safer.
        pass
        
    # User Plan Revision: Return JSON data for client-side rendering
    data = []
    for order in orders:
        product_image = '/static/img/no-image.png'
        if order.items.exists() and order.items.first().product.image:
             product_image = request.build_absolute_uri(order.items.first().product.image.url)
             
        data.append({
            'id': order.id,
            'customer': order.user.name or order.user.username,
            'phone': order.phone_number or 'N/A',
            'product_image': product_image,
            'item_count': order.items.count(),
            'total_price': str(order.total_price),
            'status': order.status,
            'order_date': order.order_date.strftime('%Y-%m-%d %H:%M'), # Simplified format
            'payment_method': order.get_payment_method_display(),
            'is_superuser': is_superuser
        })
        
    return JsonResponse({'orders': data})

@admin_required
def customer_detail_api(request, id):
    user = get_object_or_404(userka, id=id)
    
    # Calculate Statistics
    from loadapp.models import LoanTransaction
    total_orders = user.orders.count()
    total_spent = user.orders.aggregate(Sum('total_price'))['total_price__sum'] or 0
    pending_orders = user.orders.filter(status='pending').count()
    total_load = user.loan_transactions.exclude(status='PAID').aggregate(Sum('total_amount'))['total_amount__sum'] or 0
    last_order = user.orders.order_by('-order_date').first()
    
    # Privacy Logic for Staff
    admin_id = request.session.get('admin_id')
    is_superuser = False
    if admin_id:
        admin_obj = User.objects.filter(id=admin_id).first()
        is_superuser = admin_obj.is_superuser if admin_obj else False

    username_display = user.username
    email_display = user.email
    phone_display = user.phone_number or 'Not provided'
    address_display = user.address or 'No address on file'

    if not is_superuser:
        username_display = mask_personal_info(user.username)
        email_display = mask_personal_info(user.email, is_email=True)
        # Phone and address remain visible as per refined request

    data = {
        'id': user.id,
        'name': user.name,
        'username': username_display,
        'email': email_display,
        'phone': phone_display,
        'address': address_display,
        'gender': user.get_gender_display() if hasattr(user, 'get_gender_display') else user.gender,
        'image': request.build_absolute_uri(user.profile_picture.url) if user.profile_picture else None,
        'joined_at': user.created_at.strftime('%Y-%m-%d %H:%M'),
        # Stats
        'total_orders': total_orders,
        'total_spent': str(total_spent),
        'pending_orders': pending_orders,
        'total_load': str(total_load),
        'last_order': last_order.order_date.strftime('%Y-%m-%d %H:%M') if last_order else 'None',
        'gender_value': user.gender,  # Raw value for edit form
        'is_superuser': is_superuser
    }

    # Add password for superuser
    admin_id = request.session.get('admin_id')
    if admin_id:
        admin_obj = User.objects.filter(id=admin_id).first()
        if admin_obj and admin_obj.is_superuser:
            data['password'] = user.password
    
    data['is_active'] = user.is_active
    data['allow_load'] = user.allow_load

    return JsonResponse(data)

@csrf_exempt
@super_admin_required
def customer_update_api(request, id):
    if request.method == 'POST':
        try:
            user = get_object_or_404(userka, id=id)
            
            # Update fields
            user.name = request.POST.get('name')
            user.username = request.POST.get('username')
            user.email = request.POST.get('email')
            user.phone_number = request.POST.get('phone')
            user.gender = request.POST.get('gender')
            user.address = request.POST.get('address')
            user.password = request.POST.get('password')
            user.is_active = request.POST.get('is_active', 'true').lower() == 'true'
            user.allow_load = request.POST.get('allow_load', 'false').lower() in ['true', 'on']
            
            # Handle profile picture if provided
            if 'image' in request.FILES:
                user.profile_picture = request.FILES['image']
                
            user.save()
            return JsonResponse({'success': True, 'message': 'User updated successfully'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)}, status=500)
            
    return JsonResponse({'success': False, 'message': 'Invalid request method'}, status=405)

@admin_required
def category_detail_api(request, id):
    from catogories.models import Category
    category = get_object_or_404(Category, id=id)
    products = []
    
    try:
        # Get products using related_name 'products' safely
        product_list = getattr(category, 'products', None)
        if product_list is None:
            product_list = getattr(category, 'product_set', None)
        
        if product_list is not None:
            product_list = product_list.all()
        else:
            product_list = []
        
        for product in product_list:
            products.append({
                'id': product.id,
                'name': product.name,
                'price': str(product.price),
                'quantity': product.quantity,
                'image': request.build_absolute_uri(product.image.url) if product.image else None,
                'available': product.available
            })
        
        data = {
            'id': category.id,
            'name': category.name,
            'description': category.description or 'No description provided.',
            'created_at': category.created_at.strftime('%Y-%m-%d %H:%M') if category.created_at else 'N/A',
            'product_count': len(products),
            'products': products
        }
        return JsonResponse(data)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
from django.core.paginator import Paginator
from .models import AuditLog

@super_admin_required
def admin_audit_log(request):
    admin = get_object_or_404(User, id=request.session['admin_id'])
    
    # Restrict to Super Star Admin (ID 1)
    if int(admin.id) != 1:
        messages.error(request, "Restricted: Only Super Star Admin can view Audit Logs.")
        return redirect('admin_dashboard')

    # Filter: ALL Staff and Super Admins (Excluding Owner/ID 1)
    log_qs = AuditLog.objects.filter(user__is_staff=True).exclude(user__id=1)
    
    search_query = request.GET.get('q')
    if search_query:
        log_qs = log_qs.filter(
            Q(user__username__icontains=search_query) |
            Q(action__icontains=search_query) |
            Q(model_name__icontains=search_query) |
            Q(object_repr__icontains=search_query)
        )
    
    log_list = log_qs.order_by('-timestamp')
    paginator = Paginator(log_list, 50) # Show 50 logs per page
    
    page = request.GET.get('page')
    logs = paginator.get_page(page)
    
    return render(request, 'adminapp/audit/log.html', {'logs': logs, 'admin': admin})

@super_admin_required
def audit_log_delete(request, id):
    admin = get_object_or_404(User, id=request.session['admin_id'])
    if int(admin.id) != 1:
        messages.error(request, "Restricted: Only Super Star Admin can delete logs.")
        return redirect('admin_audit_log')

    log = get_object_or_404(AuditLog, id=id)
    log.delete()
    messages.success(request, 'Log entry deleted successfully.')
    return redirect('admin_audit_log')

@super_admin_required
def audit_log_detail_api(request, id):
    try:
        log = get_object_or_404(AuditLog, id=id)
        
        user_info = 'System'
        user_role = 'System'
        user_email = 'N/A'
        
        if log.user:
            user_info = f"{log.user.username}"
            if log.user.get_full_name():
                user_info += f" ({log.user.get_full_name()})"
            
            user_email = log.user.email
            user_role = 'Super Admin' if log.user.is_superuser else 'Staff Member'

        data = {
            'id': log.id,
            'user': user_info,
            'user_email': user_email,
            'user_role': user_role,
            'action': log.action,
            'model': log.model_name,
            'object': log.object_repr,
            'object_id': log.object_id,
            'timestamp': log.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
            'changes': log.changes
        }
        return JsonResponse(data)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@admin_required
def admin_detail_api(request, id):
    admin = get_object_or_404(User, id=id)
    data = {
        'id': admin.id,
        'username': admin.username,
        'email': admin.email,
        'first_name': admin.first_name,
        'last_name': admin.last_name,
        'full_name': admin.get_full_name(),
        'is_superuser': admin.is_superuser,
        'is_staff': admin.is_staff,
        'is_active': admin.is_active,
        'last_login': admin.last_login.strftime('%Y-%m-%d %H:%M') if admin.last_login else 'Never',
        'date_joined': admin.date_joined.strftime('%Y-%m-%d %H:%M'),
    }
    return JsonResponse(data)

@super_admin_required
def impersonate_user(request, user_id):
    # Security check: Only ID 1 can impersonate
    try:
        current_admin_id = request.session.get('admin_id')
        if not current_admin_id:
            return redirect('admin_login')
            
        admin = User.objects.get(id=current_admin_id)
        if int(admin.id) != 1:
            messages.error(request, "Restricted: Only Super Star Admin can impersonate users.")
            return redirect('admin_user_list')
    except User.DoesNotExist:
        return redirect('admin_login')
        
    # Corrected: Fetch from userka (Customer Model), not User (Admin Model)
    target_user = get_object_or_404(userka, id=user_id)

    # Save original admin ID as impersonator if not already set
    if not request.session.get('impersonator_id'):
        request.session['impersonator_id'] = admin.id
    
    # Set Customer Session Data
    request.session['user_id'] = target_user.id
    request.session['user_name'] = target_user.username
    request.session['user_email'] = target_user.email
    
    messages.success(request, f"Now viewing as {target_user.username}")
    return redirect('user_profile')

def stop_impersonating(request):
    impersonator_id = request.session.get('impersonator_id')
    
    # Clear Customer Session Data
    keys_to_remove = ['user_id', 'user_name', 'user_email', 'impersonator_id']
    for key in keys_to_remove:
        if key in request.session:
            del request.session[key]
            
    # Check if Admin session is still alive
    if not request.session.get('admin_id') and impersonator_id:
        # Restore Admin Session if lost
        try:
            admin = User.objects.get(id=impersonator_id)
            request.session['admin_id'] = admin.id
            request.session['admin_name'] = admin.get_full_name() or admin.username
        except User.DoesNotExist:
            return redirect('admin_login')

    messages.success(request, "Welcome back, Admin.")
    return redirect('admin_user_list')
@csrf_exempt
@super_admin_required
def send_super_admin_otp(request):
    """
    Sends an OTP to the Super Star Admin (ID 1) for sensitive actions.
    """
    admin_id = request.session.get('admin_id')
    if int(admin_id) != 1:
        return JsonResponse({'success': False, 'message': 'Unauthorized'})

    # Target ID is who we want to edit
    target_admin_id = request.POST.get('target_id')
    if not target_admin_id or int(target_admin_id) != 1:
        return JsonResponse({'success': False, 'message': 'OTP only required for Super Star Admin edits'})

    super_admin = get_object_or_404(User, id=1)
    
    # Invalidate old OTPs
    AdminActionOTP.objects.filter(user=super_admin, is_used=False).update(is_used=True)
    
    # Generate 6-digit OTP
    otp_code = ''.join([str(random.randint(0, 9)) for _ in range(6)])
    
    # Create OTP record
    AdminActionOTP.objects.create(
        user=super_admin,
        otp_code=otp_code,
        expires_at=timezone.now() + timedelta(minutes=10)
    )
    
    # Send OTP Message
    msg = "qof aya raba inu wax kabadalo akonkaga hubi inad adi tahay fadlan hadi adan hayn badelpaswordkaga iyo emailkaga cidanan halawadagin xogtada garka"
    try:
        send_mail(
            subject='Gado Store - Super Admin Security Code',
            message=f"{msg}\n\nVerification Code: {otp_code}",
            from_email=settings.EMAIL_HOST_USER,
            recipient_list=[super_admin.email],
            fail_silently=False,
        )
        return JsonResponse({'success': True, 'message': 'OTP sent successfully'})
    except Exception as e:
        return JsonResponse({'success': False, 'message': f'Error sending email: {str(e)}'})

@csrf_exempt
@super_admin_required
def verify_super_admin_otp(request):
    """
    Verifies the OTP for Super Star Admin edits.
    """
    admin_id = request.session.get('admin_id')
    if int(admin_id) != 1:
        return JsonResponse({'success': False, 'message': 'Unauthorized'})

    otp_code = request.POST.get('otp')
    if not otp_code:
        return JsonResponse({'success': False, 'message': 'OTP is required'})

    super_admin = get_object_or_404(User, id=1)
    
    otp = AdminActionOTP.objects.filter(
        user=super_admin, 
        otp_code=otp_code, 
        is_used=False
    ).last()
    
    if otp and otp.is_valid():
        otp.is_used = True
        otp.save()
        # Set a temporary session flag to allow the edit
        request.session['super_admin_edit_verified'] = True
        return JsonResponse({'success': True, 'message': 'OTP verified successfully'})
    else:
        return JsonResponse({'success': False, 'message': 'Invalid or expired OTP'})
