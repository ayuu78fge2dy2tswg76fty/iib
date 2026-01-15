from django.utils.html import strip_tags
from django.core.mail import EmailMultiAlternatives
from django.conf import settings
from django.utils import timezone
from .models import LoanTransaction

def send_loan_reminder_email(transaction_id):
    try:
        transaction = LoanTransaction.objects.get(id=transaction_id)
        user = transaction.user
        
        subject = f"Urgent: Loan Payment Reminder - Trans #{transaction.id}"
        
        # HTML Content
        rows_html = ""
        for item in transaction.items.all():
            rows_html += f"""
            <tr>
                <td style="padding: 12px; border-bottom: 1px solid rgba(255,255,255,0.1); color: #94a3b8;">{item.product.name}</td>
                <td style="padding: 12px; border-bottom: 1px solid rgba(255,255,255,0.1); color: #f8fafc; text-align: center;">{item.quantity}</td>
                <td style="padding: 12px; border-bottom: 1px solid rgba(255,255,255,0.1); color: #6366f1; text-align: right; font-weight: bold;">${item.total_amount}</td>
            </tr>
            """

        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;700&display=swap');
            </style>
        </head>
        <body style="margin: 0; padding: 0; font-family: 'Inter', sans-serif; background-color: #020617; color: #f8fafc;">
            <div style="max-width: 600px; margin: 0 auto; background-color: #0f172a; border: 1px solid rgba(255,255,255,0.05); border-radius: 16px; overflow: hidden; margin-top: 20px; box-shadow: 0 20px 50px rgba(0,0,0,0.5);">
                <div style="padding: 40px; text-align: center; background: linear-gradient(135deg, #6366f1 0%, #4f46e5 100%);">
                    <h1 style="margin: 0; color: white; font-size: 24px; font-weight: 800; letter-spacing: -0.5px;">GADO STORE</h1>
                    <p style="margin: 10px 0 0; color: rgba(255,255,255,0.8); font-size: 14px;">Loan Payment Reminder</p>
                </div>
                
                <div style="padding: 40px;">
                    <h2 style="margin: 0 0 20px; color: white; font-size: 20px;">Hallow {user.name},</h2>
                    <p style="color: #94a3b8; line-height: 1.6; margin-bottom: 30px;">
                        Fadlan iska bixi daynta lagugu leeyahay ee ku saabsan load-kan hoos ku xusan. Waxaan kugu dhiirigelinaynaa inaad bixiso sida ugu dhakhsaha badan.
                    </p>
                    
                    <div style="background-color: rgba(255,255,255,0.02); border-radius: 12px; padding: 25px; margin-bottom: 30px; border: 1px solid rgba(255,255,255,0.05);">
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 15px;">
                            <span style="color: #94a3b8; font-size: 12px; text-transform: uppercase; letter-spacing: 1px;">TOTAL LOAD AMOUNT</span>
                            <span style="color: #6366f1; font-size: 24px; font-weight: 800;">${transaction.total_amount}</span>
                        </div>
                        <div style="border-top: 1px solid rgba(255,255,255,0.05); padding-top: 15px;">
                            <p style="margin: 5px 0; color: #94a3b8; font-size: 14px;"><strong>Transaction ID:</strong> <span style="color: white;">#{transaction.id}</span></p>
                            <p style="margin: 5px 0; color: #94a3b8; font-size: 14px;"><strong>Date Taken:</strong> <span style="color: white;">{transaction.created_at.strftime('%Y-%m-%d')}</span></p>
                            <p style="margin: 5px 0; color: #94a3b8; font-size: 14px;"><strong>Due Date:</strong> <span style="color: {( 'white' if transaction.status != 'OVERDUE' else '#ef4444' )}; font-weight: bold;">{transaction.due_date if transaction.due_date else 'N/A'}</span></p>
                        </div>
                    </div>

                    <h3 style="color: white; font-size: 16px; margin-bottom: 15px;">Items Breakdown</h3>
                    <table style="width: 100%; border-collapse: collapse; margin-bottom: 30px;">
                        <thead>
                            <tr style="text-align: left; background-color: rgba(255,255,255,0.03);">
                                <th style="padding: 12px; color: #94a3b8; font-size: 12px; font-weight: 600; text-transform: uppercase;">Product</th>
                                <th style="padding: 12px; color: #94a3b8; font-size: 12px; font-weight: 600; text-transform: uppercase; text-align: center;">Qty</th>
                                <th style="padding: 12px; color: #94a3b8; font-size: 12px; font-weight: 600; text-transform: uppercase; text-align: right;">Subtotal</th>
                            </tr>
                        </thead>
                        <tbody>
                            {rows_html}
                        </tbody>
                    </table>

                    <div style="text-align: center; margin-top: 40px;">
                        <p style="color: #94a3b8; font-size: 13px;">If you have already paid, please ignore this message.</p>
                        <p style="color: white; font-weight: 700; margin-top: 10px;">Gado Store - Reliable Business Partner</p>
                    </div>
                </div>
                
                <div style="padding: 20px; background-color: rgba(255,255,255,0.02); text-align: center; border-top: 1px solid rgba(255,255,255,0.05);">
                    <p style="margin: 0; color: #64748b; font-size: 11px;">&copy; 2026 Gado Store. All rights reserved.</p>
                </div>
            </div>
        </body>
        </html>
        """
        
        text_content = strip_tags(html_content)
        
        msg = EmailMultiAlternatives(subject, text_content, settings.EMAIL_HOST_USER, [user.email])
        msg.attach_alternative(html_content, "text/html")
        msg.send()
        
        # Log success
        print(f"-------- PREMIER EMAIL SENT TO {user.email} --------")
        
        return True, "Email sent successfully"
    except Exception as e:
        return False, str(e)



def check_and_notify_overdue():
    """
    Checks all UNPAID/SHIPPED transactions. 
    If due_date is past, updates status to OVERDUE and sends notification.
    """
    
    now = timezone.now()
    # If due_date is a date field, we compare with current date
    today = now.date()
    
    overdue_txs = LoanTransaction.objects.filter(
        due_date__lt=today,
        status__in=['UNPAID', 'SHIPPED']
    )
    
    count = 0
    for tx in overdue_txs:
        # Update status
        tx.status = 'OVERDUE'
        tx.save()
        
        # Propagate to items
        tx.items.update(status='OVERDUE')
        
        # Send notification
        send_loan_reminder_email(tx.id)
        count += 1
        
    return count
