from django.urls import path

from .views import CurrentSessionView, LoginView, LogoutView, RegistrationView

app_name = 'accounts'

urlpatterns = [
    path('login/', LoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('me/', CurrentSessionView.as_view(), name='current-session'),
    path('register/', RegistrationView.as_view(), name='register'),
]
