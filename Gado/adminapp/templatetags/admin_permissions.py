from django import template

register = template.Library()

@register.filter
def has_perm(user, app_name):
    """
    Generic permission check.
    If user is active staff, they have access.
    """
    if not user.is_authenticated:
        return False
    # Simple logic: If they are staff, they see everything.
    return user.is_staff and user.is_active

@register.filter
def can_view(user, app_name):
    return has_perm(user, app_name)

@register.filter
def can_create(user, app_name):
    # Only superusers can create/delete/edit globally unless granular logic existed
    # But user asked for "simple". Let's say all staff can view, but maybe only superuser can create?
    # Or "early models" -> maybe all staff could do everything?
    # Usually safer to restrict destructive actions to superuser if granular is gone.
    # User said "only ineed Super Admin".
    return user.is_superuser

@register.filter
def can_edit(user, app_name):
    return user.is_superuser

@register.filter
def can_delete(user, app_name):
    return user.is_superuser
