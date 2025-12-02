from django.urls import path
from . import views

urlpatterns = [
    path("", views.notification_list, name="notifications_list"),
    path("<int:pk>/read/", views.notification_read, name="notification_read"),
    path("<int:pk>/delete/", views.notification_delete, name="notification_delete"),
    path("api/mark-all-read/", views.mark_all_read_api, name="api_notifications_mark_all"),
    path("api/unread-count/", views.unread_count_api, name="api_notifications_unread_count"),
]


