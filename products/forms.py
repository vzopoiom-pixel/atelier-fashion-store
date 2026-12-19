from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import User, ShippingAddress


class CustomUserCreationForm(UserCreationForm):
    class Meta:
        model = User
        fields = ('email', 'username', 'first_name', 'phone')


class UserProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'phone')
        labels = {
            'first_name': "Ім'я",
            'last_name': 'Прізвище',
            'phone': 'Телефон',
        }

class ShippingAddressForm(forms.ModelForm):
    class Meta:
        model = ShippingAddress
        fields = ('city', 'street', 'postal_code', 'is_default')
        labels = {
            'city': 'Місто',
            'street': 'Вулиця, будинок, квартира',
            'postal_code': 'Поштовий індекс',
            'is_default': 'Зробити основною адресою',
        }