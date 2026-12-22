from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect
from django.views.decorators.http import require_POST
from accounts.ratelimit import limit_posts
from . import services


@login_required
@require_POST
@limit_posts(limit=30, window=60)
def submit(request, mode, problem_id):
    try:
        sub = services.submit(request.user, mode, problem_id, request.POST.get("code", "").replace("\r\n", "\n"))
        if sub.verdict == sub.Verdict.PENDING:
            messages.success(request, "Submission received. Judging…")
        elif sub.verdict == sub.Verdict.AC:
            messages.success(request, f"{sub.get_verdict_display()}!")
        else:
            messages.error(request, sub.get_verdict_display())
    except services.Rejected as error:
        messages.error(request, str(error))
    return redirect("lane", mode=mode)
