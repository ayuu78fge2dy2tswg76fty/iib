from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import JsonResponse
from .models import userka
from ordersapp.models import Order, OrderItem
from django.db.models import Sum, Q
from .utils import create_otp_for_user, send_otp_email
from .models import PasswordResetOTP
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
import json

# 

def logout_v(request):
    request.session.flush()
    return redirect('user_login')

def edit_profile_v(request):
    user_id = request.session.get('user_id')
    if not user_id:
        return redirect('user_login')
        
    try:
        user = userka.objects.get(id=user_id)
    except userka.DoesNotExist:
        # Only remove user session data, preserve admin session if any
        if 'user_id' in request.session: del request.session['user_id']
        if 'user_name' in request.session: del request.session['user_name']
        if 'user_email' in request.session: del request.session['user_email']
        return redirect('user_login')
    
    if request.method == 'POST':
        user.name = request.POST.get('name')
        user.email = request.POST.get('email')
        user.phone_number = request.POST.get('phone')
        user.address = request.POST.get('address')
        
        # New Fields
        new_username = request.POST.get('username')
        new_password = request.POST.get('password')
        
        if new_username and new_username != user.username:
            if userka.objects.filter(username=new_username).exists():
                messages.error(request, "Username already taken!")
                return redirect('user_profile')
            user.username = new_username
            request.session['user_name'] = new_username # Update session
            
        if new_password:
            user.password = new_password
        
        if 'profile_picture' in request.FILES:
            user.profile_picture = request.FILES['profile_picture']
            
        user.save()
        messages.success(request, "Profile updated successfully!")
        return redirect('user_profile')
        
    return redirect('user_profile')

def home_v(request):
    user_id = request.session.get('user_id')
    if not user_id:
        return redirect('user_login')
        
    try:
        db_user = userka.objects.get(id=user_id)
    except userka.DoesNotExist:
        if 'user_id' in request.session: del request.session['user_id']
        if 'user_name' in request.session: del request.session['user_name']
        if 'user_email' in request.session: del request.session['user_email']
        return redirect('user_login')
    
    # Live Stats
    user_orders = Order.objects.filter(user=db_user)
    active_orders_count = user_orders.filter(status__in=['pending', 'shipped']).count()
    total_spent = user_orders.aggregate(Sum('total_price'))['total_price__sum'] or 0
    total_items_bought = OrderItem.objects.filter(order__user=db_user).aggregate(Sum('quantity'))['quantity__sum'] or 0
    
    # Recent Activity (Last 5 orders)
    recent_activity = user_orders.order_by('-order_date')[:5]
    
    db = {
        'user': db_user,
        'active_orders_count': active_orders_count,
        'total_spent': total_spent,
        'total_items_bought': total_items_bought,
        'recent_activity': recent_activity
    }
    return render(request, 'usersapp/home.html', db)

def profile_v(request):
    user_id = request.session.get('user_id')
    if not user_id:
        return redirect('user_login')
    try:
        db_user = userka.objects.get(id=user_id)
    except userka.DoesNotExist:
        if 'user_id' in request.session: del request.session['user_id']
        if 'user_name' in request.session: del request.session['user_name']
        if 'user_email' in request.session: del request.session['user_email']
        return redirect('user_login')
    db = {
        'user': db_user
    }
    return render(request, 'usersapp/profile.html', db)

# --- Password Reset Views ---

# --- Password Reset Views ---

def forgot_password_v(request):
    """
    Handles password reset requests.
    Modified to provide explicit feedback if user not found (User Request).
    """
    if request.method == 'POST':
        identifier = request.POST.get('email')  # Frontend sends 'email' key, but it can be phone
        
        if not identifier:
            return JsonResponse({'status': 'error', 'message': 'Fadlan geli email ama telefoon.'})

        # Lookup by email OR phone
        user = userka.objects.filter(
            Q(email=identifier) | Q(phone_number=identifier)
        ).first()

        if user:
            otp_code = create_otp_for_user(user)
            # Try to send email regardless of input type (if user has email)
            if user.email: 
                send_otp_email(user, otp_code)
                # Debug only - Remove in strict production
                print(f"DEBUG: OTP for {user.username}: {otp_code}") 
            
            return JsonResponse({
                'status': 'success', 
                'message': 'OTP ayaa laguugu diray email-kaaga.'
            })
        
        # Explicit error if user not found (User requirement)
        return JsonResponse({
            'status': 'error', 
            'message': 'Emailka ama talefan numberka sax mahan'
        })
        
    return JsonResponse({'status': 'error', 'message': 'Invalid request method'})

def verify_otp_v(request):
    if request.method == 'POST':
        identifier = request.POST.get('email') # Used as generic identifier
        otp_input = request.POST.get('otp')
        
        # Consistent lookup
        user = userka.objects.filter(
            Q(email=identifier) | Q(phone_number=identifier)
        ).first()

        if user:
            # Get the latest valid OTP
            otp_record = PasswordResetOTP.objects.filter(
                user=user,
                is_used=False,
                expires_at__gt=timezone.now()
            ).order_by('-created_at').first()
            
            if otp_record and otp_record.otp_code == otp_input:
                return JsonResponse({'status': 'success', 'message': 'OTP verified'})
        
        # Generic error for any failure (user not found, invalid OTP, expired OTP)
        # However, for UX on the OTP screen, we usually tell them "Invalid OTP" 
        # because they've already passed the "Discovery" phase (theoretically).
        # But strictly speaking, if we want to avoid confirming the user exists even here,
        # we would say "Invalid request". 
        # Given the requirements: "Return identical responses for all users" applied mostly to Step 1.
        # Step 4 Requirement: "Backend must validate Correct OTP...".
        return JsonResponse({'status': 'error', 'message': 'Invalid or expired OTP'})
             
    return JsonResponse({'status': 'error', 'message': 'Invalid request method'})

def reset_password_v(request):
    if request.method == 'POST':
        identifier = request.POST.get('email')
        otp_input = request.POST.get('otp')
        new_password = request.POST.get('new_password')
        
        user = userka.objects.filter(
            Q(email=identifier) | Q(phone_number=identifier)
        ).first()
        
        if user:
            otp_record = PasswordResetOTP.objects.filter(
                user=user,
                is_used=False,
                expires_at__gt=timezone.now()
            ).order_by('-created_at').first()
            
            if otp_record and otp_record.otp_code == otp_input:
                # Mark OTP as used
                otp_record.is_used = True
                otp_record.save()
                
                # Update password
                user.password = new_password
                user.save()
                
                return JsonResponse({'status': 'success', 'message': 'Password reset successfully'})
        
        return JsonResponse({'status': 'error', 'message': 'Invalid session or OTP'})
            
    return JsonResponse({'status': 'error', 'message': 'Invalid request method'})
