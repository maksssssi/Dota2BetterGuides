import json
import time
from django.core.management.base import BaseCommand
from curl_cffi import requests
from wiki.models import ProTeam

# ==========================================
STRATZ_TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJTdWJqZWN0IjoiN2Y5MzI1ZmMtOTA3Yi00MzgyLTk5MTEtYTgxODFjYTk5MWIxIiwiU3RlYW1JZCI6IjEwODMwMzY5MDciLCJBUElVc2VyIjoidHJ1ZSIsIm5iZiI6MTc2NDYwOTIzMiwiZXhwIjoxNzk2MTQ1MjMyLCJpYXQiOjE3NjQ2MDkyMzIsImlzcyI6Imh0dHBzOi8vYXBpLnN0cmF0ei5jb20ifQ.TcrlO14zgcBJXDS3Yac3H1hDqvetoAFcmLKOkingPEU"
# ==========================================

API_URL = "https://api.stratz.com/graphql"

# ID популярных команд
TOP_TEAM_IDS = [
    7119388, 2163, 8894818, 8599101, 8255756,
    2586976, 1838315, 8291895, 8260983, 726228,
    8255888, 39, 111474, 350190, 6209804
]


class Command(BaseCommand):
    help = 'Парсинг Команд (Пакетная загрузка по 5 штук)'

    def handle(self, *args, **kwargs):
        if "ТВОЙ_ТОКЕН" in STRATZ_TOKEN:
            self.stdout.write(self.style.ERROR("ОШИБКА: Вставь токен!"))
            return
        self.run_parser()

    def run_parser(self):
        token = STRATZ_TOKEN.strip()
        if token.lower().startswith("bearer "): token = token[7:].strip()
        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

        # Функция для разбивки списка на куски по 5 штук
        def chunker(seq, size):
            return (seq[pos:pos + size] for pos in range(0, len(seq), size))

        self.stdout.write("Начинаем скачивание команд...")

        total_saved = 0

        # Проходимся по списку ID группами по 5
        for chunk in chunker(TOP_TEAM_IDS, 5):
            ids_str = str(chunk)

            query = f"""
            {{
              teams(teamIds: {ids_str}) {{
                id
                name
                tag
                logo
                winCount
              }}
            }}
            """

            try:
                # Делаем запрос
                resp = requests.post(API_URL, json={'query': query}, headers=headers, impersonate="chrome120")

                if resp.status_code != 200:
                    self.stdout.write(self.style.ERROR(f"Ошибка API: {resp.status_code}"))
                    continue

                data = resp.json()
                if 'errors' in data:
                    self.stdout.write(self.style.ERROR("API Error:"))
                    self.stdout.write(json.dumps(data['errors'], indent=2))
                    continue

                teams_list = data.get('data', {}).get('teams', [])
                total_saved += self.save_teams(teams_list)

                # Пауза между запросами, чтобы не злить сервер
                time.sleep(1)

            except Exception as e:
                self.stdout.write(self.style.ERROR(f"Ошибка соединения: {e}"))

        self.stdout.write(self.style.SUCCESS(f"ВСЕГО СОХРАНЕНО КОМАНД: {total_saved}"))

    def save_teams(self, teams_list):
        count = 0
        for t in teams_list:
            if not t or not t.get('name'): continue

            ProTeam.objects.update_or_create(
                team_id=t['id'],
                defaults={
                    'name': t['name'],
                    'tag': t['tag'] or "",
                    'win_count': t.get('winCount', 0) or 0,
                    'logo_url': t.get('logo') or "https://cdn.stratz.com/images/dota2/teams/0.png"
                }
            )
            count += 1
        return count