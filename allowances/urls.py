from django.urls import path

from . import views

app_name = "allowances"

urlpatterns = [
    path("", views.record_list, name="list"),
    path("new/", views.record_create, name="create"),
    path("lookup/", views.record_lookup, name="lookup"),
    path("billing/", views.billing_dashboard, name="billing_dashboard"),
    path("billing/new/", views.billing_create, name="billing_create"),
    path("billing/<int:pk>/edit/", views.billing_update, name="billing_update"),
    path("notifications/", views.notification_list, name="notifications"),
    path("notifications/read-all/", views.notification_mark_all_read, name="notifications_read_all"),
    path("notifications/<int:pk>/read/", views.notification_mark_read, name="notification_read"),
    path("<int:pk>/", views.record_detail, name="detail"),
    path("<int:pk>/edit/", views.record_update, name="update"),
    path("<int:pk>/delete/", views.record_delete, name="delete"),
]
