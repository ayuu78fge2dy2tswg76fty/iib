import random
import string
from django.utils import timezone
from datetime import timedelta
from django.core.mail import send_mail
from django.conf import settings
from .models import PasswordResetOTP

def generate_otp(length=6):
    """Generate a random numeric OTP of given length."""
    return ''.join(random.choices(string.digits, k=length))

def send_otp_email(user, otp_code):
    """Send OTP via email with Premium UI and Somali Security Warning."""
    from django.core.mail import EmailMultiAlternatives
    
    subject = 'Password Reset Request - Gado Store'
    
    # Text fallback
    text_content = f"""
    Codsi Bedelida Sirta / Password Reset Request.
    
    Hello {user.name or user.username},
    
    Your OTP Code is: {otp_code}
    
    FADLAN CIDNA HA LA WADAAGIN CODE-KAN.
    
    Valid for 10 minutes.
    """
    
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <title>Password Reset OTP</title>
    </head>
    <body style="font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif; line-height: 1.6; color: #1f2937; background-color: #f3f4f6; margin: 0; padding: 40px 0;">
        <table width="100%" border="0" cellspacing="0" cellpadding="0">
            <tr>
                <td align="center">
                    <!-- Main Card -->
                    <table width="500" border="0" cellspacing="0" cellpadding="0" style="background-color: #ffffff; border-radius: 16px; overflow: hidden; box-shadow: 0 10px 25px rgba(0,0,0,0.05);">
                        
                        <!-- Header -->
                        <tr>
                            <td style="background: linear-gradient(135deg, #4f46e5, #4338ca); padding: 40px 0; text-align: center;">
                                <div style="width: 60px; height: 60px; background: rgba(255,255,255,0.1); border-radius: 50%; display: inline-flex; align-items: center; justify-content: center; margin-bottom: 15px;">
                                    <span style="font-size: 30px; color: #ffffff;">🔒</span>
                                </div>
                                <h1 style="color: #ffffff; margin: 0; font-size: 24px; font-weight: 700;">Password Reset</h1>
                                <p style="color: #e0e7ff; margin: 5px 0 0; font-size: 14px;">Codsi Bedelida Sirta</p>
                            </td>
                        </tr>
                        
                        <!-- Content -->
                        <tr>
                            <td style="padding: 40px 40px 30px;">
                                <p style="margin: 0 0 20px; font-size: 16px; color: #4b5563; text-align: center;">
                                    Hello <strong>{user.name or user.username}</strong>,
                                </p>
                                <p style="margin: 0 0 30px; font-size: 15px; color: #6b7280; text-align: center; line-height: 1.5;">
                                    <span style="font-size: 13px;">Koodka hoose isticmaal si aad u bedesho sirtaada.</span>
                                </p>
                                
                                <!-- OTP Box -->
                                <div style="background-color: #f8fafc; border: 2px dashed #e2e8f0; border-radius: 12px; padding: 20px; text-align: center; margin-bottom: 30px;">
                                    <span style="display: block; font-size: 32px; font-weight: 800; letter-spacing: 8px; color: #1f2937; font-family: monospace;">{otp_code}</span>
                                </div>
                                
                                <!-- Security Warning (Somali & English) -->
                                <div style="background-color: #fef2f2; border-left: 4px solid #ef4444; padding: 15px; border-radius: 4px; margin-bottom: 30px;">
                                    <p style="margin: 0; color: #991b1b; font-size: 14px; font-weight: 700; text-align: center;">
                                        ⚠️ FADLAN CIDNA HA LA WADAAGIN CODE-KAN
                                    </p>
                                </div>
                                
                                <p style="margin: 0; font-size: 13px; color: #9ca3af; text-align: center;">
                                    Koodkan wuxuu dhacayaa 10 daqiiqo kadib.
                                </p>
                            </td>
                        </tr>
                        
                        <!-- Footer -->
                        <tr>
                            <td style="background-color: #f8fafc; padding: 20px; text-align: center; border-top: 1px solid #e2e8f0;">
                                <p style="margin: 0; font-size: 12px; color: #94a3b8;">
                                    &copy; 2026 Gado Store. All rights reserved.
                                </p>
                            </td>
                        </tr>
                    </table>
                </td>
            </tr>
        </table>
    </body>
    </html>
    """
    
    email_from = settings.EMAIL_HOST_USER
    recipient_list = [user.email]
    
    try:
        msg = EmailMultiAlternatives(subject, text_content, email_from, recipient_list)
        msg.attach_alternative(html_content, "text/html")
        msg.send()
        return True
    except Exception as e:
        print(f"Error sending email: {e}")
        return False

def create_otp_for_user(user):
    """Create a new OTP record for the user."""
    # Invalidate existing OTPs
    PasswordResetOTP.objects.filter(user=user, is_used=False).update(is_used=True)
    
    otp_code = generate_otp()
    expires_at = timezone.now() + timedelta(minutes=10)
    
    otp_record = PasswordResetOTP.objects.create(
        user=user,
        otp_code=otp_code,
        expires_at=expires_at
    )
    return otp_code
