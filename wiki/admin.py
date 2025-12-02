from django.contrib import admin
from .models import Hero, Item, Ability, ProTeam

@admin.register(Hero)
class HeroAdmin(admin.ModelAdmin):
    list_display = ('name', 'primary_attr', 'attack_type')
    search_fields = ('name',)

@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = ('name', 'cost')

@admin.register(ProTeam)
class TeamAdmin(admin.ModelAdmin):
    list_display = ('name', 'tag', 'win_count')

admin.site.register(Ability)