import os
import django
from pathlib import Path

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Gado.settings')
django.setup()

from productapp.models import Product
from usersapp.models import userka
from django.conf import settings

print(f"BASE_DIR: {settings.BASE_DIR}")
print(f"MEDIA_ROOT: {settings.MEDIA_ROOT}")
print(f"MEDIA_URL: {settings.MEDIA_URL}")

print("\nProduct Images in DB:")
for p in Product.objects.all():
    print(f"ID: {p.id}, Name: {p.name}, Image Field: '{p.image}', URL: '{p.image.url if p.image else 'None'}'")
    if p.image:
        full_path = Path(settings.MEDIA_ROOT) / str(p.image)
        print(f"  Physical path expected: {full_path}")
        print(f"  Exists: {full_path.exists()}")

print("\nUser Profile Pictures in DB:")
for u in userka.objects.all():
    print(f"ID: {u.id}, Name: {u.name}, Profile Pic Field: '{u.profile_picture}', URL: '{u.profile_picture.url if u.profile_picture else 'None'}'")
    if u.profile_picture:
        full_path = Path(settings.MEDIA_ROOT) / str(u.profile_picture)
        print(f"  Physical path expected: {full_path}")
        print(f"  Exists: {full_path.exists()}")
