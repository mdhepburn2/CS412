# File: urls.py
# Author: Matthew Hepburn, 12/3/2026
# Description: urls file that tells http request what views file to use for musicbox

from django.urls import path
from django.conf import settings
from . import views
from .views import *

from django.contrib.auth import views as auth_views

urlpatterns = [
    path('', HomeView.as_view(), name='musicbox_home'),
    path('search/', SearchView.as_view(), name='musicbox_search'),
    path('search/albums.json', AlbumSearchJSONView.as_view(), name='album_search_json'),
    path('album/<int:id>', AlbumDetailView.as_view(), name='show_album'),
    path('album/<int:id>/review', ReviewCreateView.as_view(), name='create_review'),
    path('review/<int:pk>', ReviewDetailView.as_view(), name='show_review'),
    path('review/<int:pk>/update', ReviewUpdateView.as_view(), name='update_review'),
    path('review/<int:pk>/delete', ReviewDeleteView.as_view(), name='delete_review'),
    path('profile/', UserProfileView.as_view(), name='musicbox_user_profile'),
    path('profile/update', UpdateProfileView.as_view(), name='musicbox_update_profile'),
    path('profile/<int:pk>', ProfileDetailView.as_view(), name='musicbox_profile'),
    path('profile/<int:pk>/stats', ProfileStatsView.as_view(), name='musicbox_profile_stats'),
    path('profile/<int:pk>/follow', NewFollowView.as_view(), name='musicbox_follow'),
    path('profile/<int:pk>/unfollow', DeleteFollowView.as_view(), name='musicbox_unfollow'),

    # auth urls (prefixed so they don't clash with mini_insta's login/logout)
    path('login/', auth_views.LoginView.as_view(template_name='musicbox/login.html'), name='musicbox_login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='musicbox_home'), name='musicbox_logout'),
    path('create_profile/', CreateProfileView.as_view(), name='musicbox_create_profile'),
]
