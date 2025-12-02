from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django.utils import timezone

class Notification(models.Model):
    class Verb(models.TextChoices):
        UPVOTED = "upvoted", "đã upvote bài của bạn"
        DOWNVOTED = "downvoted", "đã downvote bài của bạn"
        COMMENTED = "commented", "đã bình luận"
        SAVED     = "saved", "đã lưu bài của bạn"
        SHARED    = "shared", "đã chia sẻ bài của bạn"
    recipient  = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    actor      = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="actor_notifications")
    verb       = models.CharField(max_length=20, choices=Verb.choices)

    # đích (post, comment, …) dùng generic
    target_ct  = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    target_id  = models.PositiveIntegerField()
    target     = GenericForeignKey("target_ct", "target_id")

    url        = models.URLField(blank=True)         # link tới nơi xảy ra event
    data       = models.JSONField(default=dict, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    read_at    = models.DateTimeField(null=True, blank=True)

    @property
    def is_read(self):
        return self.read_at is not None

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["recipient", "read_at"]),
            models.Index(fields=["recipient", "created_at"]),
        ]

    def mark_read(self):
        if not self.read_at:
            self.read_at = timezone.now()
            self.save(update_fields=["read_at"])
