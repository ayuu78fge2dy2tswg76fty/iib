from django.db import models
from django.utils import timezone

class Expense(models.Model):
    CATEGORY_CHOICES = [
        ('salary', 'Staff Salaries'),
        ('rent', 'Rent & Utilities'),
        ('marketing', 'Marketing & Ads'),
        ('transport', 'Transport & Logistics'),
        ('maintenance', 'Maintenance'),
        ('other', 'Other Expenses'),
    ]

    STATUS_CHOICES = [
        ('paid', 'Paid'),
        ('pending', 'Pending'),
        ('scheduled', 'Scheduled'),
    ]

    METHOD_CHOICES = [
        ('cash', 'Cash'),
        ('bank', 'Bank Transfer'),
        ('wallet', 'Mobile Wallet'),
        ('check', 'Check'),
    ]

    title = models.CharField(max_length=200)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='other')
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    date = models.DateField(default=timezone.now)
    
    vendor = models.CharField(max_length=200, blank=True, null=True, help_text="Who was paid?")
    payment_status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='paid')
    payment_method = models.CharField(max_length=15, choices=METHOD_CHOICES, default='cash')
    reference_no = models.CharField(max_length=100, blank=True, null=True, help_text="Invoice or Receipt #")
    
    receipt = models.ImageField(upload_to='receipts/', blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} - ${self.amount} ({self.get_payment_status_display()})"

    class Meta:
        ordering = ['-date']

class BusinessGoal(models.Model):
    PERIOD_CHOICES = [
        ('monthly', 'Monthly'),
        ('quarterly', 'Quarterly'),
        ('yearly', 'Yearly'),
    ]

    title = models.CharField(max_length=200)
    target_revenue = models.DecimalField(max_digits=12, decimal_places=2)
    period = models.CharField(max_length=10, choices=PERIOD_CHOICES, default='monthly')
    start_date = models.DateField()
    end_date = models.DateField()
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.title} ({self.period})"
