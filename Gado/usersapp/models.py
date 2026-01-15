from operator import ge
from django.db import models

# Create your models here.

class userka(models.Model):
    gender_choices = [
        ('nin', 'Male'),
        ('naag', 'Female'),
    ]
    name = models.CharField(max_length=100,blank=False,null=False)
    profile_picture = models.ImageField(upload_to='profiles/', blank=True, null=True)
    email = models.EmailField(unique=True,blank=False,null=False)
    phone_number = models.CharField(max_length=15, blank=True, null=True)
    username = models.CharField(max_length=128,blank=False,null=False)
    password = models.CharField(max_length=128,blank=False,null=False)
    address = models.TextField(blank=True, null=True)
    gender = models.CharField(max_length=4, choices=gender_choices, blank=False, null=False)
    created_at = models.DateTimeField(auto_now_add=True)

    # Tracking & Analytics
    last_ip = models.CharField(max_length=45, blank=True, null=True)
    last_device = models.CharField(max_length=255, blank=True, null=True)
    last_location = models.CharField(max_length=255, blank=True, null=True)

    # ASP: Brute-Force Protection
    failed_login_attempts = models.IntegerField(default=0)
    lockout_until = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    allow_load = models.BooleanField(default=False)
    last_seen = models.DateTimeField(null=True, blank=True)

    @property
    def is_profile_complete(self):
        """Returns True if essential profile information is filled."""
        return all([
            self.name,
            self.email,
            self.phone_number,
            self.address,
            self.gender
        ])

    @property
    def is_online(self):
        from django.utils import timezone
        if self.last_seen:
            # Consider online if seen in the last 60 seconds
            return (timezone.now() - self.last_seen).total_seconds() < 60
        return False

    def __str__(self):
        return f'{self.name}'
    
    @property
    def has_unread_from_admin(self):
        from messageapp.models import Message
        return Message.objects.filter(receiver_user=self, is_read=False, is_from_admin=True).exists()

    @property
    def has_unread_for_admin(self):
        from messageapp.models import Message
        return Message.objects.filter(sender_user=self, is_read=False, is_from_admin=False).exists()
    
    class Meta:
        verbose_name = 'User'
        verbose_name_plural = 'Users'
        ordering = ['-created_at']


class PasswordResetOTP(models.Model):
    """
    Model to store time-limited OTP codes for secure password recovery.
    Prevents email enumeration and enforces attempt limiting.
    """
    user = models.ForeignKey(userka, on_delete=models.CASCADE, related_name='password_reset_otps')
    otp_code = models.CharField(max_length=6)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    attempts = models.IntegerField(default=0)
    is_used = models.BooleanField(default=False)
    
    class Meta:
        verbose_name = 'Password Reset OTP'
        verbose_name_plural = 'Password Reset OTPs'
        ordering = ['-created_at']
    
    def __str__(self):
        return f'OTP for {self.user.username} - {self.otp_code}'
    
    def is_valid(self):
        """Check if OTP is still valid (not expired, not used, attempts < 3)"""
        from django.utils import timezone
        return (
            not self.is_used and
            self.attempts < 3 and
            timezone.now() < self.expires_at
        )


