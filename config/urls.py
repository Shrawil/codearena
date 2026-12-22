from django.contrib import admin
from django.contrib.auth.views import LoginView, LogoutView
from django.urls import include, path
from accounts import views
from accounts.forms import LoginForm
from accounts.ratelimit import limit_posts

login_view = LoginView.as_view(template_name="accounts/form.html", authentication_form=LoginForm,
                               extra_context={"title": "Log in", "button": "Log in"})

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("rounds/", include("rounds.urls")),
    path("streak/cover/", views.cover, name="cover"),
    path("register/", views.register, name="register"),
    path("username/", views.username, name="username"),
    path("login/", limit_posts()(login_view), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("admin/login/", limit_posts()(admin.site.login)),
    path("admin/", admin.site.urls),
]
