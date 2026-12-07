from .models import AccountProfile


def navigation_context(request):
    user = getattr(request, "user", None)
    if not user or not user.is_authenticated:
        return {
            "nav_role": None,
            "nav_is_staff": False,
            "nav_is_admin": False,
            "unread_notifications_count": 0,
        }

    if user.is_superuser:
        role = AccountProfile.Role.ADMIN
    else:
        profile = AccountProfile.objects.filter(user=user).only("role").first()
        role = profile.role if profile else AccountProfile.Role.STUDENT

    unread = 0
    if role == AccountProfile.Role.STUDENT:
        from allowances.models import Notification

        unread = Notification.objects.filter(user=user, is_read=False).count()

    return {
        "nav_role": role,
        "nav_is_staff": role in (AccountProfile.Role.STAFF, AccountProfile.Role.ADMIN),
        "nav_is_admin": role == AccountProfile.Role.ADMIN,
        "unread_notifications_count": unread,
    }
