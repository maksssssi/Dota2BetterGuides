import json
import time
import re
from django.core.management.base import BaseCommand
from curl_cffi import requests
from wiki.models import Hero, Ability, HeroFacet

VALVE_LIST_URL = "https://www.dota2.com/datafeed/herolist?language=russian"
VALVE_DATA_URL = "https://www.dota2.com/datafeed/herodata?language=russian&hero_id="

CDN_HEROES = "https://cdn.cloudflare.steamstatic.com/apps/dota2/images/dota_react/heroes"
CDN_ABILITIES = "https://cdn.cloudflare.steamstatic.com/apps/dota2/images/dota_react/abilities"
CDN_FACETS = "https://cdn.cloudflare.steamstatic.com/apps/dota2/images/dota_react/icons/facets"


class Command(BaseCommand):
    help = 'Парсер Героев (Фикс талантов и Врожденных способностей)'

    def handle(self, *args, **kwargs):
        self.run_parser()

    def run_parser(self):
        self.stdout.write("1. Получение списка героев...")
        try:
            resp_list = requests.get(VALVE_LIST_URL, impersonate="chrome120")
            if resp_list.status_code != 200: return

            heroes_base = resp_list.json().get('result', {}).get('data', {}).get('heroes', [])
            count = 0

            # Словарь перевода ролей
            role_trans = {
                "Carry": "Основа", "Support": "Поддержка", "Nuker": "Нюкер",
                "Disabler": "Контроль", "Jungler": "Лес", "Durable": "Стойкость",
                "Escape": "Побег", "Pusher": "Осада", "Initiator": "Инициация"
            }

            for h_base in heroes_base:
                # ВАЖНО: Берем роли из ОБЩЕГО списка, там они всегда есть текстом
                base_roles = h_base.get('roles', [])

                # Передаем base_roles внутрь функции
                self.process_hero(h_base['id'], role_trans, base_roles)

                count += 1
                self.stdout.write(f"\rОбработано: {count}/{len(heroes_base)}", ending='')
                time.sleep(0.05)

            self.stdout.write(self.style.SUCCESS(f"\nГОТОВО! Обновлено {count} героев."))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"\nОшибка: {e}"))

    def clean_text(self, text, all_specials):
        """
        Заменяет {s:var} и %var% на числа
        """
        if not text: return ""
        # Двойной процент заменяем на одинарный сразу
        text = text.replace("%%", "%")

        def lookup_value(var_name):
            var_name_lower = var_name.lower()

            for spec in all_specials:
                spec_name = spec.get('name', '').lower()

                if spec_name == var_name_lower:
                    # 1. Сначала ищем во float (дробные)
                    val = spec.get('values_float')

                    # 2. Если пусто, ищем в int (целые) - ЭТО ЧИНИТ ТАЛАНТЫ
                    if not val:
                        val = spec.get('values_int')

                    # Если вообще ничего нет, пропускаем
                    if val is None: continue

                    formatted = []
                    for v in val:
                        s = str(v)
                        # Убираем .0 если число целое
                        if s.endswith(".0"): s = s[:-2]
                        formatted.append(s)
                    return "/".join(formatted)
            return None

        # Обработка {s:variable}
        def replacer_curly(match):
            res = lookup_value(match.group(1))
            return res if res is not None else match.group(0)

        # Обработка %variable%
        def replacer_percent(match):
            res = lookup_value(match.group(1))
            return res if res is not None else match.group(0)

        text = re.sub(r'\{s:([a-zA-Z0-9_]+)\}', replacer_curly, text)
        text = re.sub(r'%([a-zA-Z0-9_]+)%', replacer_percent, text)

        return text

    def process_hero(self, hero_id, role_trans, base_roles):
        url = f"{VALVE_DATA_URL}{hero_id}"
        try:
            resp = requests.get(url, impersonate="chrome120")
            if resp.status_code != 200: return
            data = resp.json().get('result', {}).get('data', {}).get('heroes', [])
            if not data: return
            h = data[0]
        except:
            return

        # --- ДАННЫЕ ГЕРОЯ ---
        short_name = h.get('name', '').replace('npc_dota_hero_', '')
        attr_map = {0: 'str', 1: 'agi', 2: 'int', 3: 'all'}
        primary_attr = attr_map.get(h.get('primary_attr'), 'str')
        attack_type = "Melee" if h.get('attack_capability') == 1 else "Ranged"

        # --- РОЛИ (ФИКС) ---
        # Переводим роли, полученные из base_roles
        roles_list = []
        for r in base_roles:
            role_ru = role_trans.get(r.get('role_id') if isinstance(r, dict) else r)
            # Иногда base_roles это список строк, иногда список объектов.
            # Но в herolist обычно строки "Carry", "Support".
            if not role_ru and isinstance(r, str):
                role_ru = role_trans.get(r, r)

            if role_ru:
                roles_list.append(role_ru)

        roles_str = ", ".join(roles_list)

        # --- СБОР ВСЕХ ПЕРЕМЕННЫХ ---
        # Собираем переменные отовсюду, чтобы найти {s:bonus_range}
        all_specials = []
        for ab in h.get('abilities', []): all_specials.extend(ab.get('special_values', []))
        for tal in h.get('talents', []): all_specials.extend(tal.get('special_values', []))

        # --- ТАЛАНТЫ ---
        t_vals = [""] * 8
        talents = h.get('talents', [])
        for i, t in enumerate(talents):
            if i >= 8: break
            t_vals[i] = self.clean_text(t.get('name_loc', ''), all_specials)

        # СОХРАНЕНИЕ ГЕРОЯ
        hero_obj, _ = Hero.objects.update_or_create(
            hero_id=h['id'],
            defaults={
                'name': h.get('name_loc'),
                'short_name': short_name,
                'primary_attr': primary_attr,
                'attack_type': attack_type,
                'image_url': f"{CDN_HEROES}/{short_name}.png",
                'roles': roles_str,  # <-- ТЕПЕРЬ ТУТ БУДУТ ДАННЫЕ
                'str_base': h.get('str_base'), 'str_gain': h.get('str_gain'),
                'agi_base': h.get('agi_base'), 'agi_gain': h.get('agi_gain'),
                'int_base': h.get('int_base'), 'int_gain': h.get('int_gain'),
                'damage_min': h.get('damage_min'), 'damage_max': h.get('damage_max'),
                'armor': h.get('armor'), 'move_speed': h.get('movement_speed'),
                'attack_rate': h.get('attack_rate', 1.7),
                'attack_range': h.get('attack_range', 0),
                'projectile_speed': h.get('projectile_speed', 0),
                'magic_resist': h.get('magic_resistance', 25),
                'turn_rate': h.get('turn_rate', 0.6),
                'vision_day': h.get('sight_range_day', 1800),
                'vision_night': h.get('sight_range_night', 800),
                'talent_10_right': t_vals[0], 'talent_10_left': t_vals[1],
                'talent_15_right': t_vals[2], 'talent_15_left': t_vals[3],
                'talent_20_right': t_vals[4], 'talent_20_left': t_vals[5],
                'talent_25_right': t_vals[6], 'talent_25_left': t_vals[7],
            }
        )

        # --- АСПЕКТЫ ---
        HeroFacet.objects.filter(hero=hero_obj).delete()
        for idx, facet in enumerate(h.get('facets', [])):
            icon = facet.get('icon', '') or "default"
            desc = self.clean_text(facet.get('description_loc', ''), all_specials)
            HeroFacet.objects.create(
                hero=hero_obj, facet_id=idx,
                name=facet.get('title_loc', 'Unknown'), description=desc,
                color=str(facet.get('color', 0)), icon_url=f"{CDN_FACETS}/{icon}.png"
            )

        # --- СПОСОБНОСТИ ---
        for ab in h.get('abilities', []):
            if ab.get('ability_has_scepter') is None and 'talent' in ab.get('name', ''): continue

            # Сбор атрибутов для блока "Attributes" (как мы обсуждали ранее)
            attr_lines = []
            dmg = ab.get('ability_damage')
            if dmg and dmg > 0: attr_lines.append(f"УРОН: {dmg}")

            for spec in ab.get('special_values', []):
                if spec.get('bonuses'): continue  # Пропускаем бонусы шардов пока что
                val_name = spec.get('name', '')
                if any(x in val_name for x in ['tooltip', 'scepter', 'shard']): pass

                # Ищем и float, и int
                vals = spec.get('values_float') or spec.get('values_int')
                if not vals: continue

                formatted_vals = [str(v).rstrip('0').rstrip('.') for v in vals]
                val_str = " / ".join(formatted_vals)
                display_name = val_name.replace('_', ' ').capitalize()
                attr_lines.append(f"{display_name}: {val_str}")

            attr_text_joined = "\n".join(attr_lines)

            # Мана и КД
            m = ab.get('mana_costs') or []
            c = ab.get('cooldowns') or []
            mana_str = " / ".join([str(int(x)) for x in m if x > 0])
            cd_str = " / ".join([str(float(x)).rstrip('0').rstrip('.') for x in c if x > 0])

            clean_desc = self.clean_text(ab.get('desc_loc', ''), all_specials)
            is_innate_val = ab.get('ability_is_innate') == True

            Ability.objects.update_or_create(
                ability_id=ab['id'],
                defaults={
                    'hero': hero_obj,
                    'name': ab.get('name_loc', ab.get('name')),
                    'description': clean_desc,
                    'lore': ab.get('lore_loc', ''),
                    'is_ultimate': (ab.get('ability_type') == 1),
                    'is_innate': is_innate_val,
                    'mana_cost': mana_str,
                    'cooldown': cd_str,
                    'attributes_text': attr_text_joined,
                    'image_url': f"{CDN_ABILITIES}/{ab.get('name')}.png"
                }
            )