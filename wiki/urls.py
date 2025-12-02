from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='home'),               # <-- ГЛАВНАЯ (Лендинг)
    path('heroes/', views.hero_list, name='heroes'),  # <-- СПИСОК ГЕРОЕВ
    path('hero/<int:hero_id>/', views.hero_detail, name='hero_detail'),
    path('items/', views.item_list, name='items'),
    path('teams/', views.team_list, name='teams'),
    path('players/', views.player_list, name='players'),
]