# File: forms.py
# Author: Matthew Hepburn, 12/3/2026
# Description: define the forms used to create reviews and profiles in musicbox

from django import forms
from .models import *

class CreateReviewForm(forms.ModelForm):
    '''A form to make a new review'''

    class Meta:
        '''associate this form with a review from db'''
        model = Review
        fields = ['rating', 'liked', 'text']

class UpdateReviewForm(forms.ModelForm):
    '''class to update a review'''

    class Meta:
        '''associate this form with a review from db'''
        model = Review
        fields = ['rating', 'liked', 'text']


class UpdateProfileForm(forms.ModelForm):
    '''A form to handle updating a profile'''

    class Meta:
        '''associate this form with a profile from db'''
        model = Profile
        fields = [
            'bio',
            'profile_image_url'
        ]

class CreateProfileForm(forms.ModelForm):
    '''A form to handle creating a new profile'''

    class Meta:
        '''associate this form with a profile from db'''
        model = Profile
        fields = [
            'bio',
            'profile_image_url'
        ]
