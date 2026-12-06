# File: admin.py
# Author: Matthew Hepburn, 12/3/2026
# Description: register the musicbox models for use by admin

from django.contrib import admin
from .models import *

# Register your models here.
admin.site.register(Profile)
admin.site.register(Review)
admin.site.register(Follow)
admin.site.register(FavoriteAlbum)
admin.site.register(Album)