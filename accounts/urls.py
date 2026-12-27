from django.contrib.auth import views as auth_views
from django.urls import path, reverse_lazy

from .views import RegisterView

app_name = "accounts"

urlpatterns = [
    path("register/", RegisterView.as_view(), name="register"),
    path(
        "login/",
        auth_views.LoginView.as_view(
            template_name="accounts/form.html",
            redirect_authenticated_user=True,
            extra_context={"heading": "Вход", "button": "Войти", "show_register": True},
        ),
        name="login",
    ),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path(
        "password-change/",
        auth_views.PasswordChangeView.as_view(
            template_name="accounts/form.html",
            success_url=reverse_lazy("home"),
            extra_context={"heading": "Смена пароля", "button": "Сохранить"},
        ),
        name="password_change",
    ),
]
