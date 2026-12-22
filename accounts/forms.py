from django import forms
from django.contrib.auth.forms import AuthenticationForm, BaseUserCreationForm
from .models import User


class RegisterForm(BaseUserCreationForm):
    class Meta:
        model = User
        fields = ("email",)

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("That email is already registered. Log in instead.")
        return email


class LoginForm(AuthenticationForm):
    def clean_username(self):
        return self.cleaned_data["username"].lower()


class UsernameForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ("username",)

    def clean_username(self):
        name = self.cleaned_data["username"]
        if not name:
            raise forms.ValidationError("Enter a username.")
        if User.objects.filter(username__iexact=name).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("That username is taken. Try another.")
        return name
