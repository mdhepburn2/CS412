# File: models.py
# Author: Matthew Hepburn, 12/3/2026
# Description: holds the data for musicbox such as profiles, albums, reviews, follows and top four albums

from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from django.urls import reverse

# Create your models here.
class Profile(models.Model):
    '''class for a user profile'''
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='musicbox_profile')
    username = models.TextField()
    bio = models.TextField(blank=True)
    profile_image_url = models.URLField(blank=True)
    join_date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        '''return a string representation of a profile'''
        return f'@{self.username}'

    def get_absolute_url(self):
        '''return url to profile'''
        return reverse('musicbox_profile', kwargs={'pk': self.pk})

    def get_all_reviews(self):
        '''get all the reviews made by this user'''
        return Review.objects.filter(profile=self).order_by('-timestamp')

    def get_top_four(self):
        '''get this profiles top 4 albums'''
        return FavoriteAlbum.objects.filter(profile=self).order_by('position')

    def get_top_four_slots(self):
        '''get all four top four slots in order, with None for any empty slot'''
        favorites = {f.position: f.album for f in self.get_top_four()}
        return [favorites.get(position) for position in range(1, 5)]

    def get_following(self):
        '''get all others this profile follows'''
        follow = Follow.objects.filter(follower_profile=self)
        return [f.profile for f in follow]

    def get_followers(self):
        '''get all others that follow this profile'''
        follow = Follow.objects.filter(profile=self)
        return [f.follower_profile for f in follow]

class Album(models.Model):
    '''class to store a album result from the api'''
    external_id = models.IntegerField(unique=True) #id from api album
    title = models.TextField()
    artist_name = models.TextField()
    cover_url = models.URLField(blank=True)
    release_date = models.DateField(blank=True, null=True)
    genre = models.TextField(blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        '''return a string representation of an album'''
        return f'{self.title} by {self.artist_name}'

    def get_absolute_url(self):
        '''return url to album'''
        return reverse('show_album', kwargs={'id': self.external_id})

    def get_all_reviews(self):
        '''return all reviews made for an album, newest first'''
        return Review.objects.filter(album=self).order_by('-timestamp')

    def get_star_avg(self):
        '''get the average user rating on an album in stars'''
        reviews = self.get_all_reviews()
        if not reviews:
            return None
        stars = [review.rating for review in reviews]
        return (sum(stars)/len(stars))/2


class Review(models.Model):
    '''class for a review a user makes on an album'''
    profile = models.ForeignKey(Profile, on_delete=models.CASCADE)
    album = models.ForeignKey(Album, on_delete=models.CASCADE)
    rating = models.IntegerField(
        choices=[
            (1, '0.5 stars'), (2, '1 star'), (3, '1.5 stars'), (4, '2 stars'), (5, '2.5 stars'),
            (6, '3 stars'), (7, '3.5 stars'), (8, '4 stars'), (9, '4.5 stars'), (10, '5 stars'),
        ]
    ) # 1-10, shown as half stars
    liked = models.BooleanField(default=False)
    text = models.TextField(blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        '''only allow one review per user per album'''
        unique_together = ('profile', 'album') # one review per user per album

    def __str__(self):
        '''return a string representation of a review'''
        return f'@{self.profile.username} rated {self.album.title}: {self.rating}/10'

    def get_absolute_url(self):
        '''return url to review'''
        return reverse('show_review', kwargs={'pk': self.pk})

class Follow(models.Model):
    '''Relationship between profiles to indicate one follows the other'''

    profile = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name='profile'
    ) # the profile being followed

    follower_profile = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name='follower_profile'
    ) # the profile doing the following

    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        '''a profile can only follow another profile once'''
        unique_together = ('profile', 'follower_profile')

    def __str__(self):
        '''return a string representation of a following relationship'''
        return f'@{self.follower_profile.username} follows @{self.profile.username}'

class FavoriteAlbum(models.Model):
    '''one of a profile's top four albums'''
    profile = models.ForeignKey(Profile, on_delete=models.CASCADE)
    album = models.ForeignKey(Album, on_delete=models.CASCADE)
    position = models.IntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(4)]
    )

    class Meta:
        '''one album per top four slot (the same album can fill more than one slot)'''
        unique_together = [('profile', 'position')]

    def __str__(self):
        '''return a string representation of a favorite album'''
        return f"#{self.position} on @{self.profile.username}'s top four: {self.album}"
