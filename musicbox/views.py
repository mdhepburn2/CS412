from django.shortcuts import render
from django.views.generic import *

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
