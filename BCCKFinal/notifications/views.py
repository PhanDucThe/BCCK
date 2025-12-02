from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import JsonResponse, HttpResponseRedirect
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from .models import Notification
from django.shortcuts import redirect

@login_required
def notification_list(request):
    qs = Notification.objects.filter(recipient=request.user).select_related("actor")
    # ✨ Lọc theo tham số type=? trên URL
    notif_type = request.GET.get("type")

    if notif_type in ["upvoted", "downvoted", "commented", "saved", "mentioned"]:
        qs = qs.filter(verb=notif_type)

    page = Paginator(qs.order_by("-created_at"), 8).get_page(request.GET.get("page"))

    return render(request, "notifications/list.html", {
        "page_obj": page,
        "notif_type": notif_type,
    })

@login_required
def notification_read(request, pk):
    n = get_object_or_404(Notification, pk=pk, recipient=request.user)
    if not n.read_at:
        n.read_at = timezone.now()
        n.save(update_fields=["read_at"])
    return HttpResponseRedirect(request.GET.get("next") or n.url or "/notifications/")
@login_required
def mark_all_read_api(request):
    if request.method != "POST":
        return JsonResponse({"ok": False}, status=400)
    Notification.objects.filter(recipient=request.user, read_at__isnull=True).update(read_at=timezone.now())
    return JsonResponse({"ok": True})

@login_required
def unread_count_api(request):
    c = Notification.objects.filter(recipient=request.user, read_at__isnull=True).count()
    return JsonResponse({"count": c})

@login_required
def notification_delete(request, pk):
    n = get_object_or_404(Notification, pk=pk, recipient=request.user)

    if request.method == "POST":
        n.delete()
        # Nếu xóa bằng AJAX thì trả JSON, còn không thì redirect về danh sách
        if request.headers.get("x-requested-with") == "XMLHttpRequest":
            return JsonResponse({"ok": True})
        return redirect("notifications_list")

    # Nếu ai đó GET vào link này thì cứ đưa về danh sách
    return redirect("notifications_list")