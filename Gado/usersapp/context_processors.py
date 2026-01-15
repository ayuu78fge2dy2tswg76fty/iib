from .models import userka

def profile_status_processor(request):
    user_id = request.session.get('user_id')
    if user_id:
        try:
            user = userka.objects.get(id=user_id)
            return {
                'profile_user': user,
                'is_profile_incomplete': not user.is_profile_complete
            }
        except userka.DoesNotExist:
            pass
    return {
        'profile_user': None,
        'is_profile_incomplete': False
    }
