from django.urls import path

from . import views

app_name = "tickets"

urlpatterns = [
    path("", views.ticket_list, name="list"),
    path("categories/", views.categories, name="categories"),
    path("create/", views.ticket_create, name="create"),
    path("<int:pk>/", views.ticket_detail, name="detail"),
    path("<int:pk>/edit/", views.ticket_edit, name="edit"),
    path("<int:pk>/assign/", views.ticket_assign, name="assign"),
    path("<int:pk>/status/", views.ticket_status, name="status"),
    path("<int:pk>/comments/", views.ticket_comment, name="comment"),
    path("<int:pk>/attachments/", views.ticket_attach, name="attach"),
    path(
        "<int:pk>/attachments/<int:file_pk>/", views.ticket_download, name="download"
    ),
]
