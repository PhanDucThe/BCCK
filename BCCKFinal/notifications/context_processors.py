from .models import Notification

def notification_counts(request):
    if request.user.is_authenticated:
        return {
            "notification_unread_count": Notification.objects.filter(
                recipient=request.user, read_at__isnull=True
            ).count()
        }
    return {"notification_unread_count": 0}
