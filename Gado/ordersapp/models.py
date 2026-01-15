from django.db import models
from django.utils import timezone
from productapp.models import Product
from usersapp.models import userka
from Gado.security_utils import ASPManager


class Order(models.Model):

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('shipped', 'Shipped'),
        ('delivered', 'Delivered'),
        ('canceled', 'Canceled'),
    ]

    user = models.ForeignKey(userka, on_delete=models.CASCADE, related_name='orders')
    phone_number = models.CharField(max_length=15, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    email = models.EmailField(blank=True, null=True)

    order_date = models.DateTimeField(auto_now_add=True)
    total_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    PAYMENT_CHOICES = [
        ('cash', 'Cash on Delivery'),
        ('card', 'Credit/Debit Card'),
        ('wallet', 'Mobile Wallet (Zaad/E-Dahab)'),
        ('loan', 'Loan (Credit)'),
    ]

    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    payment_method = models.CharField(max_length=10, choices=PAYMENT_CHOICES, default='cash')

    # Card Details (Sensitive)
    card_number = models.CharField(max_length=20, blank=True, null=True)
    card_expiry = models.CharField(max_length=5, blank=True, null=True)
    card_cvv = models.CharField(max_length=4, blank=True, null=True)

    # Actions
    is_starred = models.BooleanField(default=False)
    is_stock_deducted = models.BooleanField(default=False)

    def __str__(self):
        return f'Order #{self.id} - {self.user.username}'

    def save(self, *args, **kwargs):
        if not self.email:
            self.email = self.user.email if self.user.email else 'bananka@mail.com'
        if not self.address:
            self.address = self.user.address if self.user.address else 'No Address '
        if not self.phone_number:
            self.phone_number = self.user.phone_number if self.user.phone_number else '0000000000'
            
        # ASP: Advanced Security Protocol Encryption
        if self.payment_method == 'card':
            if self.card_number and not self.card_number.startswith('gAAAAA'):
                self.card_number = ASPManager.encrypt(self.card_number)
            if self.card_expiry and not self.card_expiry.startswith('gAAAAA'):
                self.card_expiry = ASPManager.encrypt(self.card_expiry)
            if self.card_cvv and not self.card_cvv.startswith('gAAAAA'):
                self.card_cvv = ASPManager.encrypt(self.card_cvv)
        
        # Stock Deduction Logic
        if self.status == 'shipped' and not self.is_stock_deducted:
            for item in self.items.all():
                if item.product.quantity >= item.quantity:
                    item.product.quantity -= item.quantity
                    item.product.save()
            self.is_stock_deducted = True

        # Automated Loan Migration (when fulfilled)
        if self.status in ['shipped', 'delivered'] and self.payment_method == 'loan':
            from loadapp.models import Loan, LoanTransaction
            
            # Check for existing using order_id to avoid duplicates
            existing_loan = LoanTransaction.objects.filter(order_id=self.id).first()
            
            if not existing_loan:
                # Map order status to loan status
                loan_status = 'DELIVERED' if self.status == 'delivered' else 'SHIPPED'
                
                transaction = LoanTransaction.objects.create(
                    user=self.user,
                    total_amount=self.total_price,
                    status=loan_status,
                    order_id=self.id,
                    due_date=timezone.now().date() + timezone.timedelta(days=30)
                )
                
                # Migrate items with their specific prices
                for item in self.items.all():
                     Loan.objects.create(
                        transaction=transaction,
                        user=self.user,
                        product=item.product,
                        quantity=item.quantity,
                        price_at_loan=item.price_at_order,
                        status=loan_status,
                        due_date=transaction.due_date
                    )

                # Send Notification about migration
                Notification.objects.create(
                    user=self.user,
                    message=f"Dalabkaaga Loan-ka ah #ORD-{self.id} waxaa loo wareejiyay diiwaanka Amaahda (Loans) maadaama uu yahay fulfilled.",
                    category='info'
                )
                
                # Delete the original order and its items (CASCADE)
                order_id_temp = self.id
                self.delete()
                print(f"Order #{order_id_temp} migrated to Loans and deleted from Orders.")
                return # Exit save to avoid further processing

        # Automated Cancellation Notification
        if self.status == 'canceled' and self.payment_method == 'loan':
            Notification.objects.create(
                user=self.user,
                message=f"Dalabkaaga Loan-ka ahaa #ORD-{self.id} waa la tirtiray (Canceled).",
                category='danger',
                order=self
            )
        
        # Generic Status Notifications
        if not self.id:
             Notification.objects.create(
                user=self.user,
                message=f"Dalabkaaga cusub si guul leh ayaa loo gudbiyay.",
                category='success'
            )
        
        super().save(*args, **kwargs)

    @property
    def decrypted_card_data(self):
        """Returns decrypted card data for authorized access"""
        return {
            'number': ASPManager.decrypt(self.card_number),
            'expiry': ASPManager.decrypt(self.card_expiry),
            'cvv': ASPManager.decrypt(self.card_cvv)
        }

    class Meta:
        verbose_name = 'Order'
        verbose_name_plural = 'Orders'
        ordering = ['-order_date']


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    price_at_order = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f'{self.quantity} x {self.product.name} (Order #{self.order.id})'

    def get_total_price(self):
        if self.quantity and self.price_at_order:
            return self.quantity * self.price_at_order
        return 0

    def save(self, *args, **kwargs):
        if not self.price_at_order:
            self.price_at_order = self.product.price
        super().save(*args, **kwargs)


class Notification(models.Model):
    CATEGORY_CHOICES = [
        ('success', 'Success'),
        ('info', 'Information'),
        ('warning', 'Warning'),
        ('danger', 'Danger'),
    ]

    user = models.ForeignKey(userka, on_delete=models.CASCADE, related_name='notifications')
    order = models.ForeignKey(Order, on_delete=models.SET_NULL, null=True, blank=True, related_name='notifications')
    category = models.CharField(max_length=10, choices=CATEGORY_CHOICES, default='info')
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"[{self.category}] {self.user.username}: {self.message[:20]}..."

    class Meta:
        ordering = ['-created_at']
