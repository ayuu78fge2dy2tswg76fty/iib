from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.contrib import messages
from django.contrib.auth.models import User
from usersapp.models import userka
from .models import Message
from adminapp.decorators import admin_required
from django.db.models import Q, Count, Max, Sum
from django.views.decorators.csrf import csrf_exempt
from django.core.mail import EmailMessage
from django.conf import settings

def user_inbox(request):
    user_id = request.session.get('user_id')
    if not user_id:
        return redirect('user_login')
    
    user = get_object_or_404(userka, id=user_id)
    # Get all messages involving this user
    msgs = Message.objects.filter(Q(sender_user=user) | Q(receiver_user=user)).order_by('created_at')
    
    # Mark incoming messages as read
    Message.objects.filter(receiver_user=user, is_read=False).update(is_read=True)
    
    # Update last seen
    from django.utils import timezone
    userka.objects.filter(id=user_id).update(last_seen=timezone.now())
    
    context = {
        'user': user,
        'msgs': msgs,
    }
    return render(request, 'messageapp/user_inbox.html', context)

@csrf_exempt
def send_message_api(request):
    user_id = request.session.get('user_id')
    if not user_id:
        return JsonResponse({'success': False, 'message': 'Not logged in'}, status=401)
    
    if request.method == 'POST':
        user = get_object_or_404(userka, id=user_id)
        
        # Update last seen
        from django.utils import timezone
        user.last_seen = timezone.now()
        user.save(update_fields=['last_seen'])
        
        content = request.POST.get('message')
        attachment = request.FILES.get('attachment')
        
        if content or attachment:
            super_admin = User.objects.filter(is_superuser=True).first()
            
            Message.objects.create(
                sender_user=user,
                receiver_admin=super_admin,
                message=content,
                attachment=attachment,
                is_from_admin=False
            )
            return JsonResponse({'success': True})
            
    return JsonResponse({'success': False, 'message': 'Invalid request'})

@admin_required
def admin_inbox(request):
    admin = get_object_or_404(User, id=request.session['admin_id'])
    
    # Admins see threads grouped by user
    users_with_messages = userka.objects.filter(
        Q(sent_messages__isnull=False) | Q(received_messages__isnull=False)
    ).distinct()
    
    all_active = userka.objects.filter(is_active=True).order_by('username')
    
    # Fetch unique contact form leads with unread counting
    contact_leads = Message.objects.filter(is_contact_form=True).values('contact_email', 'contact_name', 'contact_phone').annotate(
        latest_id=Max('id'),
        unread_count=Count('id', filter=Q(is_read=False, is_from_admin=False))
    ).order_by('-latest_id')
    
    context = {
        'admin': admin,
        'customers': users_with_messages,
        'contact_leads': contact_leads,
        'all_active_customers': all_active,
    }
    return render(request, 'messageapp/admin_inbox.html', context)

@csrf_exempt
@admin_required
def admin_reply_api(request):
    admin_id = request.session.get('admin_id')
    admin = get_object_or_404(User, id=admin_id)
    
    if request.method == 'POST':
        customer_id = request.POST.get('customer_id')
        content = request.POST.get('message')
        attachment = request.FILES.get('attachment')
        
        if customer_id and (content or attachment):
            if str(customer_id).startswith('contact:'):
                contact_email = str(customer_id).replace('contact:', '')
                # Find the last message from this contact to get their name/phone
                last_contact_msg = Message.objects.filter(contact_email=contact_email, is_contact_form=True).first()
                
                Message.objects.create(
                    sender_admin=admin,
                    message=content,
                    attachment=attachment,
                    is_from_admin=True,
                    is_contact_form=True,
                    contact_email=contact_email,
                    contact_name=last_contact_msg.contact_name if last_contact_msg else "Contact",
                    contact_phone=last_contact_msg.contact_phone if last_contact_msg else ""
                )
                
                # Optionally send email reply
                if content:
                    try:
                        from django.core.mail import send_mail
                        send_mail(
                            subject="Gado Store - Reply to your message",
                            message=content,
                            from_email=settings.EMAIL_HOST_USER,
                            recipient_list=[contact_email],
                            fail_silently=True
                        )
                    except: pass
                
                return JsonResponse({'success': True})
            else:
                customer = get_object_or_404(userka, id=customer_id)
                Message.objects.create(
                    sender_admin=admin,
                    receiver_user=customer,
                    message=content,
                    attachment=attachment,
                    is_from_admin=True
                )
                return JsonResponse({'success': True})
            
    return JsonResponse({'success': False, 'message': 'Invalid request'})

@admin_required
def get_message_history_api(request, customer_id):
    is_contact = str(customer_id).startswith('contact:')
    
    if is_contact:
        contact_email = str(customer_id).replace('contact:', '')
        msgs = Message.objects.filter(contact_email=contact_email).order_by('created_at')
        # Mark contact messages as read when admin opens them
        Message.objects.filter(contact_email=contact_email, is_read=False, is_from_admin=False).update(is_read=True)
        customer = None
    else:
        customer = get_object_or_404(userka, id=customer_id)
        
        # Update last seen if user themself is calling
        user_id = request.session.get('user_id')
        if user_id and str(user_id) == str(customer_id):
            from django.utils import timezone
            customer.last_seen = timezone.now()
            customer.save(update_fields=['last_seen'])
        
        msgs = Message.objects.filter(
            Q(sender_user=customer) | Q(receiver_user=customer)
        ).order_by('created_at')
        
        # Mark as read when admin opens the thread
        Message.objects.filter(sender_user=customer, is_read=False).update(is_read=True)
    
    data = []
    for m in msgs:
        attachment_url = m.attachment.url if m.attachment else None
        # Determine file type
        file_type = None
        if attachment_url:
            ext = attachment_url.split('.')[-1].lower()
            if ext in ['jpg', 'jpeg', 'png', 'gif', 'webp']: file_type = 'image'
            elif ext in ['mp4', 'mov', 'avi', 'webm']: file_type = 'video'
            else: file_type = 'file'

        data.append({
            'message': m.message,
            'is_from_admin': m.is_from_admin,
            'is_contact_form': m.is_contact_form,
            'contact_name': m.contact_name,
            'contact_email': m.contact_email,
            'contact_phone': m.contact_phone,
            'attachment': attachment_url,
            'file_type': file_type,
            'time': m.created_at.strftime('%H:%M'),
        })
    
    return JsonResponse({
        'messages': data,
        'is_online': customer.is_online if customer else False,
        'is_contact': is_contact
    })

@csrf_exempt
@admin_required
def admin_clear_chat_api(request):
    if request.method == 'POST':
        customer_id = request.POST.get('customer_id')
        if customer_id:
            if str(customer_id).startswith('contact:'):
                contact_email = str(customer_id).replace('contact:', '')
                Message.objects.filter(contact_email=contact_email).delete()
            else:
                customer = get_object_or_404(userka, id=customer_id)
                Message.objects.filter(Q(sender_user=customer) | Q(receiver_user=customer)).delete()
            return JsonResponse({'success': True})
    return JsonResponse({'success': False})

@csrf_exempt
@admin_required
def admin_broadcast_api(request):
    admin_id = request.session.get('admin_id')
    admin = get_object_or_404(User, id=admin_id)
    
    if request.method == 'POST':
        message_body = request.POST.get('message')
        send_email = request.POST.get('send_email') == 'true'
        send_web = request.POST.get('send_web') == 'true'
        customer_ids = request.POST.get('customer_ids') # Comma-separated IDs
        
        if not message_body:
            return JsonResponse({'success': False, 'message': 'Message is empty'})
            
        customers = userka.objects.filter(is_active=True)
        
        # Filter if specific customers are selected
        if customer_ids and customer_ids != 'all':
            selected_ids = [int(cid) for cid in customer_ids.split(',') if cid.strip()]
            if selected_ids:
                customers = customers.filter(id__in=selected_ids)
        
        if not customers.exists():
            return JsonResponse({'success': False, 'message': 'No customers selected or found'})

        if send_web:
            broadcast_msgs = [
                Message(
                    sender_admin=admin,
                    receiver_user=customer,
                    message=message_body,
                    is_from_admin=True,
                    is_broadcast=True
                ) for customer in customers
            ]
            Message.objects.bulk_create(broadcast_msgs)
            
        if send_email:
            emails = customers.exclude(email='').values_list('email', flat=True)
            if emails:
                try:
                    email_msg = EmailMessage(
                        'GadoStore: New Update',
                        message_body,
                        settings.EMAIL_HOST_USER,
                        list(emails),
                    )
                    email_msg.send(fail_silently=True)
                except Exception as e:
                    print(f"Broadcast Email Error: {e}")
                    
        return JsonResponse({'success': True})
        
    return JsonResponse({'success': False})
