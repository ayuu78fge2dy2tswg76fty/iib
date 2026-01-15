from .settings import *

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = False

# Security Settings for Production
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

# HTTP Strict Transport Security (HSTS)
SECURE_HSTS_SECONDS = 31536000  # 1 year
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True

# Content Type & XSS
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_BROWSER_XSS_FILTER = True

# X-Frame Options (Already in middleware usually, but good to be explicit for deployment check)
X_FRAME_OPTIONS = 'DENY'

# Allowed Hosts - In production, this should be set to your domain.
# Keeping current ones but ensuring DEBUG is False will trigger host validation.
# ALLOWED_HOSTS = ['yourdomain.com'] 
