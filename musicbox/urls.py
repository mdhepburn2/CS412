from django.urls import path
from django.conf import settings
from . import views
from .views import *

from django.contrib.auth import views as auth_views

urlpatterns = [
    path('search/', SearchView.as_view(), name='search')
]