from django.urls import path
from . import views

urlpatterns = [
    path("", views.lobby, name="lobby"),
    path("<int:mode>/", views.lane, name="lane"),
    path("<int:mode>/join/", views.join, name="join"),
    path("<int:mode>/state/", views.lane_state, name="lane_state"),
]
