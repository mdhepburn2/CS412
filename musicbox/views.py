from django.shortcuts import render
from django.views.generic import *
from .models import *
from django.http import Http404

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

# Create your views here.
class SearchView(TemplateView):
    '''view to search for an album from api'''
    template_name='musicbox/search.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        query = self.request.GET.get('query')
        albums = search_albums(query)
        context['albums'] = albums
        return context

class AlbumDetailView(DetailView):
    '''view to see a detailed album. checks db first and adds it if not there'''
    model = Album
    template_name = 'musicbox/show_album.html'
    context_object_name = 'album'

    def get_object(self, queryset = ...):
        id = self.kwargs['id']
        album = get_or_cache_album(id)
        if album is None:
            raise Http404('Album not found')
        return album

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

    return Album.objects.create(
        external_id=data['id'],
        title=data['title'],
        artist_name=data['artist']['name'],
        cover_url=data.get('cover_big', ''),
        release_date=data.get('release_date') or None,
        genre=genres[0]['name'] if genres else '',
    )