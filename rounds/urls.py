from django.urls import path
from judging.views import submit
from . import views

urlpatterns = [
    path("", views.lobby, name="lobby"),
    path("results/<int:pk>/", views.results, name="results"),
    path("<int:mode>/", views.lane, name="lane"),
    path("<int:mode>/join/", views.join, name="join"),
    path("<int:mode>/submit/<int:problem_id>/", submit, name="submit"),
    path("<int:mode>/state/", views.lane_state, name="lane_state"),
]
