from django.shortcuts import render, redirect, get_object_or_404
from .models import Topic, Post, UserProfile, PostVote, PostReport, Comment, SavedPost, PostViewHistory
from django.db.models import F, Count, Q, Sum
from .forms import TopicForm, PostForm, RegisterForm
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from datetime import timedelta, datetime
from django.contrib import messages
from django.http import HttpResponseBadRequest, JsonResponse, HttpResponse
from django.contrib.auth import logout
from notifications.models import Notification
from notifications.services import notify
from django.urls import reverse
from django.views.decorators.http import require_POST
import os
from django.contrib.auth.models import User
from django.contrib.auth import REDIRECT_FIELD_NAME
from django.shortcuts import render, resolve_url
from django.utils import timezone
from datetime import timedelta
from django.conf import settings
from django.urls import reverse_lazy
from django.core.mail import send_mail


def home(request):
    now = timezone.now()
    seven_days_ago = now - timedelta(days=7)

    trending_posts = (
        Post.objects
        .filter(created_at__gte=seven_days_ago, upvotes_count__gt=0)
        .order_by('-upvotes_count')[:5]
    )

    topics = Topic.objects.all()
    posts = Post.objects.filter(is_draft=False) \
        .select_related('topic', 'user') \
        .order_by('-created_at')

    context = {
        'trending_posts': trending_posts,
        'topics': topics,
        'posts': posts,
    }

    if request.user.is_authenticated:
        return render(request, 'home_user.html', context)
    else:
        return render(request, 'home_guest.html', context)


WARNING_THRESHOLD = 3
AUTO_BAN_THRESHOLD = 5


def handle_report_notifications(user_profile):
    count = user_profile.report_count
    user = user_profile.user
    if count == WARNING_THRESHOLD:
        subject = "⚠️ Cảnh cáo từ TalkNest"
        message = (
            f"Chào {user.username},\n\n"
            f"Tài khoản của bạn đã bị báo cáo vi phạm {count} lần.\n"
            "Nếu tình trạng này tiếp tục, tài khoản của bạn có thể bị khóa.\n\n"
            "Vui lòng xem lại nội dung bạn đăng và tuân thủ quy tắc cộng đồng.\n\n"
            "— TalkNest Team"
        )
        send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [user.email])


    elif count >= AUTO_BAN_THRESHOLD:
        profile = user_profile
        profile.is_banned = True
        profile.save(update_fields=["is_banned"])

        subject = "🚫 Tài khoản của bạn đã bị khóa tạm thời"
        message = (
            f"Chào {user.username},\n\n"
            "Do số lượng báo cáo vi phạm nghiêm trọng, tài khoản của bạn đã bị khóa tạm thời.\n"
            "Admin sẽ xem xét và đưa ra quyết định cuối cùng.\n\n"
            "Nếu bạn cảm thấy đây là lỗi, hãy liên hệ đội ngũ hỗ trợ.\n"
            "— TalkNest Team"
        )
        send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [user.email])


def about(request):
    return render(request, "about.html")


@login_required
def toggle_save_post(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    user = request.user

    saved, created = SavedPost.objects.get_or_create(user=user, post=post)

    if created:
        if post.user != user:
            notify(
                recipient=post.user,
                actor=user,
                verb=Notification.Verb.SAVED,
                target=post,
                url=reverse("post_detail", kwargs={"post_id": post.id}),
                data={"post_title": post.title}
            )
        return JsonResponse({"saved": True})


    else:
        saved.delete()
        return JsonResponse({"saved": False})


@login_required
def save_post(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    saved, created = SavedPost.objects.get_or_create(
        post=post,
        user=request.user
    )
    if not created:
        saved.delete()
        return redirect(request.META.get("HTTP_REFERER", "/"))
    if post.user != request.user:
        notify(
            recipient=post.user,
            actor=request.user,
            verb=Notification.Verb.SAVED,
            target=post,
            url=reverse("post_detail", kwargs={"id": post.id}),
            data={"post_title": post.title},
        )

    return redirect(request.META.get("HTTP_REFERER", "/"))


@login_required
@require_POST
def comment_update(request, comment_id):
    comment = get_object_or_404(Comment, id=comment_id, user=request.user)
    content = request.POST.get("content", "").strip()
    if not content:
        if request.headers.get("x-requested-with") == "XMLHttpRequest":
            return JsonResponse(
                {"error": "Nội dung bình luận không được để trống."},
                status=400,
            )
        messages.error(request, "Nội dung bình luận không được để trống.")
        profile_url = reverse("profile")
        return redirect(f"{profile_url}?tab=comments")
    comment.content = content
    comment.save(update_fields=["content"])
    if request.headers.get("x-requested-with") == "XMLHttpRequest":
        return JsonResponse(
            {
                "ok": True,
                "content": comment.content,
            }
        )

    profile_url = reverse("profile")
    return redirect(f"{profile_url}?tab=comments")


@login_required
@require_POST
def comment_delete(request, comment_id):
    comment = get_object_or_404(Comment, id=comment_id, user=request.user)
    comment.delete()
    if request.headers.get("x-requested-with") == "XMLHttpRequest":
        return JsonResponse({"ok": True})
    profile_url = reverse("profile")
    return redirect(f"{profile_url}?tab=comments")


def logout_view(request):
    logout(request)
    return redirect("/")


def register(request):
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Đăng ký thành công! Hãy đăng nhập.")
            return redirect("login")
    else:
        form = RegisterForm()

    return render(request, "register.html", {"form": form})


def search_results(request):
    query = request.GET.get('q', '')
    search_type = request.GET.get('type', 'posts')  # tab đang active
    sort = request.GET.get('sort', '')

    results = None

    # chỉ tìm khi có từ khóa
    if query:
        # --------- BÀI ĐĂNG ---------
        if search_type == 'posts':
            results = Post.objects.filter(
                Q(title__icontains=query) |
                Q(content__icontains=query)
            )

        # --------- CHỦ ĐỀ ---------
        elif search_type == 'topics':
            results = Topic.objects.filter(
                name__icontains=query
            )

        # --------- BÌNH LUẬN ---------
        elif search_type == 'comments':
            results = Comment.objects.filter(
                content__icontains=query
            )

        # --------- PHƯƠNG TIỆN ---------
        elif search_type == 'media':
            results = Post.objects.filter(
                media_file__isnull=False
            ).exclude(media_file='').filter(
                Q(title__icontains=query) |
                Q(content__icontains=query)
            )
        elif search_type == "users":
            results = User.objects.all()

            if query:
                results = results.filter(
                    Q(username__icontains=query) |
                    Q(first_name__icontains=query) |
                    Q(last_name__icontains=query))
        # ---------- SORT giống search_advanced ----------
        if results is not None:
            if sort == "newest":
                if search_type in ["posts", "media", "topics", "comments"]:
                    results = results.order_by("-created_at")

            elif sort == "oldest":
                if search_type in ["posts", "media", "topics", "comments"]:
                    results = results.order_by("created_at")

            elif sort == "popular":
                if search_type in ["posts", "media"]:
                    results = results.annotate(
                        score_value=F("upvotes_count") - F("downvotes_count")
                    ).order_by("-score_value")
                elif search_type == "topics":
                    results = results.annotate(
                        member_count=Count("members")
                    ).order_by("-member_count")
                # comments: để nguyên, không sort thêm

    return render(request, 'search_results.html', {
        'query': query,
        'results': results,
        'active_tab': search_type,
        'sort': sort,
    })


def search_advanced(request):
    keyword = request.GET.get('keyword', '')
    user = request.GET.get('user', '')
    before = request.GET.get('before', '')
    after = request.GET.get('after', '')
    topic = request.GET.get('topic', '')
    search_type = request.GET.get('type', 'posts')
    sort = request.GET.get('sort', '')
    topics = Topic.objects.all()

    results = None
    if keyword or user or before or after or topic:
        if search_type == 'posts':
            results = Post.objects.all()

            if keyword:
                results = results.filter(
                    Q(title__icontains=keyword) |
                    Q(content__icontains=keyword)
                )
            if user:
                results = results.filter(user__username__icontains=user)
            if before:
                results = results.filter(created_at__lte=before)
            if after:
                results = results.filter(created_at__gte=after)
            if topic:
                results = results.filter(topic_id=topic)


        elif search_type == 'topics':
            results = Topic.objects.all()
            if keyword:
                results = results.filter(name__icontains=keyword)




        elif search_type == 'comments':
            results = Comment.objects.all()
            if keyword:
                results = results.filter(content__icontains=keyword)
            if user:
                results = results.filter(user__username__icontains=user)


        elif search_type == 'media':
            # chỉ lấy post có media
            results = Post.objects.filter(
                media_file__isnull=False
            ).exclude(media_file='')

            if keyword:
                results = results.filter(
                    Q(title__icontains=keyword) |
                    Q(content__icontains=keyword)
                )
            if user:
                results = results.filter(user__username__icontains=user)
            if before:
                results = results.filter(created_at__lte=before)
            if after:
                results = results.filter(created_at__gte=after)
            if topic:
                results = results.filter(topic_id=topic)
        elif search_type == 'users':
            results = User.objects.all()

            if keyword:
                results = results.filter(
                    Q(username__icontains=keyword) |
                    Q(first_name__icontains=keyword) |
                    Q(last_name__icontains=keyword)
                )
        if results is not None:
            if sort == "newest":
                if search_type in ["posts", "media", "topics", "comments"]:
                    results = results.order_by("-created_at")


            elif sort == "oldest":
                if search_type in ["posts", "media", "topics", "comments"]:
                    results = results.order_by("created_at")


            elif sort == "popular":
                if search_type in ["posts", "media"]:
                    results = results.annotate(
                        score_value=F("upvotes_count") - F("downvotes_count")
                    ).order_by("-score_value")
                elif search_type == "topics":
                    results = results.annotate(
                        member_count=Count("members")
                    ).order_by("-member_count")

    return render(request, 'search_advanced.html', {
        'results': results,
        'active_tab': search_type,
        'keyword': keyword,
        'user': user,
        'before': before,
        'after': after,
        'topic': topic,
        'topics': topics,
        'sort': sort,
    })


def login(request):
    return render(request, "login.html")


@login_required
def profile_view(request):
    user = request.user
    profile, created = UserProfile.objects.get_or_create(user=user)
    current_tab = request.GET.get("tab", "overview")
    all_user_posts = Post.objects.filter(user=user).order_by("-created_at")
    published_posts = all_user_posts.filter(is_draft=False)
    draft_posts = all_user_posts.filter(is_draft=True)
    media_posts = Post.objects.filter(
        user=user
    ).exclude(media_file__exact='').exclude(media_file__isnull=True).order_by('-created_at')

    total_posts = published_posts.count()  # Chỉ đếm các bài đã đăng
    total_comments = Comment.objects.filter(user=user).count()
    total_upvotes = (
            Post.objects.filter(user=user, is_draft=False).aggregate(total=Sum("upvotes_count"))["total"]
            or 0
    )
    total_topics= user.joined_topics.count()
    top_posts = (Post.objects.filter(user=user)
    .order_by("-upvotes_count", "-created_at")[:3]
    )
    all_joined_topics = user.joined_topics.all().order_by('-created_at')  # Danh sách đầy đủ
    has_more_topics = all_joined_topics.count() > 5  # Logic xem thêm
    recent_comments = (
        Comment.objects.filter(user=user)
        .select_related("post")
        .order_by("-created_at")[:3]
    )

    if request.method == "POST":
        if "avatar_url" in request.FILES:
            profile.avatar_url = request.FILES["avatar_url"]
            profile.save()
            messages.success(request, "Avatar updated successfully!")
            profile_url = reverse("profile")
            return redirect(f"{profile_url}?tab={current_tab}")


        elif "cover_image" in request.FILES:
            profile.cover_image = request.FILES["cover_image"]
            profile.save()
            messages.success(request, "Cover photo updated successfully!")
            profile_url = reverse("profile")
            return redirect(f"{profile_url}?tab={current_tab}")


        elif "bio" in request.POST:
            profile.bio = request.POST.get("bio", "").strip()
            profile.save()
            messages.success(request, "Bio updated successfully!")
            profile_url = reverse("profile")
            return redirect(f"{profile_url}?tab={current_tab}")

    user_comments = Comment.objects.filter(user=user).order_by("-created_at")
    saved_posts = (
        Post.objects
        .filter(saved_by__user=user)
        .order_by("-saved_by__created_at")
    )
    saved_posts_ids = list(saved_posts.values_list("id", flat=True))
    history_qs = PostViewHistory.objects.filter(user=user).select_related("post")

    history_date_str = request.GET.get("history_date")
    if history_date_str:
        try:
            day = datetime.strptime(history_date_str, "%Y-%m-%d").date()
            history_qs = history_qs.filter(viewed_at__date=day)
        except ValueError:
            pass

    history_posts = history_qs.order_by("-viewed_at")
    upvoted_posts = Post.objects.filter(votes__user=user, votes__value=1).annotate(
        voted_at=F('votes__created_at')
    ).order_by('-voted_at')
    downvoted_posts = Post.objects.filter(votes__user=user, votes__value=-1).annotate(
        voted_at=F('votes__created_at')
    ).order_by('-voted_at')
    context = {
        "user": user,
        "profile": profile,
        "avatar_url": profile.avatar_url.url
        if profile.avatar_url
        else "/media/avatars/default.png",
        "published_posts": published_posts,
        "draft_posts": draft_posts,
        "media_posts": media_posts,

        "user_comments": user_comments,
        "saved_posts": saved_posts,
        "saved_posts_ids": saved_posts_ids,
        "history_posts": history_posts,
        "upvoted_posts": upvoted_posts,
        "downvoted_posts": downvoted_posts,
        "followers_count": 0,
        "topics_count": total_topics,
        "posts_count": total_posts,
        "upvotes_count": upvoted_posts.count(),
        "total_posts": total_posts,
        "total_comments": total_comments,
        "total_upvotes": total_upvotes,
        "top_posts": top_posts,
        "recent_comments": recent_comments,
        "all_joined_topics": all_joined_topics,
        "has_more_topics": has_more_topics,
        "topics_remaining": max(0, total_topics - 5),
        "active_tab": current_tab,
    }

    return render(request, "profile.html", context)


# -------CHỦ ĐỀ--------
@login_required
def create_topic(request):
    if request.method == "POST":
        name = request.POST.get("name")
        description = request.POST.get("description")
        banner = request.FILES.get("banner")
        logo = request.FILES.get("logo")
        if Topic.objects.filter(name__iexact=name).exists():
            messages.error(request, "Tên topic đã tồn tại!")
            return redirect("create_topic")
        topic = Topic.objects.create(
            name=name,
            description=description,
            created_by=request.user,
            banner=banner,
            logo=logo,
        )
        topic.members.add(request.user)
        return redirect("topic_detail", topic_id=topic.topic_id)
    return render(request, "create_topic.html")


def check_topic_name(request):
    name = request.GET.get("name", "").strip()
    response_data = {"exists": False}
    if not name:
        return JsonResponse(response_data)
    if Topic.objects.filter(name__iexact=name).exists():
        response_data["exists"] = True
    return JsonResponse(response_data)


@login_required
def topic_detail(request, topic_id):
    topic = get_object_or_404(Topic, topic_id=topic_id)
    posts = Post.objects.filter(topic=topic, is_draft=False).order_by('-created_at')
    is_member = request.user in topic.members.all()
    if request.method == "POST":
        if is_member:
            topic.members.remove(request.user)
        else:
            topic.members.add(request.user)
        return redirect("topic_detail", topic_id=topic.topic_id)
    saved_status = {}
    for p in posts:
        p.is_saved = SavedPost.objects.filter(user=request.user, post=p).exists()
    return render(request, 'topic_detail.html', {
        'topic': topic,
        'posts': posts,
        'is_member': is_member,
        'saved_status': saved_status
    })


@login_required
def edit_topic(request, topic_id):
    topic = get_object_or_404(Topic, topic_id=topic_id)
    if request.user != topic.created_by:
        return HttpResponse("403 - Không có quyền chỉnh sửa", status=403)
    if request.method == "POST":
        form = TopicForm(request.POST, request.FILES, instance=topic)
        if form.is_valid():
            form.save()
            return redirect('topic_detail', topic_id=topic_id)
    else:
        form = TopicForm(instance=topic)
    return render(request, "edit_topic.html", {
        'form': form,
        'topic': topic
    })


@login_required
def delete_topic(request, topic_id):
    topic = get_object_or_404(Topic, topic_id=topic_id)
    if request.user != topic.created_by:
        return HttpResponse("403 - Không có quyền xoá", status=403)
    if request.method == "POST":
        topic.delete()
        messages.success(request, "Topic đã được xoá thành công!")
        return redirect("topic_list")
    return HttpResponseBadRequest("Invalid request")


def topic_list(request):
    topics = Topic.objects.all()
    return render(request, 'topic_list.html', {'topics': topics})


@login_required
def delete_post(request, post_id):
    post = get_object_or_404(Post, id=post_id, user=request.user)
    topic_id = post.topic.topic_id
    post.delete()
    messages.success(request, "Bài viết đã được xóa.")
    return redirect('topic_detail', topic_id=topic_id)


@login_required
def edit_post(request, post_id):
    post = get_object_or_404(Post, id=post_id, user=request.user)
    # Lưu lại topic ID trước khi submit để đảm bảo chuyển hướng đúng
    topic_id_before_save = post.topic.topic_id

    if request.method == "POST":
        form = PostForm(request.POST, request.FILES, instance=post)

        # 🔑 Lấy hành động submit: 'publish' hoặc 'save' (mặc định)
        action_type = request.POST.get('action_type', 'save')

        if form.is_valid():
            updated_post = form.save(commit=False)

            # --- XỬ LÝ HÀNH ĐỘNG PUBLISH (ĐĂNG BÀI) ---
            if action_type == 'publish' and updated_post.is_draft:
                # Nếu đang là nháp và người dùng chọn Đăng bài
                updated_post.is_draft = False
                updated_post.created_at = timezone.now()  # Đặt lại thời gian tạo/hiển thị
                updated_post.published_at = timezone.now()  # Đặt thời gian đăng chính thức
                messages.success(request, "🎉 Bài viết đã được đăng công khai!")

                updated_post.save()
                # Chuyển hướng về trang chi tiết chủ đề
                return redirect('topic_detail', topic_id=topic_id_before_save)

            # --- XỬ LÝ HÀNH ĐỘNG SAVE (LƯU) ---
            # Giữ nguyên community (khóa field trong form)
            updated_post.topic = post.topic
            updated_post.save()

            messages.success(request, "✅ Bài viết đã được cập nhật thành công!")

            # 🔑 ĐIỀU CHỈNH CHUYỂN HƯỚNG KHI LƯU NHÁP
            if updated_post.is_draft:
                # Nếu người dùng nhấn 'Lưu thay đổi' và nó vẫn là nháp
                return redirect('drafts_list')
            else:
                # Nếu là bài đã đăng và được lưu
                return redirect('topic_detail', topic_id=topic_id_before_save)
        else:
            print("FORM ERROR:", form.errors)  # Giữ nguyên print lỗi

    else:
        form = PostForm(instance=post)

    return render(request, 'edit_post.html', {'form': form, 'post': post})


MAX_VOTES_PER_DAY = 100
SPAM_IP_THRESHOLD = 10
SPAM_TIME_WINDOW_HOURS = 1


@login_required
def vote_post(request, post_id):
    if request.method != 'POST':
        return HttpResponseBadRequest('Invalid method')

    post = get_object_or_404(Post, id=post_id)

    value = request.POST.get('value')  # 'up' hoặc 'down'
    if value not in ['up', 'down']:
        return HttpResponseBadRequest('Invalid vote value')

    vote_value = PostVote.UPVOTE if value == 'up' else PostVote.DOWNVOTE
    try:
        vote = PostVote.objects.get(user=request.user, post=post)
        if vote.value == vote_value:
            vote.delete()
        else:
            vote.value = vote_value
            vote.save()
    except PostVote.DoesNotExist:
        PostVote.objects.create(
            user=request.user,
            post=post,
            value=vote_value,
        )
    counts = post.votes.aggregate(
        up=Count('id', filter=Q(value=PostVote.UPVOTE)),
        down=Count('id', filter=Q(value=PostVote.DOWNVOTE)),
    )

    post.upvotes_count = counts['up'] or 0
    post.downvotes_count = counts['down'] or 0
    post.save(update_fields=['upvotes_count', 'downvotes_count'])

    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({
            'upvotes': post.upvotes_count,
            'downvotes': post.downvotes_count,
        })

    return redirect(request.META.get('HTTP_REFERER', 'home'))


def trending_partial(request):
    posts = (
        Post.objects.filter(upvotes_count__gt=0)
        .order_by('-upvotes_count', '-created_at')[:5]
    )
    return render(request, "partials/trending_partial.html", {"trending_posts": posts})


@login_required
def report_post(request, post_id):
    """
    Người dùng gửi báo cáo cho 1 bài viết.
    Lưu vào PostReport để admin xử lý trong Django admin.
    """
    if request.method != "POST":
        return HttpResponseBadRequest("Invalid method")

    post = get_object_or_404(Post, id=post_id)

    reason = request.POST.get("reason")
    detail = request.POST.get("detail", "").strip()
    valid_reasons = dict(PostReport.Reason.choices).keys()
    if reason not in valid_reasons:
        messages.error(request, "Lý do báo cáo không hợp lệ.")
        return redirect(request.META.get("HTTP_REFERER", "home"))
    PostReport.objects.create(
        post=post,
        reporter=request.user,
        reason=reason,
        detail=detail,
    )
    post.is_flagged = True
    if not post.flagged_reason:
        post.flagged_reason = "Bị người dùng báo cáo."
    post.save(update_fields=["is_flagged", "flagged_reason"])
    messages.success(request, "✅ Báo cáo của bạn đã được gửi. Cảm ơn bạn đã đóng góp!")

    return redirect(request.META.get("HTTP_REFERER", "home"))


def quytac(request):
    return render(request, 'quytac.html')


@login_required
def post_detail(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    comments = post.comments.filter(parent__isnull=True).order_by('-created_at')
    PostViewHistory.objects.update_or_create(
        user=request.user,
        post=post,
        defaults={"viewed_at": timezone.now()},
    )

    if request.method == "POST":
        content = request.POST.get("content", "").strip()
        parent_id = request.POST.get("parent_id")  # 👈 lấy parent nếu có

        if content:
            parent = None
            if parent_id:
                parent = Comment.objects.filter(id=parent_id, post=post).first()

            Comment.objects.create(
                post=post,
                user=request.user,
                content=content,
                parent=parent
            )

        return redirect(f"{request.path}#comments")

    return render(request, "post_detail.html", {
        "post": post,
        "comments": comments,
    })


@login_required
def create_post(request):
    topic_id = request.GET.get('topic')
    topic = None
    if topic_id:
        topic = get_object_or_404(Topic, topic_id=topic_id)

    if request.method == 'POST':
        form = PostForm(request.POST, request.FILES)

        # 🔑 LẤY HÀNH ĐỘNG SUBMIT (mặc định là 'publish')
        action_type = request.POST.get('action_type', 'publish')

        if form.is_valid():
            post = form.save(commit=False)
            post.user = request.user

            # Xử lý community (Giữ nguyên logic cũ)
            if topic:
                post.topic = topic
            elif form.cleaned_data.get('topic'):
                post.topic = form.cleaned_data['topic']

            # 💥 XỬ LÝ TRẠNG THÁI IS_DRAFT VÀ XÁC ĐỊNH REDIRECT
            if action_type == 'draft':
                post.is_draft = True  # Lưu dưới dạng nháp

                # 🔑 CẬP NHẬT: Đặt created_at về thời gian hiện tại khi lưu nháp
                # Điều này giúp bản nháp lên đầu danh sách nháp (sắp xếp theo created_at)
                post.created_at = timezone.now()

                messages.success(request, "📝 Bài viết đã được lưu nháp thành công!")
                redirect_name = 'drafts_list'  # ✅ Sửa: Chuyển hướng về danh sách nháp

            else:  # action_type == 'publish'
                post.is_draft = False  # Đăng bài
                # Cần cập nhật thời gian đăng chính thức
                post.published_at = timezone.now()
                post.created_at = timezone.now()
                messages.success(request, "✅ Bài viết đã được đăng thành công!")
                redirect_name = 'topic_detail'  # Chuyển hướng về cộng đồng

            post.save()

            # 💥 XỬ LÝ ĐIỀU HƯỚNG CUỐI CÙNG
            if post.topic and redirect_name == 'topic_detail':
                return redirect(redirect_name, topic_id=post.topic.topic_id)
            elif redirect_name == 'drafts_list':  # ✅ Thêm điều kiện cho drafts_list
                return redirect('drafts_list')
            elif redirect_name == 'profile':
                return redirect('profile')
            else:
                return redirect('home')  # Fallback về trang chủ

        else:
            # Nếu form không hợp lệ, nó sẽ render lại form với lỗi.
            messages.error(request, " Dữ liệu không hợp lệ, vui lòng kiểm tra lại.")
            # Code sẽ rơi xuống return render cuối cùng với biến 'form' chứa lỗi.

    else:  # Xử lý GET request
        initial_data = {}
        if topic:
            initial_data['topic'] = topic
            form = PostForm(initial=initial_data)
            form.fields['topic'].disabled = True  # khóa dropdown khi vào từ cộng đồng
        else:
            form = PostForm()

    return render(request, 'create_post.html',
                  {'form': form, 'topic': topic})



@login_required
def update_comment(request, comment_id):
    comment = get_object_or_404(Comment, id=comment_id)
    if comment.user != request.user:
        return HttpResponse("Bạn không có quyền sửa bình luận này.", status=403)
    if request.method == "POST":
        new_content = request.POST.get("content", "").strip()
        if new_content:
            comment.content = new_content
            comment.save()

    return redirect(f"/posts/{comment.post.id}/#comments")


@login_required
def edit_comment(request, comment_id):
    comment = get_object_or_404(Comment, id=comment_id)
    if comment.user != request.user:
        return HttpResponse("Bạn không có quyền sửa bình luận này.", status=403)
    if request.method == "POST":
        new_content = request.POST.get("content", "").strip()
        if new_content:
            comment.content = new_content
            comment.save()
        return redirect(f"/posts/{comment.post.id}/#comments")
    return render(request, "edit_comment.html", {"comment": comment})


@login_required
def delete_comment(request, comment_id):
    comment = get_object_or_404(Comment, id=comment_id)

    if comment.user != request.user:
        return HttpResponse("Bạn không có quyền xoá bình luận này.", status=403)

    post_id = comment.post.id
    comment.delete()
    return redirect(f"/posts/{post_id}/#comments")


@login_required

def contact_view(request):
    if request.method == "POST":
        name = request.POST.get("name", "")
        email = request.POST.get("email", "")
        subject = request.POST.get("subject", "").strip()
        message = request.POST.get("message", "")

        if not name or not email or not message:
            messages.error(request, "Vui lòng điền đầy đủ thông tin.")
            return redirect("contact")

        send_mail(
            subject=f"[Contact] Tin nhắn từ {name}",
            message=f"Email: {email}\n\nNội dung:\n{message}",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[settings.DEFAULT_FROM_EMAIL],
        )

        messages.success(request, "Tin nhắn của bạn đã được gửi thành công!")
        return redirect("contact")

    return render(request, "contact.html")


@login_required
def delete_post_media(request, post_id):
    post = get_object_or_404(Post, id=post_id, user=request.user)
    if request.method == 'POST':
        if post.media_file:
            if os.path.isfile(post.media_file.path):
                os.remove(post.media_file.path)
            post.media_file = None
            post.save()
            messages.success(request, "Ảnh đã được xóa khỏi bài viết.")
        else:
            messages.warning(request, "Bài viết không có ảnh để xóa.")

        if post.topic:
            return redirect('topic_detail', topic_id=post.topic.topic_id)
        return redirect('post_detail', post_id=post.id)
    return redirect('post_detail', post_id=post.id)


@login_required
def drafts_list_view(request):
    """
    Hiển thị danh sách tất cả các bài viết nháp của người dùng hiện tại.
    """
    # Lấy tất cả bài viết của user hiện tại có is_draft=True
    draft_posts = Post.objects.filter(
        user=request.user,
        is_draft=True
    ).select_related('topic').order_by('-created_at') # Sắp xếp theo ngày tạo mới nhất

    context = {
        'draft_posts': draft_posts,
    }

    # Render template mới 'drafts.html'
    return render(request, 'drafts.html', context)


@login_required
def delete_draft(request, post_id):
    """
    Xóa một bản nháp vĩnh viễn (chỉ cho phép nếu is_draft=True).
    """
    # Lấy bài viết, đảm bảo nó là của người dùng hiện tại VÀ là bản nháp
    draft = get_object_or_404(Post, id=post_id, user=request.user, is_draft=True)

    # Xóa file media vật lý nếu có
    if draft.media_file:
        file_path = draft.media_file.path
        if os.path.exists(file_path):
            os.remove(file_path)

    draft.delete()
    messages.success(request, "🗑️ Bản nháp đã được xóa vĩnh viễn.")

    # Chuyển hướng người dùng về trang danh sách nháp
    return redirect('drafts_list')


@login_required
def publish_draft(request, post_id):
    if request.method == 'POST':
        post = get_object_or_404(Post, id=post_id, user=request.user, is_draft=True)

        post.is_draft = False
        post.published_at = timezone.now()
        post.created_at = timezone.now()

        post.save()

        messages.success(request, "🎉 Bài viết đã được đăng công khai!")
        return redirect('topic_detail', topic_id=post.topic.topic_id)
    return redirect('drafts_list')


@login_required
def delete_post_media(request, post_id):
    post = get_object_or_404(Post, id=post_id, user=request.user)  # Chỉ người tạo mới được xóa

    if request.method == 'POST':
        if post.media_file:
            if os.path.isfile(post.media_file.path):
                os.remove(post.media_file.path)

            post.media_file = None
            post.save()
            messages.success(request, "Ảnh đã được xóa khỏi bài viết.")
        else:
            messages.warning(request, "Bài viết không có ảnh để xóa.")

        return redirect('post_detail', post_id=post.id)
    return redirect('post_detail', post_id=post.id)


def trending_posts_view(request):
    trending_posts = (
        Post.objects
        .annotate(comments_count=Count('comments'))
        .annotate(
            hotness=F('upvotes_count') + F('comments_count') * 0.5
        )
        .order_by('-hotness')[:20]
    )

    return render(request, 'trending_posts.html', {'posts': trending_posts})


def redirect_after_login(request):
    if not request.user.is_authenticated:
        return redirect('login')
    if request.user.is_staff:
        return redirect(reverse('admin:index'))
    else:
        return redirect('home')

