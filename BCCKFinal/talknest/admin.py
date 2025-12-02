from django.contrib import admin, messages
from django.utils.html import format_html
from django.core.mail import send_mail
from .models import UserProfile, Topic, PostReport,Post,Comment
from django.shortcuts import redirect
from django.conf import settings
from django.utils.html import format_html


@admin.register(Topic)
class TopicAdmin(admin.ModelAdmin):
    list_display = ("name", "created_at", "description")
    search_fields = ("name",)


@admin.register(PostReport)
class PostReportAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "post",
        "reporter",
        "reason",
        "is_resolved",
        "warning_sent",
        "created_at",
    )

    readonly_fields = ("created_at", "warning_sent", "warning_sent_at")

    fields = (
        "post",
        "reporter",
        "reason",
        "detail",
        "is_resolved",
        "resolved_at",
        "resolved_by",
        "warning_message",   # nội dung mail gửi cho tác giả (optional)
        "send_to_author",    # ✅ checkbox cho admin tick
        "warning_sent",
        "warning_sent_at",
        "created_at",
    )

    ...

    def save_model(self, request, obj, form, change):
        should_send_to_author = False

        # ✅ Nếu admin vừa tick "send_to_author" và chưa gửi lần nào
        if (
            change
            and "send_to_author" in form.changed_data
            and obj.send_to_author
            and not obj.warning_sent
        ):
            should_send_to_author = True

        super().save_model(request, obj, form, change)

        if should_send_to_author:
            ok = obj.send_report_to_author() #lấy hàm từ bên model
            if ok:
                messages.success(
                    request,
                    "Đã gửi email thông báo cho tác giả bài viết."
                )
            else:
                messages.warning(
                    request,
                    "Không gửi được email cho tác giả (không có user/email hoặc lỗi SMTP)."
                )

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "reports_received_count",
        "report_reasons",
        "reports_made_count",
        "is_banned",
    )
    list_filter = ("is_banned",)
    search_fields = ("user__username",)
    actions = ["ban_user", "unban_user"]

    # dùng template change_list riêng để chèn dashboard mini
    change_list_template = "change_list.html"

    # ==== ACTIONS BAN / UNBAN ====
    @admin.action(description="Ban selected users")
    def ban_user(self, request, queryset):
        queryset.update(is_banned=True)

    @admin.action(description="Unban selected users")
    def unban_user(self, request, queryset):
        queryset.update(is_banned=False)

    # ==== CÁC CỘT TỰ TÍNH ====
    @admin.display(description="Reports received")
    def reports_received_count(self, obj):
        posts = Post.objects.filter(user=obj.user)
        return PostReport.objects.filter(post__in=posts).count()

    @admin.display(description="Reasons reported")
    def report_reasons(self, obj):
        posts = Post.objects.filter(user=obj.user)
        reports = PostReport.objects.filter(post__in=posts)
        if not reports.exists():
            return "No reports"
        reasons = set(r.reason for r in reports)
        return ", ".join(reasons)

    @admin.display(description="Reports made")
    def reports_made_count(self, obj):
        return PostReport.objects.filter(reporter=obj.user).count()

    # ==== THÊM THỐNG KÊ LÊN ĐẦU TRANG LIST ====
    def changelist_view(self, request, extra_context=None):
        qs = self.get_queryset(request)

        total_users = qs.count()
        banned_users = qs.filter(is_banned=True).count()

        # số user bị report (dựa trên PostReport)
        reported_user_ids = (
            PostReport.objects.values_list("post__user_id", flat=True).distinct()
        )
        reported_users = qs.filter(user_id__in=reported_user_ids).count()

        extra_context = extra_context or {}
        extra_context.update(
            {
                "total_users": total_users,
                "banned_users": banned_users,
                "reported_users": reported_users,
            }
        )
        return super().changelist_view(request, extra_context=extra_context)


class PostAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'topic',
        'user',
        'created_at',
        'upvotes_count',
        'score',
        'is_draft',
        'is_flagged'
    )
    list_filter = ('topic', 'is_draft', 'is_flagged', 'created_at')
    search_fields = ('title', 'content', 'user__username', 'flagged_reason')
    ordering = ('-created_at',)

    list_editable = ('is_draft',)

    fieldsets = (
        (None, {
            'fields': ('title', 'topic', 'content', 'link', 'media_file', 'user')
        }),
        ('Trạng thái & Thống kê', {
            'fields': ('is_draft', 'is_flagged', 'flagged_reason', 'share_count', 'upvotes_count', 'downvotes_count'),
            'classes': ('collapse',)
        }),
    )


class CommentAdmin(admin.ModelAdmin):
    list_display = ('content_preview', 'post', 'user', 'created_at', 'parent')
    list_filter = ('created_at', 'user', 'post')
    search_fields = ('content', 'user__username', 'post__title')
    ordering = ('-created_at',)

    def content_preview(self, obj):
        return obj.content[:50] + ('...' if obj.content and len(obj.content) > 50 else '')

    content_preview.short_description = "Nội dung (Preview)"

admin.site.register(Post, PostAdmin)
admin.site.register(Comment, CommentAdmin)
