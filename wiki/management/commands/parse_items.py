import json
from django.core.management.base import BaseCommand
from curl_cffi import requests
from wiki.models import Item

# ==========================================
STRATZ_TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJTdWJqZWN0IjoiN2Y5MzI1ZmMtOTA3Yi00MzgyLTk5MTEtYTgxODFjYTk5MWIxIiwiU3RlYW1JZCI6IjEwODMwMzY5MDciLCJBUElVc2VyIjoidHJ1ZSIsIm5iZiI6MTc2NDYwOTIzMiwiZXhwIjoxNzk2MTQ1MjMyLCJpYXQiOjE3NjQ2MDkyMzIsImlzcyI6Imh0dHBzOi8vYXBpLnN0cmF0ei5jb20ifQ.TcrlO14zgcBJXDS3Yac3H1hDqvetoAFcmLKOkingPEU"
# ==========================================

API_URL = "https://api.stratz.com/graphql"
VALVE_CDN = "https://cdn.cloudflare.steamstatic.com/apps/dota2/images/dota_react/items"


class Command(BaseCommand):
    help = 'Парсинг Предметов (Fix NoneType Error)'

    def handle(self, *args, **kwargs):
        if "ТВОЙ_ТОКЕН" in STRATZ_TOKEN:
            self.stdout.write(self.style.ERROR("ОШИБКА: Вставь токен!"))
            return
        self.run_parser()

    def run_parser(self):
        token = STRATZ_TOKEN.strip()
        if token.lower().startswith("bearer "): token = token[7:].strip()
        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

        # Запрашиваем предметы
        query = """
        {
          constants {
            items {
              id
              displayName
              shortName
              stat { cost }
              language { lore, description }
            }
          }
        }
        """

        self.stdout.write("Скачивание предметов...")
        try:
            resp = requests.post(API_URL, json={'query': query}, headers=headers, impersonate="chrome120")

            if resp.status_code != 200:
                self.stdout.write(self.style.ERROR(f"Ошибка API: {resp.status_code}"))
                return

            items_list = resp.json().get('data', {}).get('constants', {}).get('items', [])
            self.save_items(items_list)

        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Критическая ошибка: {e}"))

    def save_items(self, items_list):
        self.stdout.write(f"Найдено предметов: {len(items_list)}")
        count = 0

        for i in items_list:
            if not i: continue  # Пропускаем пустые элементы

            # Имя предмета
            name = i.get('displayName')
            if not name: name = i.get('shortName')
            if not name: continue

            # Ссылка на картинку
            clean_name = i.get('shortName', '').replace('item_', '')
            if 'recipe' in clean_name:
                valve_image = f"{VALVE_CDN}/recipe.png"
            else:
                valve_image = f"{VALVE_CDN}/{clean_name}.png"

            # === ИСПРАВЛЕНИЕ ОШИБКИ NoneType ===
            # Используем "or {}", чтобы превратить None в словарь
            stats_data = i.get('stat') or {}
            lang_data = i.get('language') or {}

            Item.objects.update_or_create(
                item_id=i['id'],
                defaults={
                    'name': name,
                    'short_name': i.get('shortName', ''),
                    'cost': stats_data.get('cost', 0) or 0,
                    'description': (lang_data.get('description') or "")[:1000],
                    'image_url': valve_image
                }
            )
            count += 1

        self.stdout.write(self.style.SUCCESS(f"Готово! Сохранено предметов: {count}"))