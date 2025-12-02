from django.shortcuts import render, get_object_or_404
from .models import Hero, Item, ProTeam, ProPlayer


# ГЛАВНАЯ: Просто показывает красивую заставку
def index(request):
    return render(request, 'wiki/index.html')


# ГЕРОИ: Загружает списки героев
def hero_list(request):
    str_heroes = Hero.objects.filter(primary_attr='str').order_by('name')
    agi_heroes = Hero.objects.filter(primary_attr='agi').order_by('name')
    int_heroes = Hero.objects.filter(primary_attr='int').order_by('name')
    uni_heroes = Hero.objects.filter(primary_attr='all').order_by('name')

    context = {
        'str_heroes': str_heroes,
        'agi_heroes': agi_heroes,
        'int_heroes': int_heroes,
        'uni_heroes': uni_heroes,
    }
    return render(request, 'wiki/heroes.html', context)  # <-- ВАЖНО: heroes.html


# ... остальные функции (items, teams, players, hero_detail) ...
def item_list(request):
    items = Item.objects.all().order_by('cost')
    return render(request, 'wiki/items.html', {'items': items})


def team_list(request):
    teams = ProTeam.objects.order_by('-win_count')
    return render(request, 'wiki/teams.html', {'teams': teams})


def player_list(request):
    players = ProPlayer.objects.all().order_by('name')
    return render(request, 'wiki/players.html', {'players': players})


def hero_detail(request, hero_id):
    hero = get_object_or_404(Hero, hero_id=hero_id)
    return render(request, 'wiki/hero_detail.html', {'hero': hero})