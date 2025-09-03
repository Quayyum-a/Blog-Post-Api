from django.urls import path
from . import views

urlpatterns = [
    path('posts/', views.posts_view, name='post-list-create'),
]
