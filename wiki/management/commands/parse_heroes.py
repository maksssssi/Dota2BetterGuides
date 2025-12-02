import json
import time
from django.core.management.base import BaseCommand
from curl_cffi import requests
from wiki.models import Hero, Ability

# ==========================================
STRATZ_TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJTdWJqZWN0IjoiN2Y5MzI1ZmMtOTA3Yi00MzgyLTk5MTEtYTgxODFjYTk5MWIxIiwiU3RlYW1JZCI6IjEwODMwMzY5MDciLCJBUElVc2VyIjoidHJ1ZSIsIm5iZiI6MTc2NDYwOTIzMiwiZXhwIjoxNzk2MTQ1MjMyLCJpYXQiOjE3NjQ2MDkyMzIsImlzcyI6Imh0dHBzOi8vYXBpLnN0cmF0ei5jb20ifQ.TcrlO14zgcBJXDS3Yac3H1hDqvetoAFcmLKOkingPEU"
# ==========================================

API_URL = "https://api.stratz.com/graphql"
VALVE_CDN = "https://cdn.cloudflare.steamstatic.com/apps/dota2/images/dota_react"


class Command(BaseCommand):
    help = 'Парсинг ТОЛЬКО Героев и Способностей (Стабильная версия)'

    def handle(self, *args, **kwargs):
        if "ТВОЙ_ТОКЕН" in STRATZ_TOKEN:
            self.stdout.write(self.style.ERROR("ОШИБКА: Вставь токен в файл parse_heroes.py!"))
            return
        self.run_parser()

    def run_parser(self):
        token = STRATZ_TOKEN.strip()
        if token.lower().startswith("bearer "): token = token[7:].strip()
        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

        # ЗАПРОС 1: Сначала качаем ВСЕ способности (чтобы потом привязать их к героям)
        # Мы берем только базовые поля, которые точно работают
        query_abilities = """
        {
          constants {
            abilities {
              id
              name
              stat { isUltimate, manaCost, cooldown }
              language { displayName, description, lore }
            }
          }
        }
        """

        # ЗАПРОС 2: Качаем Героев и их статы
        query_heroes = """
        {
          constants {
            heroes {
              id, displayName, shortName
              stats {
                primaryAttribute, attackType
                strengthBase, strengthGain
                agilityBase, agilityGain
                intelligenceBase, intelligenceGain
                startingDamageMin, startingDamageMax, startingArmor, moveSpeed
              }
              abilities { abilityId }
            }
          }
        }
        """

        self.stdout.write("1. Скачивание базы способностей...")
        try:
            # Качаем способности
            resp_ab = requests.post(API_URL, json={'query': query_abilities}, headers=headers, impersonate="chrome120")
            if resp_ab.status_code != 200:
                self.print_error(resp_ab)
                return

            # Качаем героев
            self.stdout.write("2. Скачивание базы героев...")
            resp_her = requests.post(API_URL, json={'query': query_heroes}, headers=headers, impersonate="chrome120")
            if resp_her.status_code != 200:
                self.print_error(resp_her)
                return

            # Обработка данных
            abilities_data = resp_ab.json().get('data', {}).get('constants', {}).get('abilities', [])
            heroes_data = resp_her.json().get('data', {}).get('constants', {}).get('heroes', [])

            self.save_data(heroes_data, abilities_data)

        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Критическая ошибка: {e}"))

    def print_error(self, response):
        self.stdout.write(self.style.ERROR(f"ОШИБКА API: {response.status_code}"))
        self.stdout.write(response.text)

    def save_data(self, heroes_list, abilities_list):
        # Превращаем список способностей в словарь для быстрого поиска по ID
        abilities_map = {a['id']: a for a in abilities_list if a}

        self.stdout.write(f"Найдено героев: {len(heroes_list)}")
        self.stdout.write(f"Найдено способностей: {len(abilities_list)}")

        count = 0
        for h in heroes_list:
            if not h.get('displayName'): continue

            # Обработка атрибутов
            st = h.get('stats', {})
            attr_val = st.get('primaryAttribute', 'str')
            if isinstance(attr_val, int):
                attr_val = {0: 'str', 1: 'agi', 2: 'int', 3: 'all'}.get(attr_val, 'str')
            else:
                attr_val = str(attr_val).lower()

            # Ссылка на HD картинку Valve
            valve_image = f"{VALVE_CDN}/heroes/{h['shortName']}.png"

            # Сохраняем Героя
            hero_obj, _ = Hero.objects.update_or_create(
                hero_id=h['id'],
                defaults={
                    'name': h['displayName'],
                    'short_name': h['shortName'],
                    'primary_attr': attr_val,
                    'attack_type': st.get('attackType', 'Melee'),
                    'image_url': valve_image,
                    # Статы
                    'str_base': st.get('strengthBase', 0), 'str_gain': st.get('strengthGain', 0),
                    'agi_base': st.get('agilityBase', 0), 'agi_gain': st.get('agilityGain', 0),
                    'int_base': st.get('intelligenceBase', 0), 'int_gain': st.get('intelligenceGain', 0),
                    'damage_min': st.get('startingDamageMin', 0), 'damage_max': st.get('startingDamageMax', 0),
                    'armor': st.get('startingArmor', 0), 'move_speed': st.get('moveSpeed', 0),
                }
            )

            # Сохраняем Способности Героя
            for ab_node in h.get('abilities', []):
                ab_id = ab_node.get('abilityId')
                if ab_id in abilities_map:
                    raw = abilities_map[ab_id]
                    sys_name = raw.get('name', '')

                    # Фильтруем лишнее
                    if not sys_name or 'talent' in sys_name or 'special' in sys_name: continue

                    lang = raw.get('language') or {}
                    stats = raw.get('stat') or {}

                    # Форматируем ману и кд
                    mana = stats.get('manaCost')
                    cd = stats.get('cooldown')
                    mana_str = " / ".join(map(str, mana)) if isinstance(mana, list) else str(mana or "")
                    cd_str = " / ".join(map(str, cd)) if isinstance(cd, list) else str(cd or "")

                    d_name = lang.get('displayName') or sys_name.replace('_', ' ').title()

                    Ability.objects.update_or_create(
                        ability_id=ab_id,
                        defaults={
                            'hero': hero_obj,
                            'name': d_name,
                            'description': lang.get('description') or "",
                            'lore': lang.get('lore') or "",
                            'is_ultimate': stats.get('isUltimate', False),
                            'mana_cost': mana_str,
                            'cooldown': cd_str,
                            'image_url': f"{VALVE_CDN}/abilities/{sys_name}.png"
                        }
                    )
            count += 1
            # Выводим прогресс каждые 10 героев
            if count % 10 == 0:
                self.stdout.write(f"Обработано {count} героев...")

        self.stdout.write(self.style.SUCCESS(f"УСПЕХ! Герои ({count}) загружены и обновлены."))