from django.db import models

# Create your models here.\

from catogories.models import Category

class Product(models.Model):
    name = models.CharField(max_length=200)
    image = models.ImageField(upload_to='products/', blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Selling Price", help_text="Price visible to customers")
    original_price = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Original Price", help_text="Cost price (Visible only to Admin)")
    quantity = models.PositiveIntegerField(default=0, verbose_name="Stock Quantity")
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='products')
    created_at = models.DateTimeField(auto_now_add=True)
    available = models.BooleanField(default=True)
    discount = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Discount", help_text="Available discount (Visible only to Admin)")

    def __str__(self):
        return f'{self.name} - {self.category.name}'

    class Meta:
        verbose_name = 'Product'
        verbose_name_plural = 'Products'
        ordering = ['-created_at']
