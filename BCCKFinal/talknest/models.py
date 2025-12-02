from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone
from django.core.mail import send_mail
from django.conf import settings
from django.contrib.auth import get_user_model

WARNING_THRESHOLD = 3
AUTO_BAN_THRESHOLD = 5


def handle_report_notifications(user_profile):
    """
    Kiểm tra số lượng report, gửi cảnh cáo hoặc auto-ban nếu vượt mốc.
    (Đã chuyển từ views.py sang)
    """
    count = user_profile.report_count
    user = user_profile.user

    # 1️⃣ Cảnh cáo
    if count == WARNING_THRESHOLD:
        subject = "⚠️ Cảnh cáo từ TalkNest"
        message = (
            f"Chào {user.username},\n\n"
            f"Tài khoản của bạn đã bị báo cáo vi phạm {count} lần.\n"
            # ... (Phần nội dung mail) ...
        )
        send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [user.email])

    # 2️⃣ Tự động tạm khóa tài khoản
    elif count >= AUTO_BAN_THRESHOLD:
        profile = user_profile
        profile.is_banned = True
        profile.save(update_fields=["is_banned"])

        subject = "🚫 Tài khoản của bạn đã bị khóa tạm thời"
        # ... (Phần nội dung mail) ...
        send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [user.email])

class SavedPost(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="saved_posts"
    )
    post = models.ForeignKey(
        "Post",                  # hoặc "talknest.Post" nếu khác app
        on_delete=models.CASCADE,
        related_name="saved_by"  # từ Post: post.saved_by.all()
    )
    created_at = models.DateTimeField(auto_now_add=True, null=True, blank=True)

    class Meta:
        unique_together = ("user", "post")

    def __str__(self):
        return f"{self.user} saved {self.post}"

class Topic(models.Model):
    topic_id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=250, unique=True)
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='topics_created'
    )
    members = models.ManyToManyField(User, related_name='joined_topics', blank=True)
    banner = models.ImageField(upload_to='topic_banners/', null=True, blank=True)
    logo = models.ImageField(upload_to='topic_logos/', null=True, blank=True)


    def total_members(self):
        return self.members.count()

    def __str__(self):
        return self.name

class UserProfile(models.Model):
    GENDER_CHOICES = [
        ('M', 'Nam'),
        ('F', 'Nữ'),
        ('O', 'Khác'),
    ]

    THEME_CHOICES = [
        ('light', 'Light'),
        ('dark', 'Dark'),
    ]

    LANGUAGE_CHOICES = [
        ('vi', 'Tiếng Việt'),
        ('en', 'English'),
    ]

    profile_id = models.AutoField(primary_key=True)
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='user_profile')
    display_name = models.CharField(max_length=100, blank=True, null=True)
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES, blank=True, null=True)
    dob = models.DateField(blank=True, null=True)
    avatar_url = models.ImageField(upload_to='avatars/', default='avatars/default.png', blank=True)
    theme_preference = models.CharField(max_length=10, choices=THEME_CHOICES, default='light')
    language = models.CharField(max_length=10, choices=LANGUAGE_CHOICES, default='vi')
    cover_image = models.ImageField(upload_to='covers/', blank=True, null=True)
    bio = models.TextField(max_length=160, blank=True)
    report_count = models.PositiveIntegerField(default=0)  # số lần bị report
    is_banned = models.BooleanField(default=False)  # bị cấm hay chưa

    def __str__(self):
        return self.display_name or self.user.username


@receiver(post_save, sender=User)
def create_or_update_user_profile(sender, instance, created, **kwargs):
    from .models import UserProfile
    if created:
        UserProfile.objects.create(user=instance)
    else:
        UserProfile.objects.get_or_create(user=instance)

from ckeditor_uploader.fields import RichTextUploadingField

class Post(models.Model):
    title = models.CharField(max_length=200)
    topic = models.ForeignKey(Topic, on_delete=models.CASCADE)
    media_file = models.FileField(upload_to='posts_media/', null=True, blank=True)
    link = models.URLField(blank=True, null=True)
    content = RichTextUploadingField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    is_draft = models.BooleanField(default=True)
    is_flagged = models.BooleanField(default=False)
    flagged_reason = models.TextField(blank=True, null=True)

    # Share
    share_count = models.IntegerField(default=0)

    def increment_share_count(self):
        self.share_count += 1
        self.save()

    #Thêm các field phục vụ vote
    upvotes_count = models.IntegerField(default=0)
    downvotes_count = models.IntegerField(default=0)

    @property
    def score(self):
        return self.upvotes_count - self.downvotes_count

class PostVote(models.Model):
    UPVOTE = 1
    DOWNVOTE = -1

    VALUE_CHOICES = (
        (UPVOTE, 'Upvote'),
        (DOWNVOTE, 'Downvote'),
    )

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='votes')
    value = models.SmallIntegerField(choices=VALUE_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)


    class Meta:
        unique_together = ('user', 'post')  # mỗi user chỉ 1 vote/bài

    def __str__(self):
        return f'{self.user} - {self.post} ({self.value})'



class PostReport(models.Model):
    class Reason(models.TextChoices):
        SPAM = "spam", "Spam / Quảng cáo"
        OFFENSIVE = "offensive", "Ngôn từ thù ghét / xúc phạm"
        NSFW = "nsfw", "Nội dung nhạy cảm / người lớn"
        WRONG_TOPIC = "wrong_topic", "Sai chủ đề / sai cộng đồng"
        OTHER = "other", "Lý do khác"

    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="reports")
    reporter = models.ForeignKey(User, on_delete=models.CASCADE, related_name="post_reports")

    reason = models.CharField(max_length=50, choices=Reason.choices)
    detail = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    is_resolved = models.BooleanField(default=False)
    resolved_at = models.DateTimeField(null=True, blank=True)
    resolved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="resolved_reports",
    )

    warning_message = models.TextField(
        blank=True,
        help_text="Nội dung cảnh cáo sẽ gửi cho tác giả (nếu để trống sẽ dùng mẫu mặc định)."
    )
    warning_sent = models.BooleanField(default=False)
    warning_sent_at = models.DateTimeField(null=True, blank=True)

    send_to_author = models.BooleanField(
        default=False,
        help_text="Tick để gửi email thông báo cho tác giả bài viết."
    )

    def __str__(self):
        return f"Report by {self.reporter} on {self.post} ({self.reason})"

    # 💌 GỬI MAIL THÔNG TIN BÁO CÁO CHO ADMIN
    def send_report_to_admin(self):
        """
        Gửi email thông tin báo cáo đến admin.
        Trả về True nếu gửi ok, False nếu lỗi.
        """

        # Lấy danh sách email admin từ settings.ADMINS
        admin_emails = [email for _, email in getattr(settings, "ADMINS", [])]

        # Nếu ADMINS chưa cấu hình thì fallback sang DEFAULT_FROM_EMAIL
        if not admin_emails:
            default_admin = getattr(settings, "DEFAULT_FROM_EMAIL", None)
            if not default_admin:
                print("=== Không có ADMINS và DEFAULT_FROM_EMAIL, không gửi được mail.")
                return False
            admin_emails = [default_admin]

        post_author = getattr(self.post, "user", None)

        subject = f"[TalkNest] Báo cáo mới về bài viết #{self.post_id}"

        body = f"""
Có một báo cáo mới trên TalkNest:

Bài viết: {self.post.title} (ID {self.post_id})
Tác giả: {post_author} ({getattr(post_author, 'email', 'không rõ')})
Người báo cáo: {self.reporter} ({self.reporter.email or 'không rõ'})
Lý do: {self.get_reason_display()}
Chi tiết: {self.detail or '(không có)'}
Thời gian báo cáo: {self.created_at}

Vào trang admin để xem và xử lý:

  /admin/talknest/postreport/{self.id}/change/
""".strip()

        try:
            send_mail(
                subject,
                body,
                settings.DEFAULT_FROM_EMAIL,
                admin_emails,
                fail_silently=False,
            )
        except Exception as e:
            print("=== ERROR gửi mail cho admin:", e)
            return False

        return True

    # 💌 GỬI MAIL THÔNG BÁO CHO CHỦ BÀI VIẾT
    def send_report_to_author(self):
        """Chỉ được gọi khi admin quyết định gửi mail cho tác giả. """
        author = getattr(self.post, "user", None)
        if not author or not getattr(author, "email", None):
            return False

        subject = "[TalkNest] Bài viết của bạn đã bị báo cáo"

        body = self.warning_message or f"""
Chào {author.username},

Bài viết của bạn đã bị người dùng báo cáo trên TalkNest.

Bài viết: {self.post.title} (ID {self.post_id})
Lý do báo cáo: {self.get_reason_display()}
Chi tiết báo cáo: {self.detail or '(không có)'}
Thời gian báo cáo: {self.created_at}

Vui lòng xem lại bài viết và chỉnh sửa nếu cần.

– Đội ngũ TalkNest
""".strip()

        send_mail(
            subject,
            body,
            settings.DEFAULT_FROM_EMAIL,
[author.email],
            fail_silently=False,
        )

        self.warning_sent = True
        self.warning_sent_at = timezone.now()
        # Optional: reset checkbox
        self.send_to_author = False
        self.save(update_fields=["warning_sent", "warning_sent_at", "send_to_author"])
        return True

@receiver(post_save, sender=PostReport)
def notify_when_report_created(sender, instance, created, **kwargs):
    """
    Khi có PostReport mới:
    - Gửi mail cho admin
    - Gửi mail cho chủ bài viết (nếu có user + email)
    """
    if created:
        print("=== New PostReport created, sending emails...")

        # Gửi cho admin
        instance.send_report_to_admin()


class Comment(models.Model):
    post = models.ForeignKey(
        Post,
        on_delete=models.CASCADE,
        related_name='comments'
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    #thêm dòng này để hỗ trợ reply
    parent = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="replies"
    )

    def __str__(self):
        return f"Comment by {self.user} on {self.post}"

class PostViewHistory(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="post_history")
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="view_history")
    viewed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-viewed_at"]   # mặc định mới nhất trước

    def __str__(self):
        return f"{self.user.username} viewed {self.post.title} at {self.viewed_at}"