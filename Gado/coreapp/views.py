from django.shortcuts import render,redirect
from django.contrib import messages

# Create your views here.
def error_404(request, exception):
    return render(request, '404.html', status=404)

def error_500(request):
    try:
        from django.template import loader
        from django.http import HttpResponseServerError
        template = loader.get_template('404.html')
        return HttpResponseServerError(template.render())
    except Exception:
        return render(request, '404.html', status=500)

from usersapp.models import userka
from productapp.models import Product
from messageapp.models import Message
from django.contrib.auth.models import User
from django.db.models import Q, Sum

# Login required decorator for regular users
def user_login_required(view_func):
    def wrapper(request, *args, **kwargs):
        if not request.session.get('user_id'):
            messages.warning(request, 'Fadlan gal si aad u aragto boggan.')
            return redirect('user_login')
        return view_func(request, *args, **kwargs)
    return wrapper

from catogories.models import Category
def products_v(request):
    products = Product.objects.filter(available=True, quantity__gt=0).annotate(total_sold=Sum('orderitem__quantity'))
    categories = Category.objects.all()

    # Search
    query = request.GET.get('q')
    if query:
        products = products.filter(
            Q(name__icontains=query) |
            Q(description__icontains=query)
        )

    # Filter by Category
    category_id = request.GET.get('category')
    if category_id:
        products = products.filter(category_id=category_id)

    context = {
        'products': products,
        'categories': categories,
        'search_query': query, # Pass back to template to keep in input
        'selected_category': int(category_id) if category_id else None
    }
    return render(request, 'coreapp/product.html', context)

def users_v(request):
    # Auto-redirection removed to ensure landing page is always accessible if navigated to directly.
    # Sessions are still checked inside the login logic if needed.

    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        login_type = request.POST.get('login_type', 'user')
        
        # 1. Admin Login Path
        if login_type == 'admin':
            from django.contrib.auth import authenticate
            from django.contrib.auth.models import User
            # Allow login with username or email
            admin_user_obj = User.objects.filter(Q(username=username) | Q(email=username)).first()
            if admin_user_obj:
                # If we found an admin by email or username, authenticate with their actual username
                admin_user = authenticate(request, username=admin_user_obj.username, password=password)
            else:
                admin_user = None

            if admin_user is not None and (admin_user.is_staff or admin_user.is_superuser):
                # Success
                request.session['admin_id'] = admin_user.id
                request.session['admin_name'] = admin_user.get_full_name() or admin_user.username
                # messages.success(request, f"Welcome back, Administrator {request.session['admin_name']}!")
                return redirect('admin_dashboard')
            else:
                # Failure - Generic error without lockout
                return render(request, 'coreapp/logincore.html', {
                    'error': 'adminkan majiro fadlan gali xog saxa.',
                    'error_form': 'admin',
                    'products': Product.objects.filter(available=True, quantity__gt=0).annotate(total_sold=Sum('orderitem__quantity')).order_by('-total_sold', '-created_at')[:3]
                })

        # 2. Regular Customer Login Path
        else:
            from django.utils import timezone
            from datetime import timedelta
            
            # Find user first to check lockout status
            usr = userka.objects.filter(
                Q(username=username) | 
                Q(email=username) | 
                Q(phone_number=username)
            ).first()

            if usr:
                # Check Lockout
                if usr.lockout_until and usr.lockout_until > timezone.now():
                    remaining = int((usr.lockout_until - timezone.now()).total_seconds() / 60)
                    return render(request, 'coreapp/logincore.html', {
                        'error': f'Akoonkaaga waa la xiray sababtoo ah isku dayo badan oo khaldan. Fadlan sug {remaining} daqiiqo.',
                        'error_form': 'user',
                        'products': Product.objects.filter(available=True, quantity__gt=0).annotate(total_sold=Sum('orderitem__quantity')).order_by('-total_sold', '-created_at')[:3]
                    })

                if usr.password == password:
                    # Check if account is active
                    if not usr.is_active:
                        return render(request, 'coreapp/logincore.html', {
                            'error': 'Akoonkaaga waa la xiray. Fadlan adminka la xiriir WhatsApp:',
                            'whatsapp_contact': '907525744',
                            'error_form': 'user',
                            'products': Product.objects.filter(available=True, quantity__gt=0).annotate(total_sold=Sum('orderitem__quantity')).order_by('-total_sold', '-created_at')[:3]
                        })
                    
                    # Success: Reset attempts
                    usr.failed_login_attempts = 0
                    usr.lockout_until = None
                    usr.save()
                    
                    request.session['user_id'] = usr.id
                    request.session['user_name'] = usr.username
                    request.session['user_email'] = usr.email
                    # messages.success(request, f"Welcome back, {usr.name}!")
                    return redirect('user_home')
                else:
                    # Failure: Increment attempts
                    usr.failed_login_attempts += 1
                    if usr.failed_login_attempts >= 5:
                        usr.lockout_until = timezone.now() + timedelta(minutes=15)
                        error_msg = 'Akoonkaaga waa la xiray 15 daqiiqo sababtoo ah 5 isku day oo khaldan.'
                    else:
                        remaining_tries = 5 - usr.failed_login_attempts
                        error_msg = f'Password-ka waa khalad. Waxaad haysataa {remaining_tries} isku day oo kaliya.'
                    
                    usr.save()
                    return render(request, 'coreapp/logincore.html', {
                        'error': error_msg,
                        'error_form': 'user',
                        'products': Product.objects.filter(available=True, quantity__gt=0).annotate(total_sold=Sum('orderitem__quantity')).order_by('-total_sold', '-created_at')[:3]
                    })
            else:
                return render(request, 'coreapp/logincore.html', {
                    'error': 'Magaca isticmaalaha majiro. Fadlan isku day markale.',
                    'error_form': 'user',
                    'products': Product.objects.filter(available=True).annotate(total_sold=Sum('orderitem__quantity')).order_by('-total_sold', '-created_at')[:3]
                })
    
    products = Product.objects.filter(available=True, quantity__gt=0).annotate(
        total_sold=Sum('orderitem__quantity')
    ).order_by('-total_sold', '-created_at')[:3]
    return render(request, 'coreapp/logincore.html', {'products': products})

def register_v(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        username = request.POST.get('username')
        email = request.POST.get('email')
        phone = request.POST.get('phone')
        password = request.POST.get('password')
        gender = request.POST.get('gender')
        
        if userka.objects.filter(username=username).exists():
            messages.error(request, "Username already exists.")
            return render(request, 'coreapp/logincore.html', {'show_register': True})
        
        # User Request: Specific Somali Error Messages
        if userka.objects.filter(email=email).exists():
            messages.error(request, "emailkan hore aya lo isticmalay")
            return render(request, 'coreapp/logincore.html', {'show_register': True})

        if phone and userka.objects.filter(phone_number=phone).exists():
            messages.error(request, "numberkan horay loisticmalay")
            return render(request, 'coreapp/logincore.html', {'show_register': True})
            
        new_user = userka.objects.create(
            name=name,
            username=username,
            email=email,
            phone_number=phone,
            password=password,
            gender=gender
        )
        
        # Auto-login the user
        request.session['user_id'] = new_user.id
        request.session['user_name'] = new_user.username
        request.session['user_email'] = new_user.email
        
        # messages.success(request, f"Registration successful! Welcome, {new_user.name}.")
        return redirect('user_home')
        
    return render(request, 'coreapp/logincore.html', {'show_register': True})

def about_v(request):
    return render(request, 'coreapp/about.html')

def contact_v(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        email = request.POST.get('email')
        phone = request.POST.get('phone')
        content = request.POST.get('message')
        
        if name and email and content:
            # Send to Super Admin
            super_admin = User.objects.filter(is_superuser=True).first()
            
            # Create a contact form message
            Message.objects.create(
                receiver_admin=super_admin,
                message=content,
                is_from_admin=False,
                is_contact_form=True,
                contact_name=name,
                contact_email=email,
                contact_phone=phone
            )
            
            messages.success(request, "Message sent successfully! We will get back to you shortly.")
            return redirect('contact') # Redirect to clear form
            
    return render(request, 'coreapp/contect.html')

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.core.mail import send_mail
from django.conf import settings
import random
from datetime import timedelta
from django.utils import timezone

@csrf_exempt
def forgot_password(request):
    """
    Secure password recovery - Step 1: Request OTP
    SECURITY: Always returns same response to prevent email enumeration
    """
    if request.method == 'POST':
        email_or_phone = request.POST.get('email', '').strip()
        
        # Try to find user by email or phone
        user = None
        try:
            user = userka.objects.get(email=email_or_phone)
        except userka.DoesNotExist:
            try:
                user = userka.objects.get(phone_number=email_or_phone)
            except userka.DoesNotExist:
                pass
        
        # If user exists, generate and send OTP
        if user:
            from usersapp.models import PasswordResetOTP
            
            # Invalidate any existing OTPs for this user
            PasswordResetOTP.objects.filter(user=user, is_used=False).update(is_used=True)
            
            # Generate 6-digit OTP
            otp_code = ''.join([str(random.randint(0, 9)) for _ in range(6)])
            
            # Create OTP record
            otp = PasswordResetOTP.objects.create(
                user=user,
                otp_code=otp_code,
                expires_at=timezone.now() + timedelta(minutes=10)
            )
            
            # Send OTP via email
            try:
                send_mail(
                    subject='Gado Store - Password Reset Code',
                    message=f'''
Hello {user.name},

You requested to reset your password. Your verification code is:

{otp_code}

This code will expire in 10 minutes.

If you didn't request this, please ignore this email.

Best regards,
Gado Store Team
                    ''',
                    from_email=settings.EMAIL_HOST_USER,
                    recipient_list=[user.email],
                    fail_silently=False,
                )
            except Exception as e:
                print(f"Email send error: {e}")
        
        # CRITICAL: Always return same generic response (prevents enumeration)
        return JsonResponse({
            'success': True,
            'message': 'If an account exists with this information, you will receive a verification code shortly.'
        })
    
    return JsonResponse({'success': False, 'message': 'Invalid request'})


@csrf_exempt
def verify_otp(request):
    """
    Secure password recovery - Step 2: Verify OTP
    """
    if request.method == 'POST':
        email_or_phone = request.POST.get('email', '').strip()
        otp_code = request.POST.get('otp', '').strip()
        
        # Find user
        user = None
        try:
            user = userka.objects.get(email=email_or_phone)
        except userka.DoesNotExist:
            try:
                user = userka.objects.get(phone_number=email_or_phone)
            except userka.DoesNotExist:
                return JsonResponse({'success': False, 'message': 'Invalid verification code'})
        
        # Find valid OTP
        from usersapp.models import PasswordResetOTP
        try:
            otp = PasswordResetOTP.objects.filter(
                user=user,
                otp_code=otp_code,
                is_used=False
            ).latest('created_at')
            
            # Check if OTP is valid
            if not otp.is_valid():
                if otp.attempts >= 3:
                    return JsonResponse({
                        'success': False,
                        'message': 'Too many attempts. Please request a new code.'
                    })
                elif timezone.now() >= otp.expires_at:
                    return JsonResponse({
                        'success': False,
                        'message': 'Code expired. Please request a new one.'
                    })
            
            # Increment attempts
            otp.attempts += 1
            otp.save()
            
            # Verify code matches
            if otp.otp_code == otp_code and otp.is_valid():
                # Mark OTP as used
                otp.is_used = True
                otp.save()
                
                # Store verification in session
                request.session['otp_verified_user'] = user.id
                request.session['otp_verified_at'] = timezone.now().isoformat()
                
                return JsonResponse({
                    'success': True,
                    'message': 'Verification successful'
                })
            else:
                remaining = 3 - otp.attempts
                return JsonResponse({
                    'success': False,
                    'message': f'Invalid code. {remaining} attempt(s) remaining.'
                })
                
        except PasswordResetOTP.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': 'Invalid verification code'
            })
    
    return JsonResponse({'success': False, 'message': 'Invalid request'})


@csrf_exempt
def reset_password(request):
    """
    Secure password recovery - Step 3: Reset Password
    Requires valid OTP verification in session
    """
    if request.method == 'POST':
        # Check if OTP was verified
        user_id = request.session.get('otp_verified_user')
        verified_at = request.session.get('otp_verified_at')
        
        if not user_id or not verified_at:
            return JsonResponse({
                'success': False,
                'message': 'Verification required. Please verify your code first.'
            })
        
        # Check if verification is still valid (within 5 minutes)
        verified_time = timezone.fromisoformat(verified_at)
        if timezone.now() > verified_time + timedelta(minutes=5):
            del request.session['otp_verified_user']
            del request.session['otp_verified_at']
            return JsonResponse({
                'success': False,
                'message': 'Verification expired. Please start over.'
            })
        
        # Get new password
        new_password = request.POST.get('password', '').strip()
        confirm_password = request.POST.get('confirm_password', '').strip()
        
        if new_password != confirm_password:
            return JsonResponse({
                'success': False,
                'message': 'Passwords do not match'
            })
        
        if len(new_password) < 6:
            return JsonResponse({
                'success': False,
                'message': 'Password must be at least 6 characters'
            })
        
        # Update password
        try:
            user = userka.objects.get(id=user_id)
            user.password = new_password
            user.save()
            
            # Invalidate all OTPs for this user
            from usersapp.models import PasswordResetOTP
            PasswordResetOTP.objects.filter(user=user).update(is_used=True)
            
            # Clear session
            del request.session['otp_verified_user']
            del request.session['otp_verified_at']
            
            # Send confirmation email
            try:
                send_mail(
                    subject='Gado Store - Password Changed',
                    message=f'''
Hello {user.name},

Your password has been successfully changed.

If you didn't make this change, please contact our support immediately at +252 907525744.

Best regards,
Gado Store Team
                    ''',
                    from_email=settings.EMAIL_HOST_USER,
                    recipient_list=[user.email],
                    fail_silently=True,
                )
            except Exception as e:
                print(f"Confirmation email error: {e}")
            
            return JsonResponse({
                'success': True,
                'message': 'Password changed successfully! You can now login.'
            })
            
        except userka.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': 'User not found'
            })
    
    return JsonResponse({'success': False, 'message': 'Invalid request'})