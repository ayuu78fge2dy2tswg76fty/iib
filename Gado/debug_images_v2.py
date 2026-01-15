import os
import django
from pathlib import Path

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Gado.settings')
django.setup()

from productapp.models import Product
from usersapp.models import userka
from django.conf import settings

print(f"MEDIA_ROOT: {settings.MEDIA_ROOT}")

print("\nChecking Products...")
for p in Product.objects.all():
    if p.image:
        full_path = Path(settings.MEDIA_ROOT) / str(p.image)
        exists = full_path.exists()
        print(f"ID: {p.id}, Name: {p.name}")
        print(f"  DB Value: '{p.image}'")
        print(f"  Expected Path: {full_path}")
        print(f"  File Exists: {exists}")
    else:
        print(f"ID: {p.id}, Name: {p.name} - No Image")

print("\nChecking Users...")
for u in userka.objects.all():
    if u.profile_picture:
        full_path = Path(settings.MEDIA_ROOT) / str(u.profile_picture)
        exists = full_path.exists()
        print(f"ID: {u.id}, Name: {u.name}")
        print(f"  DB Value: '{u.profile_picture}'")
        print(f"  Expected Path: {full_path}")
        print(f"  File Exists: {exists}")
