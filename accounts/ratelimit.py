from functools import wraps
from django.core.cache import cache
from django.http import HttpResponse


def limit_posts(limit=10, window=300):
    """Per-IP POST limit. Uses the per-process cache: replace before production."""
    def decorator(view):
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            if request.method == "POST":
                key = f"rl:{request.path}:{request.META.get('REMOTE_ADDR')}"
                cache.add(key, 0, window)
                if cache.incr(key) > limit:
                    return HttpResponse("Too many attempts. Wait a few minutes and try again.", status=429)
            return view(request, *args, **kwargs)
        return wrapped
    return decorator
