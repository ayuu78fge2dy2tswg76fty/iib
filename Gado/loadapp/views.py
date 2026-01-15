from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import JsonResponse
from django.contrib.auth.models import User
from adminapp.decorators import admin_required, permission_required
from .models import Loan, LoanTransaction
from productapp.models import Product
from usersapp.models import userka
from django.db.models import Q
from django.utils import timezone
from .utils import send_loan_reminder_email

@admin_required
def loan_list(request):
    from .utils import check_and_notify_overdue
    check_and_notify_overdue()
    
    admin = get_object_or_404(User, id=request.session['admin_id'])
    query = request.GET.get('q', '')
    status_filter = request.GET.get('status', '')
    
    # Switch to LoanTransaction
    transactions = LoanTransaction.objects.all().select_related('user').order_by('-created_at')
    
    if query:
        transactions = transactions.filter(
            Q(user__name__icontains=query) | 
            Q(user__email__icontains=query) |
            Q(items__product__name__icontains=query) # Check items for product name
        ).distinct()
    
    if status_filter:
        transactions = transactions.filter(status=status_filter)

    # Data for Add Modal
    users = userka.objects.all()
    products = Product.objects.all()

    context = {
        'transactions': transactions,
        'users': users,
        'products': products,
        'query': query,
        'status_filter': status_filter,
        'admin': admin 
    }
    return render(request, 'loadapp/loan_list.html', context)

@admin_required
def loan_create(request):
    if request.method == 'POST':
        user_id = request.POST.get('user')
        product_ids = request.POST.getlist('product[]') 
        quantities = request.POST.getlist('quantity[]') 
        due_date = request.POST.get('due_date')
        
        user = get_object_or_404(userka, id=user_id)
        
        # Create Transaction
        transaction = LoanTransaction.objects.create(
            user=user,
            due_date=due_date if due_date else None,
            status='UNPAID'
        )
        
        total_transaction_amount = 0
        count = 0
        
        for pid, qty in zip(product_ids, quantities):
            if pid and qty and int(qty) > 0:
                product = get_object_or_404(Product, id=pid)
                quantity_int = int(qty)
                
                # Create Item
                item = Loan.objects.create(
                    transaction=transaction,
                    user=user, # Redundant but kept for safety
                    product=product,
                    quantity=quantity_int,
                    status='UNPAID', # Init status
                    due_date=transaction.due_date # Inherit
                )
                
                total_transaction_amount += item.total_amount
                count += 1
                
        if count > 0:
            transaction.total_amount = total_transaction_amount
            transaction.save()
            messages.success(request, f"Loan Transaction #{transaction.id} created with {count} items.")
        else:
            transaction.delete() # Cleanup empty
            messages.warning(request, "No valid products selected.")
            
        return redirect('loan_list')
    return redirect('loan_list')

@admin_required
def loan_update(request, id):
    # Updating Transaction and Items
    transaction = get_object_or_404(LoanTransaction, id=id)
    if request.method == 'POST':
        # 1. Update Transaction Basic Info
        new_status = request.POST.get('status')
        new_due_date = request.POST.get('due_date')
        user_id = request.POST.get('user')
        
        if new_status:
            transaction.status = new_status
        if new_due_date:
            transaction.due_date = new_due_date
        if user_id:
            transaction.user = get_object_or_404(userka, id=user_id)

        # 2. Update Items (Sync Strategy: Wipe and Recreate)
        # This is simplest to ensure totals and quantities are exact matches to the form state.
        product_ids = request.POST.getlist('product[]') 
        quantities = request.POST.getlist('quantity[]') 
        
        if product_ids:
            # Revert stock if needed? For now, complex stock reversion is out of scope unless explicitly requested/critical.
            # We assume "Edit" allows correcting the record.
            
            # Delete existing items
            transaction.items.all().delete()
            
            total_transaction_amount = 0
            
            for pid, qty in zip(product_ids, quantities):
                if pid and qty and int(qty) > 0:
                    product = get_object_or_404(Product, id=pid)
                    quantity_int = int(qty)
                    
                    item = Loan.objects.create(
                        transaction=transaction,
                        user=transaction.user, 
                        product=product,
                        quantity=quantity_int,
                        status=transaction.status, 
                        due_date=transaction.due_date 
                    )
                    total_transaction_amount += item.total_amount
            
            transaction.total_amount = total_transaction_amount
        
        transaction.save()
        
        # If status update propagated logic is needed (like re-triggering stock check), 
        # normally we'd loop items again. For now, simple save.
        
        messages.success(request, f"Transaction #{transaction.id} updated successfully.")
            
    return redirect('loan_list')

@admin_required
def loan_delete(request, id):
    transaction = get_object_or_404(LoanTransaction, id=id)
    transaction.delete() # Cascades to items
    messages.success(request, "Loan transaction deleted successfully.")
    return redirect('loan_list')

@admin_required
def loan_detail_api(request, id):
    transaction = get_object_or_404(LoanTransaction, id=id)
    
    items_data = []
    for item in transaction.items.all():
        items_data.append({
            'product_id': item.product.id,
            'product_name': item.product.name,
            'quantity': item.quantity,
            'price': str(item.product.price),
            'total': str(item.total_amount)
        })
        
    data = {
        'id': transaction.id,
        'customer': transaction.user.name,
        'user_id': transaction.user.id,
        'email': transaction.user.email,
        'total_amount': str(transaction.total_amount),
        'created_at': transaction.created_at.strftime('%Y-%m-%d'),
        'due_date': str(transaction.due_date) if transaction.due_date else '',
        'status': transaction.status,
        'last_reminder': transaction.last_reminder_sent.strftime('%Y-%m-%d %H:%M') if transaction.last_reminder_sent else 'Never',
        'items': items_data
    }
    return JsonResponse(data)

@admin_required
def send_reminder(request, id):
    success, msg = send_loan_reminder_email(id)
    if success:
        # Update timestamp
        t = LoanTransaction.objects.get(id=id)
        t.last_reminder_sent = timezone.now()
        t.save()
        messages.success(request, "Reminder email sent successfully.")
    else:
        messages.error(request, f"Failed to send email: {msg}")
    return redirect('loan_list')

# --- Customer Views ---

def my_loads(request):
    if 'user_id' not in request.session:
        return redirect('user_login')
        
    user = get_object_or_404(userka, id=request.session['user_id'])
    
    # Fetch transactions for this user
    # Using 'loan_transactions' related_name defined in model
    transactions = LoanTransaction.objects.filter(user=user).select_related('user').order_by('-created_at')
    
    context = {
        'transactions': transactions,
        'user': user
    }
    return render(request, 'loadapp/my_loans.html', context)

def pay_load(request, id):
    if 'user_id' not in request.session:
        return redirect('user_login')
        
    transaction = get_object_or_404(LoanTransaction, id=id, user__id=request.session['user_id'])
    
    # Mark as PAID
    # In a real app we might redirect to payment gateway or set to 'PENDING_VERIFICATION'.
    # For now, simplistic 'Mark Paid' as requested.
    if transaction.status != 'PAID':
        transaction.status = 'PAID'
        transaction.save()
        # Also update items
        transaction.items.update(status='PAID')
        messages.success(request, "Mahadsanid! Dayntaada waa la bixiyay (Marked as Paid).")
    else:
        messages.info(request, "Dayntan horey ayaa loo bixiyay (Already Paid).")
        
    return redirect('my_loads')

