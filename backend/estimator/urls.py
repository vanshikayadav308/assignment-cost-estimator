from django.urls import path

from . import views

urlpatterns = [
    path("", views.index, name="index"),
    path("api/defaults/", views.defaults, name="defaults"),
    path("api/estimate/", views.estimate, name="estimate"),
    path("api/immigration/", views.immigration, name="immigration"),
]
