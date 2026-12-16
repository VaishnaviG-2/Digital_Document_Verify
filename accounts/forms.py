from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import CustomUser



class UserRegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)
    profile_photo = forms.ImageField(required=True)

    class Meta:
        model = CustomUser
        fields = ['username', 'email' , 'profile_photo', 'password1', 'password2']
class EditProfileForm(forms.ModelForm):

    class Meta:
        model = CustomUser
        fields = ["email"]