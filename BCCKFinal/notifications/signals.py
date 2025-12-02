import re
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from django.urls import reverse
from notifications.models import Notification
from notifications.services import notify
from talknest.models import Post, PostVote, Comment, SavedPost

MENTION_RE = re.compile(r"@([\w\.]+)")
User = get_user_model()

# --- MENTION ---
@receiver(post_save, sender=Post)
def on_post_created(sender, instance: Post, created, **kwargs):
    if not created:
        return

    content = instance.content or ""
    usernames = set(MENTION_RE.findall(content))
    if not usernames:
        return

    users = User.objects.filter(username__in=usernames).exclude(pk=instance.user.pk)

    try:
        url = reverse("post_detail", kwargs={"id": instance.id})
    except:
        url = reverse("notifications_list")

    for u in users:
        notify(
            recipient=u,
            actor=instance.user,
            verb=Notification.Verb.MENTIONED,
            target=instance,
            url=url,
            data={"post_title": instance.title},
        )

# --- COMMENT ---
@receiver(post_save, sender=Comment)
def on_comment_created(sender, instance, created, **kwargs):
    if not created:
        return

    post = instance.post
    actor = instance.user
    recipient = post.user

    if actor == recipient:
        return

    try:
        url = reverse("post_detail", kwargs={"id": post.id}) + f"#comment-{instance.id}"
    except:
        url = reverse("notifications_list")

    notify(
        recipient=recipient,
        actor=actor,
        verb=Notification.Verb.COMMENTED,
        target=post,
        url=url,
        data={"post_title": post.title},
    )

# --- UPVOTE / DOWNVOTE ---
@receiver(post_save, sender=PostVote)
def on_post_voted(sender, instance: PostVote, created, **kwargs):

    post = instance.post
    actor = instance.user
    recipient = post.user

    # Không gửi khi tự vote
    if actor == recipient:
        return

    # Gửi khi vote mới hoặc đổi vote
    if instance.value == PostVote.UPVOTE:
        verb = Notification.Verb.UPVOTED
    elif instance.value == PostVote.DOWNVOTE:
        verb = Notification.Verb.DOWNVOTED
    else:
        return

    try:
        url = reverse("post_detail", kwargs={"id": post.id})
    except:
        url = reverse("notifications_list")

    notify(
        recipient=recipient,
        actor=actor,
        verb=verb,
        target=post,
        url=url,
        data={"post_title": post.title},
    )
