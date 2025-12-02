from django.db import models


# ... ProTeam и Hero оставляем как были ...
# (Скопируй их из прошлого кода, если они не изменились, но убедись, что Hero на месте)
class Hero(models.Model):
    ATTR_CHOICES = [('str', 'Сила'), ('agi', 'Ловкость'), ('int', 'Интеллект'), ('all', 'Универсал')]

    hero_id = models.IntegerField(unique=True)
    name = models.CharField(max_length=100)
    short_name = models.CharField(max_length=50)
    primary_attr = models.CharField(max_length=10, choices=ATTR_CHOICES)
    attack_type = models.CharField(max_length=20)
    image_url = models.URLField()

    # Роли (строка через запятую: "Carry, Nuker, Escape")
    roles = models.CharField(max_length=255, blank=True, default="")

    # Характеристики
    str_base = models.IntegerField(default=0)
    str_gain = models.FloatField(default=0.0)
    agi_base = models.IntegerField(default=0)
    agi_gain = models.FloatField(default=0.0)
    int_base = models.IntegerField(default=0)
    int_gain = models.FloatField(default=0.0)

    damage_min = models.IntegerField(default=0)
    damage_max = models.IntegerField(default=0)
    armor = models.FloatField(default=0.0)
    move_speed = models.IntegerField(default=0)

    # Новые статы для блока "Показатели"
    attack_rate = models.FloatField(default=1.7)  # Скорость атаки
    attack_range = models.IntegerField(default=0)  # Дальность
    projectile_speed = models.IntegerField(default=0)  # Скорость снаряда
    magic_resist = models.IntegerField(default=25)  # Сопротивление магии
    turn_rate = models.FloatField(default=0.6)  # Скорость поворота
    vision_day = models.IntegerField(default=1800)
    vision_night = models.IntegerField(default=800)

    # Таланты (храним текстом)
    talent_10_left = models.CharField(max_length=200, blank=True)
    talent_10_right = models.CharField(max_length=200, blank=True)
    talent_15_left = models.CharField(max_length=200, blank=True)
    talent_15_right = models.CharField(max_length=200, blank=True)
    talent_20_left = models.CharField(max_length=200, blank=True)
    talent_20_right = models.CharField(max_length=200, blank=True)
    talent_25_left = models.CharField(max_length=200, blank=True)
    talent_25_right = models.CharField(max_length=200, blank=True)

    def __str__(self): return self.name


# --- НОВАЯ МОДЕЛЬ: АСПЕКТЫ (Facets) ---
class HeroFacet(models.Model):
    hero = models.ForeignKey(Hero, on_delete=models.CASCADE, related_name='facets')
    facet_id = models.IntegerField()  # ID внутри STRATZ
    name = models.CharField(max_length=100)
    description = models.TextField()
    icon_url = models.URLField(blank=True, null=True)
    color = models.CharField(max_length=20, default="gray")  # Цвет аспекта

    def __str__(self): return f"{self.name} ({self.hero.name})"


class Ability(models.Model):
    hero = models.ForeignKey(Hero, on_delete=models.CASCADE, related_name='abilities')
    ability_id = models.IntegerField(unique=True)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    lore = models.TextField(blank=True)
    is_ultimate = models.BooleanField(default=False)
    is_innate = models.BooleanField(default=False)  # Врожденная?
    image_url = models.URLField(blank=True, null=True)
    mana_cost = models.CharField(max_length=100, blank=True, null=True)
    cooldown = models.CharField(max_length=100, blank=True, null=True)

    # --- НОВОЕ ПОЛЕ ---
    # Здесь будем хранить строки типа "УРОН: 100/200/300"
    # Храним как длинный текст, разделенный символом переноса строки
    attributes_text = models.TextField(blank=True, default="")

    def __str__(self): return self.name


# ... Item и ProPlayer оставляем как были ...
class Item(models.Model):
    item_id = models.IntegerField(unique=True)
    name = models.CharField(max_length=100)
    short_name = models.CharField(max_length=100)
    cost = models.IntegerField(default=0)
    description = models.TextField(blank=True)
    image_url = models.URLField()

    def __str__(self): return self.name


class ProTeam(models.Model):
    team_id = models.IntegerField(unique=True)
    name = models.CharField(max_length=100)
    tag = models.CharField(max_length=20, blank=True, null=True)
    logo_url = models.URLField(blank=True, null=True)
    win_count = models.IntegerField(default=0)

    def __str__(self): return self.name


class ProPlayer(models.Model):
    account_id = models.BigIntegerField(unique=True)
    name = models.CharField(max_length=100)
    team_name = models.CharField(max_length=100, blank=True, null=True)
    avatar_url = models.URLField(blank=True, null=True)

    def __str__(self): return self.name