from django.db import models
from usersapp.models import userka
from productapp.models import Product
from django.utils import timezone


class LoanTransaction(models.Model):
    STATUS_CHOICES = [
        ('UNPAID', 'Unpaid (Pending)'),
        ('PAID', 'Paid'),
        ('OVERDUE', 'Overdue'),
        ('SHIPPED', 'Shipped'),
        ('DELIVERED', 'Delivered'),
    ]

    user = models.ForeignKey(userka, on_delete=models.CASCADE, related_name='loan_transactions')
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='UNPAID')
    created_at = models.DateTimeField(auto_now_add=True)
    due_date = models.DateField(null=True, blank=True)
    order_id = models.IntegerField(null=True, blank=True, help_text="Original Order ID if migrated")
    last_reminder_sent = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Transaction #{self.id} - {self.user.name}"

    class Meta:
        ordering = ['-created_at']

class Loan(models.Model):
    # This now represents a single line item within a transaction
    transaction = models.ForeignKey(LoanTransaction, on_delete=models.CASCADE, related_name='items', null=True, blank=True)
    
    user = models.ForeignKey(userka, on_delete=models.CASCADE, related_name='loans') # Keep for redundancy/individual lookup if needed
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='loans')
    quantity = models.PositiveIntegerField(default=1)
    price_at_loan = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, editable=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    # Status and Due Date can often be inherited from Transaction, but keeping individual control or "copy" might be useful if partial payments allowed later.
    due_date = models.DateField(null=True, blank=True)
    
    status = models.CharField(max_length=10, choices=LoanTransaction.STATUS_CHOICES, default='UNPAID')
    is_stock_deducted = models.BooleanField(default=False)
    
    # Deprecating direct use effectively, but keeping field to avoid mass breakage until migrated
    last_reminder_sent = models.DateTimeField(null=True, blank=True)

    def save(self, *args, **kwargs):
        if self.product and self.quantity:
             price = self.price_at_loan if self.price_at_loan > 0 else self.product.price
             self.total_amount = price * self.quantity
        
        # Stock Deduction Logic (Only on SHIPPED)
        # Check parent transaction status if available, or self status
        relevant_status = self.transaction.status if self.transaction else self.status
        
        if relevant_status == 'SHIPPED' and not self.is_stock_deducted:
            if self.product.quantity >= self.quantity:
                self.product.quantity -= self.quantity
                self.product.save()
                self.is_stock_deducted = True
                
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Loan Item: {self.product.name} ({self.quantity})"

