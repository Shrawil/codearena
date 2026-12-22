from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from rounds.models import MODES, Round, Stats
from rounds.services import current_round
from rounds.streaks import current_streak, missed_days, use_saves
from .forms import RegisterForm, UsernameForm
from .models import User
from .ratelimit import limit_posts


@limit_posts()
def register(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = RegisterForm(request.POST or None)
    if form.is_valid():
        login(request, form.save())
        return redirect("username")
    return render(request, "accounts/form.html", {"form": form, "title": "Create your account", "button": "Create account"})


@login_required
def username(request):
    form = UsernameForm(request.POST or None, instance=User.objects.get(pk=request.user.pk))
    if form.is_valid():
        form.save()
        messages.success(request, "Username saved.")
        return redirect("dashboard")
    return render(request, "accounts/form.html", {"form": form, "title": "Choose your username", "button": "Save username"})


@login_required
def dashboard(request):
    for mode in MODES:
        current_round(mode)  # close expired rounds so figures are up to date
    stats, _ = Stats.objects.get_or_create(user=request.user)
    missed = missed_days(stats)
    return render(request, "accounts/dashboard.html", {
        "now": timezone.localtime(), "stats": stats, "streak": current_streak(stats),
        "missed": missed if 0 < missed <= stats.saves else 0,
        "recent": Round.objects.filter(status="finished", participants__user=request.user).order_by("-pk")[:5]})


@login_required
@require_POST
def cover(request):
    if use_saves(request.user):
        messages.success(request, "Missed days covered.")
    return redirect("dashboard")
