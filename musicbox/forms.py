from django import forms
from .models import *

class CreateReviewForm(forms.ModelForm):
    # form to make a new review
    class Meta:
        model = Review
        fields = ['rating', 'liked', 'text']

class CreateProfileForm(forms.ModelForm):
    '''A form to handle creating a new profile'''

    class Meta:
        '''associate this form with a profile from db'''
        model = Profile
        fields = [
            'bio',
            'profile_image_url'
        ]
