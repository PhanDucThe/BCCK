from django.contrib.contenttypes.models import ContentType
from .models import Notification

def notify(*, recipient, actor, verb, target, url="", data=None):
    if recipient == actor:
        return None
    return Notification.objects.create(
        recipient=recipient,
        actor=actor,
        verb=verb,
        target_ct=ContentType.objects.get_for_model(target.__class__),
        target_id=target.pk,
        url=url,
        data=data or {},
    )
