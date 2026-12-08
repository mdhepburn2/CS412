# File: views.py
# Author: Matthew Hepburn, 12/3/2026
# Description: views file that renders pages for musicbox and looks up albums from the deezer api

from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import *
from .models import *
from .forms import *
from django.http import Http404
from django.urls import reverse
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login
from datetime import timedelta
from django.utils import timezone
from django.db.models import Count, Q

import json
from urllib.parse import urlencode
from urllib.request import urlopen
from urllib.error import URLError

DEEZER_API = 'https://api.deezer.com'

def search_albums(query):
    '''
    search the deezer api for albums matching a user input string
    returns a list of album dicts from deezer (empty list if nothing found or the request fails)
    '''
    
    if not query:
        return []
    query = query.strip()

    # urlencode escapes spaces and symbols in the user's query
    url = f'{DEEZER_API}/search/album?{urlencode({"q": query})}'

    try:
        with urlopen(url, timeout=5) as response:
            data = json.load(response)
    except (URLError, TimeoutError, json.JSONDecodeError):
        # network problem or bad response, treat as no results
        return []

    # deezer returns errors as a 200 response with an 'error' key
    if 'error' in data:
        return []

    return data.get('data', [])

def get_or_cache_album(id):
    '''checks db for album under id and creates it if needed'''
    album = Album.objects.filter(external_id=id).first()
    if album:
        return album

    try:
        with urlopen(f'{DEEZER_API}/album/{id}', timeout=5) as response:
            data = json.load(response)
    except (URLError, TimeoutError, json.JSONDecodeError):
        return None

    # deezer sends errors as a 200 with an 'error' key (e.g. bad id)
    if 'error' in data:
        return None

    genres = data.get('genres', {}).get('data', [])

    Album.objects.create(
        external_id=data['id'],
        title=data['title'],
        artist_name=data['artist']['name'],
        cover_url=data.get('cover_big', ''),
        release_date=data.get('release_date') or None,
        genre=genres[0]['name'] if genres else '',
    )

    # reload from the db so release_date is a real date instead of the api's string
    return Album.objects.get(external_id=id)

class MusicLRM(LoginRequiredMixin):
    '''subclass for repetitive methods of login required mixin'''

    def get_login_url(self):
        '''method to take user to login page if not signed in'''
        return reverse('musicbox_login')

    def get_user_profile(self):
        '''find the profile of a logged in user'''
        user = self.request.user
        profile = Profile.objects.get(user=user)
        return profile

# Create your views here.
class SearchView(TemplateView):
    '''view to search for an album from api'''
    template_name='musicbox/search.html'

    def get_context_data(self, **kwargs):
        '''add album results from deezer or matching profiles from the db, based on the dropdown'''
        context = super().get_context_data(**kwargs)
        query = self.request.GET.get('query', '').strip()
        search_type = self.request.GET.get('type', 'albums')

        context['query'] = query
        context['search_type'] = search_type

        if search_type == 'users':
            # profiles live in our own db, icontains is a case-insensitive "contains"
            if query:
                context['profiles'] = Profile.objects.filter(username__icontains=query).order_by('username')[:20]
        else:
            context['albums'] = search_albums(query)

        return context

class AlbumDetailView(DetailView):
    '''view to see a detailed album. checks db first and adds it if not there'''
    model = Album
    template_name = 'musicbox/show_album.html'
    context_object_name = 'album'

    def get_object(self, queryset = ...):
        '''get the album by its deezer id, caching it from the api if needed'''
        id = self.kwargs['id']
        album = get_or_cache_album(id)
        if album is None:
            raise Http404('Album not found')
        return album

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if self.request.user.is_authenticated:
            profile = Profile.objects.get(user=self.request.user)
            review = Review.objects.filter(album=context['album'],profile=profile).first()

            # what's in each of the user's top four slots, for the dropdown
            favorites = {f.position: f.album for f in profile.get_top_four()}
            context['top_four_slots'] = [{'position': p, 'album': favorites.get(p)} for p in range(1, 5)]
            context['in_top_four'] = context['album'] in favorites.values()
        else:
            review = None
        context['user_review'] = review
        return context
            

class ReviewCreateView(MusicLRM, CreateView):
    '''class to create a new review'''
    template_name = 'musicbox/review_form.html'
    model = Review
    form_class = CreateReviewForm

    def form_valid(self, form):
        '''attach the logged in user's profile and the album to the new review'''
        form.instance.profile = self.get_user_profile()

        id = self.kwargs.get('id')
        album = get_or_cache_album(id)
        form.instance.album = album

        response = super().form_valid(form)
        return response

class ReviewUpdateView(MusicLRM, UpdateView):
    '''class to update a review'''
    template_name = 'musicbox/review_update.html'
    model = Review
    form_class = UpdateReviewForm
    
    def get_queryset(self):
        '''only look at the logged in user's reviews, so anyone else gets a 404'''
        return Review.objects.filter(profile__user=self.request.user)

class ReviewDeleteView(MusicLRM, DeleteView):
    '''class to delete a review, only for the user who wrote it'''
    template_name = 'musicbox/review_delete.html'
    model = Review
    context_object_name = 'review'

    def get_queryset(self):
        '''only look at the logged in user's reviews, so anyone else gets a 404'''
        return Review.objects.filter(profile__user=self.request.user)

    def get_success_url(self):
        '''go back to the album the review was for'''
        return reverse('show_album', kwargs={'id': self.object.album.external_id})

class ReviewDetailView(DetailView):
    '''class to show a review'''
    template_name = 'musicbox/review.html'
    model = Review
    context_object_name = 'review'

class CreateProfileView(CreateView):
    '''view to register a new user account and musicbox profile'''

    template_name = 'musicbox/create_profile_form.html'
    form_class = CreateProfileForm
    model = Profile

    def get_context_data(self, **kwargs):
        '''add the usercreationform to context'''
        context = super().get_context_data(**kwargs)
        context['ucform'] = UserCreationForm

        return context

    def form_valid(self, form):
        '''connect a newly created profile to user'''

        # reconstruct the user from post
        userform = UserCreationForm(self.request.POST)

        if userform.is_valid():
            user = userform.save()
            login(self.request, user, backend='django.contrib.auth.backends.ModelBackend')

            # add the user username to profile username so they match
            form.instance.username = user.username

            # add user to profile
            form.instance.user = user

            return super().form_valid(form)
        else:
            return self.form_invalid(form)

    def get_success_url(self):
        '''send the new user to the search page'''
        return reverse('musicbox_search')

class ProfileDetailView(DetailView):
    '''class to show a profile'''
    template_name = 'musicbox/show_profile.html'
    model = Profile
    context_object_name = 'profile'

class UserProfileView(MusicLRM, ProfileDetailView):
    '''class to show the logged in user's profile'''

    def get_object(self, queryset = ...):
        '''get the signed in user profile as the object'''
        profile = Profile.objects.filter(user=self.request.user).first()
        if profile is None:
            raise Http404('No MusicBox profile for this account')
        return profile

class UpdateProfileView(MusicLRM, UpdateView):
    '''view to handle updating the logged in user's profile'''

    form_class = UpdateProfileForm
    template_name = 'musicbox/update_profile_form.html'
    model = Profile

    def get_context_data(self, **kwargs):
        '''add profile being updated to context'''
        context = super().get_context_data(**kwargs)
        context['profile'] = self.get_user_profile()
        return context

    def get_object(self, queryset = ...):
        '''get the signed in user profile as the object'''
        return self.get_user_profile()

class NewFollowView(MusicLRM, TemplateView):
    '''view to follow a profile, then go back to that profile'''

    def dispatch(self, request, *args, **kwargs):
        '''make the new follow and redirect to the same profile'''
        # LoginRequiredMixin's check normally runs in dispatch, so do it first
        if not request.user.is_authenticated:
            return self.handle_no_permission()

        pk = self.kwargs.get('pk')
        profile = get_object_or_404(Profile, pk=pk)
        follower_profile = self.get_user_profile()

        # can't follow yourself, and get_or_create skips duplicates (follow is unique_together)
        if profile != follower_profile:
            Follow.objects.get_or_create(profile=profile, follower_profile=follower_profile)

        # redirect to same page so the url stays consistent
        return redirect('musicbox_profile', pk=pk)

class DeleteFollowView(MusicLRM, TemplateView):
    '''view to unfollow a profile, then go back to that profile'''

    def dispatch(self, request, *args, **kwargs):
        '''remove the follow and redirect to the same profile'''
        if not request.user.is_authenticated:
            return self.handle_no_permission()

        pk = self.kwargs.get('pk')
        profile = get_object_or_404(Profile, pk=pk)
        follower_profile = self.get_user_profile()

        # filter().delete() does nothing if they weren't following
        Follow.objects.filter(profile=profile, follower_profile=follower_profile).delete()

        # redirect to same page so the url stays consistent
        return redirect('musicbox_profile', pk=pk)

class AddFavoriteView(MusicLRM, View):
    '''view to put an album in one of the logged in user's top four slots'''

    def post(self, request, *args, **kwargs):
        '''place the album in the chosen slot, replacing whatever was there'''
        album = get_or_cache_album(self.kwargs.get('id'))
        if album is None:
            raise Http404('Album not found')

        profile = self.get_user_profile()

        # only accept slots 1-4
        try:
            position = int(request.POST.get('position'))
        except (TypeError, ValueError):
            return redirect('show_album', id=album.external_id)
        if position not in range(1, 5):
            return redirect('show_album', id=album.external_id)

        # fill the slot, or swap out the album that was there (position is unique per profile)
        FavoriteAlbum.objects.update_or_create(
            profile=profile, position=position,
            defaults={'album': album},
        )

        return redirect('musicbox_user_profile')

class RemoveFavoriteView(MusicLRM, View):
    '''view to take an album out of the logged in user's top four'''

    def post(self, request, *args, **kwargs):
        '''remove the album from the top four and go back to the album'''
        id = self.kwargs.get('id')
        profile = self.get_user_profile()

        # filter().delete() does nothing if it wasn't in the top four
        FavoriteAlbum.objects.filter(profile=profile, album__external_id=id).delete()

        return redirect('show_album', id=id)

class HomeView(TemplateView):
    '''view for the home page'''
    template_name = 'musicbox/home.html'
    def get_context_data(self, **kwargs):
        '''add popular albums to context'''
        context = super().get_context_data(**kwargs)

        month_ago = timezone.now() - timedelta(days=30)
        context['trending'] = (
            Album.objects
            .annotate(recent_reviews=Count('review', filter=Q(review__timestamp__gte=month_ago)))
            .filter(recent_reviews__gt=0)
            .order_by('-recent_reviews', '-timestamp')[:5]
        )

        if self.request.user.is_authenticated:
            context['friends_activity'] = (
                Review.objects                           
                .filter(profile__in=self.request.user.musicbox_profile.get_following())
                .order_by('-timestamp')[:5]
            )

        return context