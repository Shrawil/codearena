from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import Http404, JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from . import services
from .models import MODES


def check(mode):
    if mode not in MODES:
        raise Http404


def state(round_, user):
    left = max(0, int((round_.ends_at - timezone.now()).total_seconds())) if round_.ends_at else None
    return {"round": round_.pk, "status": round_.status, "players": round_.participants.count(),
            "left": left, "joined": round_.participants.filter(user=user, active=True).exists()}


@login_required
def lobby(request):
    lanes = [{"mode": m, "count": c, **state(services.current_round(m), request.user)} for m, c in MODES.items()]
    return render(request, "rounds/lobby.html", {"lanes": lanes})


@login_required
@require_POST
def join(request, mode):
    check(mode)
    try:
        services.join(request.user, mode)
    except services.CannotJoin as error:
        messages.error(request, str(error))
        return redirect("lobby")
    return redirect("lane", mode=mode)


@login_required
def lane(request, mode):
    check(mode)
    round_ = services.current_round(mode)
    info = state(round_, request.user)
    # Problems are only sent to participants of a running round; test cases are never sent.
    problems = round_.problems.all() if info["joined"] and round_.status == "running" else []
    return render(request, "rounds/lane.html", {"mode": mode, "info": info, "problems": problems})


@login_required
@transaction.atomic
def lane_state(request, mode):
    check(mode)
    round_ = services.open_round(mode)
    round_.participants.filter(user=request.user, active=True).update(last_seen=timezone.now())
    return JsonResponse(state(services.current_round(mode), request.user))
