from django.db.models import F
from talknest.models import Post   # đổi đúng tên app/models nếu khác

def trending_posts(request):
    """
    Trả về 5 bài có upvote cao nhất (trên toàn hệ thống),
    loại các bài đang bị đóng băng.
    Biến trả về: trending_posts -> dùng được ở mọi template.
    """
    posts = (
        Post.objects
        .filter( upvotes_count__gt=0)
        .order_by('-upvotes_count', '-created_at')[:5]
    )
    return {"trending_posts": posts}
