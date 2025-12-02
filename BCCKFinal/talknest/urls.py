from django.urls import path, include
from talknest import views
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin, auth
from django.contrib.auth import views as auth_views
from talknest.views import redirect_after_login
from .views import save_post


urlpatterns = [
    path('', views.home, name='home'),
    path('about/', views.about, name='about'),
    path('search/', views.search_results, name='search_results'),
    path('search_advanced/', views.search_advanced, name='search_advanced'),
    path('register/', views.register, name='register'),
    #path('accounts/', include('allauth.urls')),
    path('login/', auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    #path( 'login/', auth_views.LoginView.as_view(  template_name='registration/login.html'),  name='login' ),
    path('redirect-user/', redirect_after_login, name='login_redirect_resolver'),
    path('topics/', views.topic_list, name='topic_list'),
    path('topics/create/', views.create_topic, name='create_topic'),
    path('topics/<int:topic_id>/', views.topic_detail, name='topic_detail'),
    path('topics/<int:topic_id>/edit/', views.edit_topic, name='edit_topic'),
    path('topics/<int:topic_id>/delete/', views.delete_topic, name='delete_topic'),
    path("ajax/check-topic/", views.check_topic_name, name="check_topic_name"),
    path('profile/', views.profile_view, name='profile'),
    path('create/', views.create_post, name='create_post'),
    path('posts/<int:post_id>/edit/', views.edit_post, name='edit_post'),
    path('posts/<int:post_id>/delete/', views.delete_post, name='delete_post'),
    path('posts/<int:post_id>/vote/', views.vote_post, name='vote_post'),
    path('posts/<int:post_id>/report/', views.report_post, name='report_post'),
    path("trending-partial/", views.trending_partial, name="trending_partial"),
    path('quytac/', views.quytac, name='quytac'),
    path('posts/<int:post_id>/', views.post_detail, name='post_detail'),
    path("accounts/", include("django.contrib.auth.urls")),
    path("accounts/password_reset/done/",auth.views.PasswordResetDoneView.as_view(),name="password_reset_done",),
    path("accounts/reset/done/", auth.views.PasswordResetCompleteView.as_view(),name="password_reset_complete",),
    path("logout/", views.logout_view, name="logout"),
    path("save-post/<int:post_id>/", views.toggle_save_post, name="save_post"),
    path("comments/<int:comment_id>/update/", views.comment_update, name="comment_update"),
    path("comments/<int:comment_id>/delete/", views.comment_delete, name="comment_delete"),
    path("comments/<int:comment_id>/edit/", views.edit_comment, name="edit_comment"),
    path("comments/<int:comment_id>/delete/", views.delete_comment, name="delete_comment"),
    path("comments/<int:comment_id>/update/", views.update_comment, name="update_comment"),
    path('contact/', views.contact_view, name='contact'),
    path('drafts/', views.drafts_list_view, name='drafts_list'),
    path('drafts/<int:post_id>/delete/', views.delete_draft, name='delete_draft'),
    path('posts/<int:post_id>/delete-media/', views.delete_post_media, name='delete_post_media'),
    path('posts/<int:post_id>/delete_media/', views.delete_post_media, name='delete_post_media'),
    path('trending/', views.trending_posts_view, name='trending_posts'),
    path('drafts/<int:post_id>/publish/', views.publish_draft, name='publish_draft'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
