"""Last Light: an endless, asset-free zombie tower defense game."""

from __future__ import annotations

import argparse
import math
import os
import random
import sys

import pygame

from audio import Audio
from entities import Enemy, FloatingText, Particle, Projectile, Tower, point_on_route, route_length
from settings import BOARD_WIDTH, CAS_DURATION, COLORS, FPS, GRID_COLS, GRID_OFFSET_X, GRID_OFFSET_Y, GRID_ROWS, HEIGHT, PATH_CELLS, PATH_POINTS, PATH_TILES, SIDEBAR_WIDTH, TILE_SIZE, TOWER_DATA, WIDTH
from ui import UI


class Game:
    ENERGY_SHIELD_FADE_DURATION = 0.45

    def __init__(self, create_display: bool = True):
        os.environ.setdefault("SDL_VIDEO_CENTERED", "1")
        pygame.init()
        self.display: pygame.Surface | None = None
        if create_display:
            self.display = pygame.display.set_mode((WIDTH, HEIGHT))
            pygame.display.set_caption("Last Light: Endless Defense")
        self.screen = pygame.Surface((WIDTH, HEIGHT))
        self.mouse_position = (0, 0)
        self.clock = pygame.time.Clock()
        self.ui = UI()
        self.audio = Audio()
        self.path_cells = self._make_path_cells()
        self.reset()

    def _make_path_cells(self) -> set[tuple[int, int]]:
        return set(PATH_CELLS)

    def reset(self) -> None:
        self.wave = 0
        self.highest_wave = 0
        self.base_hp = self.base_max_hp = 100
        self.cash = 1000
        self.total_kills = 0
        self.towers: list[Tower] = []
        self.enemies: list[Enemy] = []
        self.projectiles: list[Projectile] = []
        self.beams: list[dict] = []
        self.arcs: list[dict] = []
        self.tracers: list[dict] = []
        self.cas_impacts: list[dict] = []
        self.particles: list[Particle] = []
        self.plasma_zones: list[dict] = []
        self.floating_texts: list[FloatingText] = []
        self.selected_tower: Tower | None = None
        self.base_selected = False
        self.base_repair_count = 0
        self.energy_shield_hp = 0
        self.energy_shield_waves = 0
        self.energy_shield_fade = 0.0
        self.energy_shield_visual_active = False
        self.plated_armour_hp = 0
        self.plated_armour_waves = 0
        self.base_defenses_shattered = False
        self.move_mode = False
        self.selected_build_type: str | None = None
        self.build_ghost: Tower | None = None
        self.waiting_for_start = True
        self.hovered_tile: tuple[int, int] | None = None
        self.shop_hover_name: str | None = None
        self.shop_hover_timer = 0.0
        self.speed = 1
        self.paused = False
        self.info_modal_open = False
        self.info_modal_was_paused = False
        self.game_over = False
        self.wave_queue: list[str] = []
        self.spawn_timer = 0.0
        self.intermission = 1.3
        self.inter_wave_timer: float | None = None
        self.cas_cooldown = 0.0
        self.cas_cost = 750
        self.cas_uses = 0
        self.cas_burst_count = 0
        self.flyby: dict | None = None
        self.shake = 0.0
        self.total_obelisks_purchased = 0
        self.last_wave_total_hp = 0
        self.current_wave_total_hp = 0
        self.milestone_boss_remaining = 0
        self.milestone_boss_timer = 0.0

    @property
    def occupied_tiles(self) -> set[tuple[int, int]]:
        return {(tower.col, tower.row) for tower in self.towers}

    def begin_wave(self) -> None:
        self.waiting_for_start = False
        if self.wave > 0:
            self.last_wave_total_hp = self.current_wave_total_hp
        self.current_wave_total_hp = 0
        self.wave += 1
        self.highest_wave = max(self.wave, self.highest_wave)
        post_wave_100 = self.wave > 100
        for tower in self.towers:
            tower.post_wave_100 = post_wave_100
        if self.wave % 25 == 0:
            queue = []
        else:
            count = 8 + self.wave * 2
            queue = ["Walker"] * count
            if self.wave >= 2:
                runner_count = max(1, self.wave // 2)
                queue.extend(["Runner"] * runner_count)
            if self.wave >= 3:
                queue.extend(["Brute"] * max(1, self.wave // 3))
            if self.wave % 5 == 0:
                queue.append("Boss")
        random.shuffle(queue)
        self.wave_queue = queue
        self.spawn_timer = 0
        self.milestone_boss_remaining = 0
        self.milestone_boss_timer = 0.0
        if self.wave % 25 == 0:
            self.milestone_boss_remaining = 2 if self.wave % 50 == 0 else 1
        self.inter_wave_timer = None

    def can_build_on(self, tile: tuple[int, int]) -> bool:
        if self.selected_build_type == "OBELISK" and not self.can_purchase_obelisk():
            return False
        if self.selected_build_type is None or tile in self.path_cells or tile in self.occupied_tiles:
            return False
        data = TOWER_DATA[self.selected_build_type]
        return self.is_tower_unlocked(self.selected_build_type) and self.cash >= data["cost"]

    def is_tower_unlocked(self, tower_name: str) -> bool:
        if tower_name == "OBELISK":
            return self.wave >= 100
        return not ((tower_name == "Tesla Arc" and self.wave < 3) or
                    (tower_name == "Railgun Sniper" and self.wave < 6))

    def can_purchase_obelisk(self) -> bool:
        if self.wave < 100:
            return False
        return self.total_obelisks_purchased < self.wave // 100

    def obelisk_shop_detail(self) -> str:
        if self.wave < 100:
            return "UNLOCKS WAVE 100"
        if not self.can_purchase_obelisk():
            next_milestone = ((self.wave // 100) + 1) * 100
            return f"NEXT AT WAVE {next_milestone}"
        return "$500,000" if self.cash >= 500_000 else "SHORT"

    def _spawn_enemy(self, enemy_type: str | None = None, max_hp_override: int | None = None) -> Enemy:
        if enemy_type is None:
            enemy_type = random.choice(("Walker", "Runner", "Brute", "Boss"))
        enemy = Enemy(self.wave, enemy_type, max_hp_override)
        self.enemies.append(enemy)
        if enemy_type != "MilestoneBoss":
            self.current_wave_total_hp += enemy.max_hp
        if random.random() < 0.1:
            self.audio.play("groan", 0.12)
        return enemy

    def _milestone_boss_hp(self) -> int:
        if self.wave < 175:
            return max(1, int(self.last_wave_total_hp * 2))
        base_hp = 30_000_000_000_000
        growth = 1.0045 ** max(0, self.wave - 175)
        return min(100_000_000_000_000, int(base_hp * growth))

    def _spawn_milestone_boss(self) -> Enemy:
        boss = self._spawn_enemy("MilestoneBoss", self._milestone_boss_hp())
        boss.reward = 5000
        return boss

    def _kill_enemy(self, enemy: Enemy, cash_fraction: float = 1.0) -> None:
        if not enemy.alive:
            return
        enemy.alive = False
        reward = max(1, int(enemy.reward * 0.85 * cash_fraction * (1.09 ** max(0, self.wave - 1))))
        self.cash += reward
        self.total_kills += 1
        x, y = enemy.position
        self.floating_texts.append(FloatingText(x, y - 16, f"+${reward}", COLORS["gold"]))
        for _ in range(7 if enemy.enemy_type != "Boss" else 22):
            self.particles.append(Particle(x, y, enemy.color))

    def _damage_enemy(self, enemy: Enemy, damage: float, armor_piercing: bool = False) -> None:
        if not enemy.alive:
            return
        if not armor_piercing and enemy.enemy_type == "Brute":
            damage *= 0.58
        elif not armor_piercing and enemy.enemy_type == "Boss":
            damage *= 0.78
        enemy.hp -= damage
        enemy.hit_flash = 0.16
        x, y = enemy.position
        self.floating_texts.append(FloatingText(x, y - enemy.radius - 6, f"-{max(1, int(damage))}", (249, 216, 157)))
        if enemy.hp <= 0:
            self._kill_enemy(enemy)

    def _explode(self, x: float, y: float, damage: float, radius: float, color=COLORS["gold"]) -> None:
        for enemy in self.enemies:
            if enemy.alive and math.dist(enemy.position, (x, y)) <= radius + enemy.radius:
                distance_factor = max(0.45, 1 - math.dist(enemy.position, (x, y)) / (radius * 1.8))
                self._damage_enemy(enemy, damage * distance_factor)
        for _ in range(24):
            self.particles.append(Particle(x, y, random.choice((color, (239, 100, 58), (248, 216, 132))), random.uniform(45, 230)))
        self.shake = max(self.shake, 5)
        self.audio.play("explosion", 0.3)

    def _tower_attack(self, tower: Tower, target: Enemy) -> None:
        tower.cooldown = tower.rate
        tower.target_angle = math.atan2(target.position[1] - tower.center[1], target.position[0] - tower.center[0])
        tower.flash = 0.09
        tower.recoil = 1.0
        if tower.kind == "obelisk":
            impact = target.position
            self.beams.append({"start": tower.center, "end": impact, "life": 0.28, "kind": "obelisk"})
            self._damage_enemy(target, tower.damage)
            splash_radius = TILE_SIZE * 1.05
            for enemy in self.enemies:
                if enemy.alive and enemy is not target and math.dist(enemy.position, impact) <= splash_radius:
                    self._damage_enemy(enemy, tower.damage * 0.95)
            self.plasma_zones.append({"position": impact, "life": 2.0, "max_life": 2.0,
                                      "tick_timer": 0.0, "damage": tower.damage})
            self.audio.play("tesla", 0.32)
            return
        if tower.kind == "tesla":
            roots = [target] + sorted((enemy for enemy in self.enemies if enemy.alive and enemy is not target),
                                      key=lambda enemy: math.dist(enemy.position, tower.center))
            emitter_count = min(tower.tier, 3)
            for emitter in range(emitter_count):
                root = roots[emitter] if emitter < len(roots) else target
                chain = [root]
                candidates = sorted((enemy for enemy in self.enemies if enemy.alive and enemy is not root),
                                    key=lambda enemy: math.dist(enemy.position, chain[-1].position))
                for enemy in candidates:
                    if len(chain) >= 4 or math.dist(enemy.position, chain[-1].position) > 86:
                        continue
                    chain.append(enemy)
                lateral = emitter - (emitter_count - 1) / 2
                origin = (tower.center[0] - math.sin(tower.target_angle) * lateral * 12,
                          tower.center[1] + math.cos(tower.target_angle) * lateral * 12)
                previous = origin
                for index, enemy in enumerate(chain):
                    self.arcs.append({"points": self._arc_points(previous, enemy.position), "life": 0.18})
                    self._damage_enemy(enemy, tower.damage * (0.82 ** index))
                    enemy.slow_timer = max(enemy.slow_timer, 0.85)
                    self.particles.append(Particle(*enemy.position, (108, 231, 240), 75))
                    previous = enemy.position
            self.audio.play("tesla", 0.2)
            return
        if tower.kind == "railgun":
            targets = [target] + sorted((enemy for enemy in self.enemies if enemy.alive and enemy is not target),
                                        key=lambda enemy: math.dist(enemy.position, tower.center))
            for barrel in range(min(tower.tier, 2)):
                victim = targets[barrel] if barrel < len(targets) else target
                lateral = barrel - (min(tower.tier, 2) - 1) / 2
                offset = (-math.sin(tower.target_angle) * lateral * 12,
                          math.cos(tower.target_angle) * lateral * 12)
                start = (tower.center[0] + offset[0], tower.center[1] + offset[1])
                self.beams.append({"start": start, "end": victim.position, "life": 0.12})
                self._damage_enemy(victim, tower.damage, armor_piercing=True)
            self.audio.play("shot", 0.3)
            return
        if tower.kind == "rocket":
            targets = [target] + sorted((enemy for enemy in self.enemies if enemy.alive and enemy is not target),
                                        key=lambda enemy: math.dist(enemy.position, tower.center))
            for pod in range(min(tower.tier, 2)):
                victim = targets[pod] if pod < len(targets) else target
                self.projectiles.append(Projectile(tower.center, victim, tower.damage, "rocket", tower.data["color"]))
            self.audio.play("rocket", 0.22)
            return
        if tower.kind == "ballistic" and tower.tier > 1:
            pellet_count = tower.tier + 1
            for pellet in range(pellet_count):
                candidates = [enemy for enemy in self.enemies if enemy.alive and math.dist(enemy.position, tower.center) <= tower.range]
                if candidates:
                    chosen = candidates[min(pellet, len(candidates) - 1)]
                    self.projectiles.append(Projectile(tower.center, chosen, tower.damage * 0.72, "bullet", tower.data["color"]))
        else:
            kind = "rocket" if tower.kind == "rocket" else "bullet"
            self.projectiles.append(Projectile(tower.center, target, tower.damage, kind, tower.data["color"]))
        self.audio.play("rocket" if tower.kind == "rocket" else "shot", 0.22)

    def _arc_points(self, start: tuple[float, float], end: tuple[float, float]) -> list[tuple[int, int]]:
        dx, dy = end[0] - start[0], end[1] - start[1]
        length = max(1, math.hypot(dx, dy))
        points = [(int(start[0]), int(start[1]))]
        for segment in range(1, 5):
            ratio = segment / 5
            jitter = random.uniform(-8, 8)
            points.append((int(start[0] + dx * ratio - dy / length * jitter),
                           int(start[1] + dy * ratio + dx / length * jitter)))
        points.append((int(end[0]), int(end[1])))
        return points

    def _fire_cas(self) -> None:
        if self.wave % 25 == 0 or self.cas_cooldown > 0 or self.cash < self.cas_cost or self.game_over:
            return
        self.cash -= self.cas_cost
        self.cas_uses += 1
        self.cas_cooldown = 32
        self.cas_cost = int(self.cas_cost * 1.5)
        self.cas_burst_count = 0
        self.flyby = {"progress": 0.0, "elapsed": 0.0, "next_burst": 0.0}
        self._wipe_cas_enemies()
        self.audio.play("brrrt", 0.8)
        self.shake = 22

    def _wipe_cas_enemies(self) -> None:
        for enemy in self.enemies:
            if enemy.alive:
                self._kill_enemy(enemy, 0.55)

    def _burst_along_flyby(self, progress: float) -> None:
        progress = max(0, min(1, progress))
        columns, rows = 5, 3
        column_shift = int(progress * columns) % columns
        for row in range(rows):
            for base_column in range(columns):
                column = (base_column + column_shift) % columns
                cell_width = BOARD_WIDTH / columns
                cell_height = HEIGHT / rows
                impact_x = min(BOARD_WIDTH - 1, (column + random.uniform(0.12, 0.88)) * cell_width)
                impact_y = min(HEIGHT - 1, (row + random.uniform(0.12, 0.88)) * cell_height)
                blast_radius = random.randint(34, 64)
                self.cas_impacts.append({"position": (impact_x, impact_y), "radius": blast_radius,
                                         "life": 1.0, "max_life": 1.0})
                for enemy in self.enemies:
                    if enemy.alive and math.dist(enemy.position, (impact_x, impact_y)) <= blast_radius + enemy.radius:
                        self._kill_enemy(enemy, 0.55)
                for _ in range(4):
                    self.particles.append(Particle(impact_x, impact_y,
                                                   random.choice(((255, 207, 123), (204, 91, 56), (151, 145, 123))),
                                                   random.uniform(80, 190)))
                    self.particles.append(Particle(impact_x, impact_y, (84, 83, 75), random.uniform(25, 65)))
                for _ in range(2):
                    start = (random.uniform(0, BOARD_WIDTH), random.uniform(0, HEIGHT))
                    end = (impact_x + random.uniform(-12, 12), impact_y + random.uniform(-12, 12))
                    self.tracers.append({"start": start, "end": end, "life": 0.24, "max_life": 0.24})
        self.cas_burst_count += 1
        self.shake = max(self.shake, 3 + 7 * math.sin(math.pi * progress))

    def _apply_regular_breach(self) -> None:
        leak_damage = 10
        if self.energy_shield_hp > 0:
            absorbed = min(leak_damage, self.energy_shield_hp)
            self.energy_shield_hp -= absorbed
            leak_damage -= absorbed
            if self.energy_shield_hp == 0:
                self.energy_shield_waves = 0
        if leak_damage > 0 and self.plated_armour_hp > 0:
            absorbed = min(leak_damage, self.plated_armour_hp)
            self.plated_armour_hp -= absorbed
            leak_damage -= absorbed
            if self.plated_armour_hp == 0:
                self.plated_armour_waves = 0
        if leak_damage > 0:
            self.base_hp = max(0, self.base_hp - leak_damage)

    def _apply_milestone_breach(self) -> None:
        shield_active = self.energy_shield_hp > 0 and self.energy_shield_waves > 0
        armour_active = self.plated_armour_hp > 0 and self.plated_armour_waves > 0
        boss_damage = 5 if shield_active and armour_active else (15 if shield_active else (20 if armour_active else 25))
        self.base_hp = max(0, self.base_hp - boss_damage)
        self.base_defenses_shattered = True

    def _start_next_wave(self) -> None:
        if self.wave > 0:
            bonus = 75 + self.wave * 15
            self.cash += bonus
            self.floating_texts.append(FloatingText(BOARD_WIDTH * 0.5, 65, f"WAVE CLEAR  +${bonus}", COLORS["gold"]))
            if self.base_defenses_shattered:
                self.energy_shield_hp = 0
                self.energy_shield_waves = 0
                self.plated_armour_hp = 0
                self.plated_armour_waves = 0
                self.base_defenses_shattered = False
            else:
                if self.energy_shield_waves > 0:
                    self.energy_shield_waves -= 1
                if self.plated_armour_waves > 0:
                    self.plated_armour_waves -= 1
                if self.energy_shield_waves == 0:
                    self.energy_shield_hp = 0
                if self.plated_armour_waves == 0:
                    self.plated_armour_hp = 0
        self.inter_wave_timer = None
        self.begin_wave()

    def update(self, raw_dt: float) -> None:
        shield_active = self.energy_shield_waves > 0 and self.energy_shield_hp > 0
        if shield_active:
            self.energy_shield_visual_active = True
            self.energy_shield_fade = self.ENERGY_SHIELD_FADE_DURATION
        elif self.energy_shield_visual_active:
            self.energy_shield_visual_active = False
            self.energy_shield_fade = self.ENERGY_SHIELD_FADE_DURATION
        else:
            self.energy_shield_fade = max(0.0, self.energy_shield_fade - raw_dt)
        if self.game_over or self.paused:
            return
        real_dt = min(raw_dt, 0.05)
        dt = real_dt * self.speed
        shop_hover_name = None
        for key, rect in self.ui.buttons.items():
            if key.startswith("build:") and rect.collidepoint(self.mouse_position):
                shop_hover_name = key.split(":", 1)[1]
                break
        if shop_hover_name == self.shop_hover_name:
            if shop_hover_name is not None:
                self.shop_hover_timer += dt
        else:
            self.shop_hover_name = shop_hover_name
            self.shop_hover_timer = 0.0 if shop_hover_name is None else dt
        self.cas_cooldown = max(0, self.cas_cooldown - dt)
        if self.flyby:
            flyby = self.flyby
            flyby["elapsed"] += real_dt
            if flyby["elapsed"] >= CAS_DURATION - 1e-6:
                flyby["elapsed"] = CAS_DURATION
            flyby["progress"] = min(1, flyby["elapsed"] / CAS_DURATION)
            while flyby["elapsed"] >= flyby["next_burst"] and flyby["next_burst"] <= CAS_DURATION:
                self._burst_along_flyby(flyby["next_burst"] / CAS_DURATION)
                flyby["next_burst"] += 0.14
            if flyby["progress"] >= 1:
                for enemy in self.enemies:
                    if enemy.alive:
                        self._kill_enemy(enemy, 0.55)
                self.flyby = None

        if not self.waiting_for_start and self.milestone_boss_remaining > 0:
            if self.milestone_boss_timer <= 0:
                self._spawn_milestone_boss()
                self.milestone_boss_remaining -= 1
                self.milestone_boss_timer = 3.0
            else:
                self.milestone_boss_timer -= dt

        if not self.waiting_for_start and self.flyby is None and not self.wave_queue and not self.enemies and self.milestone_boss_remaining == 0:
            if self.inter_wave_timer is None:
                self.inter_wave_timer = 2.0
            else:
                self.inter_wave_timer -= dt
                if self.inter_wave_timer <= 0:
                    self._start_next_wave()
        elif self.wave_queue:
            self.spawn_timer -= dt
            if self.spawn_timer <= 0:
                self._spawn_enemy(self.wave_queue.pop())
                self.spawn_timer = max(0.19, 0.67 - self.wave * 0.012)

        if self.flyby:
            self._wipe_cas_enemies()

        burning_positions = [zone["position"] for zone in self.plasma_zones if zone["life"] > 0]
        for enemy in self.enemies:
            if enemy.alive:
                enemy.burn_slow = any(math.dist(enemy.position, position) <= TILE_SIZE for position in burning_positions)

        for zone in self.plasma_zones:
            zone["life"] -= dt
            zone["tick_timer"] -= dt
            if zone["tick_timer"] <= 0:
                zone["tick_timer"] = 0.2
                remaining_ratio = max(0.0, zone["life"] / zone["max_life"])
                tick_damage = zone["damage"] * 0.40 * remaining_ratio * 0.20
                for enemy in self.enemies:
                    if enemy.alive and math.dist(enemy.position, zone["position"]) <= TILE_SIZE:
                        self._damage_enemy(enemy, tick_damage)
        self.plasma_zones = [zone for zone in self.plasma_zones if zone["life"] > 0]

        for enemy in self.enemies:
            if enemy.alive and enemy.update(dt):
                enemy.alive = False
                if enemy.enemy_type == "MilestoneBoss":
                    self._apply_milestone_breach()
                elif enemy.enemy_type == "Boss":
                    self.base_hp = max(0, self.base_hp - 34)
                else:
                    self._apply_regular_breach()
                self.shake = max(self.shake, 7)
                self.audio.play("groan", 0.3)
                self.floating_texts.append(FloatingText(*point_on_route(10**9), "BASE HIT", COLORS["red"]))
                if self.base_hp <= 0:
                    self.base_hp = 0
                    self.game_over = True
                    self.highest_wave = max(self.wave, self.highest_wave)

        for tower in self.towers:
            tower.cooldown -= dt
            tower.flash = max(0, tower.flash - dt)
            tower.recoil = max(0, tower.recoil - dt * 8)
            tower.redeploy_cooldown = max(0, tower.redeploy_cooldown - dt)
            targets = [enemy for enemy in self.enemies if enemy.alive and math.dist(enemy.position, tower.center) <= tower.range]
            if targets:
                target = max(targets, key=lambda enemy: enemy.distance)
                desired_angle = math.atan2(target.position[1] - tower.center[1], target.position[0] - tower.center[0])
                angle_delta = (desired_angle - tower.angle + math.pi) % math.tau - math.pi
                tower.angle += angle_delta * min(1, dt * 9)
                if tower.cooldown <= 0 and tower.redeploy_cooldown <= 0:
                    self._tower_attack(tower, target)

        for projectile in self.projectiles:
            hit, position = projectile.update(dt)
            if projectile.kind == "rocket" and random.random() < 0.5:
                self.particles.append(Particle(projectile.x, projectile.y, (113, 111, 101), 24))
            if hit:
                if projectile.kind == "rocket":
                    self._explode(*position, projectile.damage, 72)
                else:
                    self._damage_enemy(projectile.target, projectile.damage)
            elif projectile.dead:
                continue
        self.projectiles = [projectile for projectile in self.projectiles if not projectile.dead]
        for tracer in self.tracers:
            tracer["life"] -= real_dt
        self.tracers = [tracer for tracer in self.tracers if tracer["life"] > 0]
        for impact in self.cas_impacts:
            impact["life"] -= real_dt
        self.cas_impacts = [impact for impact in self.cas_impacts if impact["life"] > 0]
        for arc in self.arcs:
            arc["life"] -= dt
        self.arcs = [arc for arc in self.arcs if arc["life"] > 0]
        for beam in self.beams:
            beam["life"] -= dt
        self.beams = [beam for beam in self.beams if beam["life"] > 0]
        for effect in self.particles:
            effect.update(dt)
        self.particles = [effect for effect in self.particles if effect.life > 0]
        for label in self.floating_texts:
            label.update(dt)
        self.floating_texts = [label for label in self.floating_texts if label.life > 0]
        self.enemies = [enemy for enemy in self.enemies if enemy.alive]
        self.shake = max(0, self.shake - 30 * raw_dt)

    def tile_from_screen(self, position: tuple[int, int]) -> tuple[int, int] | None:
        col = (position[0] - GRID_OFFSET_X) // TILE_SIZE
        row = (position[1] - GRID_OFFSET_Y) // TILE_SIZE
        if 0 <= col < GRID_COLS and 0 <= row < GRID_ROWS:
            return col, row
        return None

    def window_to_canvas(self, position: tuple[int, int]) -> tuple[int, int]:
        if self.display is None:
            return position
        window_width, window_height = self.display.get_size()
        return (round(position[0] * WIDTH / max(1, window_width)),
                round(position[1] * HEIGHT / max(1, window_height)))

    def can_relocate_to(self, tile: tuple[int, int]) -> bool:
        return (self.selected_tower is not None and tile not in self.path_cells and
                tile not in self.occupied_tiles and tile != (self.selected_tower.col, self.selected_tower.row))

    def _relocate_selected(self, tile: tuple[int, int]) -> None:
        tower = self.selected_tower
        if tower is None or not self.can_relocate_to(tile):
            return
        tower.col, tower.row = tile
        tower.center = (GRID_OFFSET_X + tile[0] * TILE_SIZE + TILE_SIZE / 2,
                        GRID_OFFSET_Y + tile[1] * TILE_SIZE + TILE_SIZE / 2)
        tower.redeploy_cooldown = 3.0
        self.move_mode = False

    def open_info_modal(self) -> None:
        if self.info_modal_open:
            return
        self.info_modal_was_paused = self.paused
        self.info_modal_open = True
        self.paused = True

    def close_info_modal(self) -> None:
        if not self.info_modal_open:
            return
        self.info_modal_open = False
        self.paused = self.info_modal_was_paused

    def _click(self, position: tuple[int, int]) -> None:
        self.shop_hover_name = None
        if self.info_modal_open:
            self.close_info_modal()
            return
        self.shop_hover_timer = 0.0
        if self.move_mode:
            move_button = self.ui.buttons.get("move_turret")
            if move_button and move_button.collidepoint(position):
                self.move_mode = False
                return
            tile = self.tile_from_screen(position)
            if tile is not None:
                self._relocate_selected(tile)
            return
        for key, rect in self.ui.buttons.items():
            if rect.collidepoint(position):
                self.audio.play("click", 0.18)
                if key.startswith("speed_"):
                    self.speed = int(key.split("_")[1])
                elif key.startswith("build:"):
                    tower_name = key.split(":", 1)[1]
                    if self.is_tower_unlocked(tower_name) and (tower_name != "OBELISK" or self.can_purchase_obelisk()):
                        self.selected_build_type = tower_name
                        self.build_ghost = Tower(0, 0, tower_name)
                        self.build_ghost.post_wave_100 = self.wave > 100
                        self.selected_tower = None
                        self.base_selected = False
                        self.move_mode = False
                elif key == "start_wave" and self.waiting_for_start:
                    self.begin_wave()
                elif key.startswith("upgrade:") and self.selected_tower:
                    stat = key.split(":", 1)[1]
                    cost = self.selected_tower.upgrade_cost(stat)
                    if self.selected_tower.can_upgrade(stat) and self.cash >= cost:
                        self.cash -= cost
                        setattr(self.selected_tower, f"{stat}_level", getattr(self.selected_tower, f"{stat}_level") + 1)
                        self.selected_tower.total_invested += cost
                elif key == "evolve" and self.selected_tower:
                    cost = self.selected_tower.evolve_cost()
                    if self.cash >= cost and self.selected_tower.can_evolve():
                        self.cash -= cost
                        self.selected_tower.tier += 1
                        self.selected_tower.total_invested += cost
                elif key == "sell_turret" and self.selected_tower:
                    refund = int(self.selected_tower.total_invested * 0.15)
                    self.cash += refund
                    self.towers.remove(self.selected_tower)
                    self.selected_tower = None
                elif key == "repair_base":
                    cost = 1_000_000 * (2 ** self.base_repair_count)
                    if self.base_hp < self.base_max_hp and self.cash >= cost:
                        self.cash -= cost
                        self.base_hp = min(self.base_max_hp, self.base_hp + 15)
                        self.base_repair_count += 1
                elif key == "buy_plated_armour":
                    if self.plated_armour_waves == 0 and self.plated_armour_hp == 0 and self.cash >= 500_000:
                        self.cash -= 500_000
                        self.plated_armour_hp = 150
                        self.plated_armour_waves = 5
                elif key == "buy_energy_shield":
                    if self.energy_shield_waves == 0 and self.energy_shield_hp == 0 and self.cash >= 750_000:
                        self.cash -= 750_000
                        self.energy_shield_hp = 200
                        self.energy_shield_waves = 5
                elif key == "move_turret" and self.selected_tower:
                    self.move_mode = not self.move_mode
                elif key == "cas":
                    self._fire_cas()
                elif key == "sound":
                    self.audio.toggle_mute()
                elif key == "info":
                    self.open_info_modal()
                elif key == "send_next_wave" and self.inter_wave_timer is not None:
                    self._start_next_wave()
                elif key == "restart":
                    self.reset()
                return
        x, y = position
        tile = self.tile_from_screen((x, y))
        if tile is None:
            return
        if self.selected_build_type:
            if self.can_build_on(tile):
                tower_name = self.selected_build_type
                purchase_cost = TOWER_DATA[tower_name]["cost"]
                if tower_name == "OBELISK" and not self.can_purchase_obelisk():
                    return
                self.cash -= purchase_cost
                tower = Tower(tile[0], tile[1], tower_name)
                tower.post_wave_100 = self.wave > 100
                if tower_name == "OBELISK":
                    tower.obelisk_base_damage = 2_000_000
                    tower.total_invested = purchase_cost
                    self.total_obelisks_purchased += 1
                self.towers.append(tower)
                self.selected_tower = tower
                if not pygame.key.get_mods() & pygame.KMOD_SHIFT:
                    self.selected_build_type = None
                    self.build_ghost = None
            return
        tower = next((unit for unit in self.towers if (unit.col, unit.row) == tile), None)
        if tower:
            self.selected_tower = tower
            self.base_selected = False
        elif tile == PATH_TILES[-1]:
            self.selected_tower = None
            self.base_selected = True
        else:
            self.selected_tower = None
            self.base_selected = False

    def _select_nearest_turret(self, direction: str) -> None:
        if self.selected_tower is None or self.move_mode or self.selected_build_type:
            return
        current = self.selected_tower
        candidates = []
        for tower in self.towers:
            if tower is current:
                continue
            dx = tower.col - current.col
            dy = tower.row - current.row
            if direction == "right" and dx > 0:
                score = dx * dx + (dy * 1.5) * (dy * 1.5)
                candidates.append((score, tower))
            elif direction == "left" and dx < 0:
                score = dx * dx + (dy * 1.5) * (dy * 1.5)
                candidates.append((score, tower))
            elif direction == "down" and dy > 0:
                score = (dx * 1.5) * (dx * 1.5) + dy * dy
                candidates.append((score, tower))
            elif direction == "up" and dy < 0:
                score = (dx * 1.5) * (dx * 1.5) + dy * dy
                candidates.append((score, tower))
        if candidates:
            self.selected_tower = min(candidates, key=lambda candidate: candidate[0])[1]
            self.audio.play("click", 0.18)

    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.QUIT:
            return False
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                if self.info_modal_open:
                    self.close_info_modal()
                elif self.move_mode:
                    self.move_mode = False
                elif self.selected_build_type:
                    self.selected_build_type = None
                    self.build_ghost = None
                else:
                    self.selected_tower = None
                    self.base_selected = False
            elif event.key == pygame.K_SPACE:
                if self.waiting_for_start:
                    self.begin_wave()
                elif self.inter_wave_timer is not None:
                    self._start_next_wave()
                else:
                    self.paused = not self.paused
            elif event.key == pygame.K_n:
                if self.inter_wave_timer is not None:
                    self._start_next_wave()
            elif event.key == pygame.K_q:
                self.speed = self.speed % 3 + 1
            elif event.key == pygame.K_UP:
                self._select_nearest_turret("up")
            elif event.key == pygame.K_DOWN:
                self._select_nearest_turret("down")
            elif event.key == pygame.K_LEFT:
                self._select_nearest_turret("left")
            elif event.key == pygame.K_RIGHT:
                self._select_nearest_turret("right")
        elif event.type == pygame.MOUSEMOTION:
            self.mouse_position = self.window_to_canvas(event.pos)
            self.hovered_tile = self.tile_from_screen(self.mouse_position)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.mouse_position = self.window_to_canvas(event.pos)
            self._click(self.mouse_position)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 3 and self.move_mode:
            self.mouse_position = self.window_to_canvas(event.pos)
            self.move_mode = False
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 3 and self.selected_build_type:
            self.mouse_position = self.window_to_canvas(event.pos)
            self.selected_build_type = None
            self.build_ghost = None
        return True

    def draw(self) -> None:
        self.screen.fill(COLORS["background"])
        offset_x = random.randint(-int(self.shake), int(self.shake)) if self.shake > 1 else 0
        offset_y = random.randint(-int(self.shake), int(self.shake)) if self.shake > 1 else 0
        if offset_x or offset_y:
            layer = pygame.Surface((WIDTH, HEIGHT))
            self.ui.draw(layer, self)
            self.screen.blit(layer, (offset_x, offset_y))
        else:
            self.ui.draw(self.screen, self)

    def run(self) -> None:
        running = True
        while running:
            dt = self.clock.tick(FPS) / 1000
            for event in pygame.event.get():
                running = self.handle_event(event) and running
            mouse_x, mouse_y = pygame.mouse.get_pos()
            self.mouse_position = self.window_to_canvas((mouse_x, mouse_y))
            if self.hovered_tile is None:
                self.hovered_tile = self.tile_from_screen(self.mouse_position)
            self.update(dt)
            self.draw()
            if self.display is not None:
                window_size = self.display.get_size()
                frame = pygame.transform.smoothscale(self.screen, window_size)
                self.display.blit(frame, (0, 0))
                pygame.display.flip()
        pygame.quit()


def self_test() -> None:
    """Headless smoke test for route traversal, scaling, relocation, and combat."""
    game = Game(create_display=False)
    assert (WIDTH, HEIGHT, TILE_SIZE, SIDEBAR_WIDTH) == (1600, 1000, 80, 360)
    class ResizedWindow:
        def get_size(self) -> tuple[int, int]:
            return 800, 500
    game.display = ResizedWindow()
    assert game.window_to_canvas((400, 250)) == (800, 500)
    game.display = None
    assert len(PATH_TILES) == 17 and len(game.path_cells) == 52
    traveled = 0.0
    for index, point in enumerate(PATH_POINTS):
        assert point_on_route(traveled) == point
        if index < len(PATH_POINTS) - 1:
            traveled += math.dist(point, PATH_POINTS[index + 1])
    assert math.isclose(traveled, route_length())
    assert game.cas_cost == 750
    for wave in range(1, 6):
        game.wave = wave - 1
        game.begin_wave()
        assert sum(enemy_type == "Walker" for enemy_type in game.wave_queue) == 8 + 2 * wave
        assert ("Boss" in game.wave_queue) == (wave == 5)
    game.reset()
    assert game.cash == 1000 and game.wave == 0 and game.waiting_for_start
    for _ in range(40):
        game.update(0.05)
    assert game.wave == 0 and not game.enemies
    game.draw()
    assert "start_wave" in game.ui.buttons
    game._click(game.ui.buttons["build:Rocket Launcher"].center)
    assert game.selected_build_type == "Rocket Launcher"
    game.cash = 100
    assert not game.can_build_on((0, 0))
    game._click(game.ui.buttons["build:Tesla Arc"].center)
    assert game.selected_build_type == "Rocket Launcher" and not game.is_tower_unlocked("Tesla Arc")
    game.cash = 1000
    game._click(game.ui.buttons["build:Single Shooter"].center)
    assert game.selected_build_type == "Single Shooter" and game.build_ghost and not game.towers
    game.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
    assert game.selected_build_type is None and game.build_ghost is None
    game.draw()
    game._click(game.ui.buttons["build:Single Shooter"].center)
    game.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=3, pos=(0, 0)))
    assert game.selected_build_type is None
    game.draw()
    game._click(game.ui.buttons["build:Single Shooter"].center)
    game.cash = 89
    assert not game.can_build_on((0, 0))
    game.cash = 1000
    game.mouse_position = (GRID_OFFSET_X + TILE_SIZE // 2, GRID_OFFSET_Y + TILE_SIZE // 2)
    game.draw()
    game._click(game.mouse_position)
    assert len(game.towers) == 1 and game.cash == 910
    assert game.selected_build_type is None
    assert not game.can_build_on((0, 0)) and not game.can_build_on(PATH_TILES[0])
    placed = game.towers[0]
    multipliers = {"Single Shooter": 2.0, "Rocket Launcher": 2.25,
                   "Tesla Arc": 2.25, "Railgun Sniper": 2.5}
    for tower_name, multiplier in multipliers.items():
        damage_tower = Tower(0, 0, tower_name)
        damage_tower.damage_level = 1
        assert math.isclose(damage_tower.damage, TOWER_DATA[tower_name]["damage"] * multiplier)
        damage_tower.damage_level = 2
        assert math.isclose(damage_tower.damage, TOWER_DATA[tower_name]["damage"] * multiplier ** 2)
        for stat, base_cost in (("damage", 70), ("rate", 75), ("range", 65)):
            setattr(damage_tower, f"{stat}_level", 1)
            assert damage_tower.upgrade_cost(stat) == int(base_cost * 1.85)
    original_cash = game.cash
    for tower_name, damage_cap in (("Single Shooter", 12), ("Rocket Launcher", 10),
                                   ("Tesla Arc", 15), ("Railgun Sniper", 20)):
        capped_tower = Tower(0, 0, tower_name)
        capped_tower.damage_level = damage_cap
        game.selected_tower = capped_tower
        game.cash = 100_000
        game.draw()
        cash_before_click = game.cash
        game._click(game.ui.buttons["upgrade:damage"].center)
        assert game.cash == cash_before_click and capped_tower.damage_level == damage_cap
        for _ in range(100):
            capped_tower.rate_level += 1
        assert capped_tower.rate_maxed and math.isclose(capped_tower.fire_rate, 7.7)
        game.draw()
        cash_before_click = game.cash
        game._click(game.ui.buttons["upgrade:rate"].center)
        assert game.cash == cash_before_click
    game.cash = original_cash
    evolution_game = Game(create_display=False)
    for tower_name, tiers in (("Tesla Arc", ((2, 10_000), (3, 50_000))),
                              ("Rocket Launcher", ((2, 40_000),)),
                              ("Railgun Sniper", ((2, 75_000),))):
        evolved = Tower(0, 0, tower_name)
        evolution_game.towers = [evolved]
        evolution_game.selected_tower = evolved
        for expected_tier, cost in tiers:
            evolution_game.cash = cost
            evolution_game.draw()
            evolution_game._click(evolution_game.ui.buttons["evolve"].center)
            assert evolved.tier == expected_tier and evolution_game.cash == 0
            assert evolved.evolution_name() is None or evolved.evolve_cost() > 0
            if expected_tier == 2:
                target = Enemy(1, "Walker")
                target.hp = 100_000
                evolution_game.enemies = [target]
                evolution_game._tower_attack(evolved, target)
                if tower_name == "Tesla Arc":
                    assert len(evolution_game.arcs) == 2
                elif tower_name == "Rocket Launcher":
                    assert len(evolution_game.projectiles) == 2
                else:
                    assert len(evolution_game.beams) == 2
                evolution_game.arcs.clear()
                evolution_game.projectiles.clear()
                evolution_game.beams.clear()
        assert not evolved.can_evolve()
    game.selected_tower = placed
    for wave in range(1, 6):
        assert Enemy(wave, "Walker").max_hp == int(31 * 1.15 ** (wave - 1))
    placed.tier = 3
    placed.damage_level = 6
    placed.range_level = 2
    damage_probe = Enemy(1, "Walker")
    damage_probe.hp = 100000
    game._damage_enemy(damage_probe, placed.damage)
    assert game.floating_texts[-1].text == f"-{int(placed.damage)}"
    upgrades = (placed.tier, placed.damage_level, placed.range_level)
    game.move_mode = True
    assert game.can_relocate_to((14, 10)) and not game.can_relocate_to(PATH_TILES[0])
    game._relocate_selected((14, 10))
    assert (placed.col, placed.row) == (14, 10)
    assert (placed.tier, placed.damage_level, placed.range_level) == upgrades
    assert placed.redeploy_cooldown == 3 and not game.move_mode
    game.draw()
    move_button = game.ui.buttons["move_turret"]
    game._click(move_button.center)
    assert game.move_mode
    game.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
    assert not game.move_mode and game.selected_tower is placed
    game.draw()
    game._click(game.ui.buttons["move_turret"].center)
    game.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=3, pos=(50, 50)))
    assert not game.move_mode and game.selected_tower is placed
    game.draw()
    game.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
    assert game.wave == 1 and not game.waiting_for_start and len(game.wave_queue) == 10
    target = game._spawn_enemy("Walker")
    target.hp = 1
    before_kill = game.cash
    game._damage_enemy(target, 5)
    assert not target.alive and game.total_kills == 1 and game.cash - before_kill == 6
    game.wave = 2
    reward_probe = Enemy(2, "Walker")
    before_kill = game.cash
    game._kill_enemy(reward_probe)
    assert game.cash - before_kill == 7
    game.wave = 1
    boss = game._spawn_enemy("Boss")
    game._fire_cas()
    assert not boss.alive
    assert game.cas_cost == 1125 and game.cas_cooldown > 0
    assert game.flyby is not None
    game.wave_queue.clear()
    game.intermission = 100
    late_enemy = game._spawn_enemy("Runner")
    for _ in range(30):
        game.update(0.05)
    assert game.flyby is not None and math.isclose(game.flyby["elapsed"], 1.5)
    assert not late_enemy.alive
    assert game.cas_burst_count >= 10
    assert game.tracers and len(game.cas_impacts) >= 75
    covered_columns = {int(impact["position"][0] * 5 / BOARD_WIDTH) for impact in game.cas_impacts}
    covered_rows = {int(impact["position"][1] * 3 / HEIGHT) for impact in game.cas_impacts}
    assert covered_columns == set(range(5)) and covered_rows == set(range(3))
    game.draw()
    for _ in range(110):
        game.update(0.05)
    assert game.flyby is not None
    for _ in range(20):
        game.update(0.05)
    assert game.flyby is None and 56 <= game.cas_burst_count <= 59
    assert not any(enemy.alive for enemy in game.enemies)
    test_impact = {"position": (500, 500), "radius": 50, "life": 1.0, "max_life": 1.0}
    game.cas_impacts = [test_impact]
    for _ in range(19):
        game.update(0.05)
    assert test_impact in game.cas_impacts
    for _ in range(2):
        game.update(0.05)
    assert test_impact not in game.cas_impacts
    game.draw()
    game.reset()
    assert game.cash == 1000 and game.wave == 0 and game.waiting_for_start and not game.enemies
    for _ in range(40):
        game.update(0.05)
    assert game.wave == 0 and not game.enemies
    game.draw()
    game._click(game.ui.buttons["start_wave"].center)
    assert game.wave == 1 and not game.waiting_for_start
    game.reset()
    assert game.cash == 1000 and game.wave == 0 and game.waiting_for_start
    game.draw()
    game._click(game.ui.buttons["build:Single Shooter"].center)
    pygame.key.set_mods(pygame.KMOD_SHIFT)
    for col in (0, 2):
        tile_center = (GRID_OFFSET_X + col * TILE_SIZE + TILE_SIZE // 2,
                       GRID_OFFSET_Y + TILE_SIZE // 2)
        game._click(tile_center)
    assert len(game.towers) == 2 and game.selected_build_type == "Single Shooter" and game.cash == 820
    pygame.key.set_mods(0)
    tile_center = (GRID_OFFSET_X + 4 * TILE_SIZE + TILE_SIZE // 2,
                   GRID_OFFSET_Y + TILE_SIZE // 2)
    game._click(tile_center)
    assert len(game.towers) == 3 and game.selected_build_type is None and game.cash == 730
    game.reset()
    pygame.key.set_mods(0)
    reward_probe_game = Game(create_display=False)
    for wave, expected_reward in enumerate((6, 7, 8, 8, 9), start=1):
        reward_probe_game.wave = wave
        reward_probe = Enemy(wave, "Walker")
        before_kill = reward_probe_game.cash
        reward_probe_game._kill_enemy(reward_probe)
        assert reward_probe_game.cash - before_kill == expected_reward
    bonus_probe_game = Game(create_display=False)
    for wave in range(1, 6):
        bonus_probe_game.reset()
        bonus_probe_game.waiting_for_start = False
        bonus_probe_game.wave = wave
        bonus_probe_game.inter_wave_timer = 2.0
        before_bonus = bonus_probe_game.cash
        bonus_probe_game.update(0.05)
        assert bonus_probe_game.inter_wave_timer < 2.0
        bonus_probe_game.inter_wave_timer = 0.001
        bonus_probe_game.update(0.05)
        assert bonus_probe_game.cash - before_bonus >= 75 + wave * 15

    mute_probe = Game(create_display=False)
    mute_probe.draw()
    assert "sound" in mute_probe.ui.buttons
    mute_probe.audio.toggle_mute()
    assert mute_probe.audio.muted
    mute_probe.audio.toggle_mute()
    assert not mute_probe.audio.muted
    milestone_game = Game(create_display=False)
    milestone_game.wave = 23
    milestone_game.begin_wave()
    assert milestone_game.waiting_for_start is False
    milestone_game.wave_queue.clear()
    milestone_game.intermission = 100
    for _ in range(20):
        milestone_game._spawn_enemy(random.choice(("Walker", "Runner", "Brute")))
    expected_hp = milestone_game.current_wave_total_hp
    milestone_game.wave_queue.clear()
    milestone_game.enemies.clear()
    milestone_game.intermission = 100
    milestone_game.begin_wave()
    assert milestone_game.wave == 25
    milestone_game.update(0.05)
    milestone_bosses = [enemy for enemy in milestone_game.enemies if enemy.enemy_type == "MilestoneBoss"]
    assert len(milestone_bosses) == 1
    assert milestone_bosses[0].max_hp == expected_hp * 2
    assert milestone_game.wave_queue == []
    milestone_game.draw()
    assert "cas" in milestone_game.ui.buttons
    cas_rect = milestone_game.ui.buttons["cas"]
    assert cas_rect.bottom <= HEIGHT - 50
    assert milestone_game.cas_cooldown == 0
    before_cash = milestone_game.cash
    milestone_game._fire_cas()
    assert milestone_game.cash == before_cash and milestone_game.flyby is None
    milestone_game.wave = 26
    cas_cost_before_fire = milestone_game.cas_cost
    milestone_game._fire_cas()
    assert cas_cost_before_fire == 750
    assert milestone_game.flyby is not None and milestone_game.cas_cost == 1125

    fifty_game = Game(create_display=False)
    fifty_game.wave = 48
    fifty_game.begin_wave()
    fifty_game.wave_queue.clear()
    fifty_game.intermission = 100
    for _ in range(12):
        fifty_game._spawn_enemy(random.choice(("Walker", "Runner", "Brute")))
    expected_hp_50 = fifty_game.current_wave_total_hp
    fifty_game.enemies.clear()
    fifty_game.begin_wave()
    assert fifty_game.wave == 50
    fifty_game.update(0.05)
    first_pair = [enemy for enemy in fifty_game.enemies if enemy.enemy_type == "MilestoneBoss"]
    assert len(first_pair) == 1 and first_pair[0].max_hp == expected_hp_50 * 2
    for _ in range(65):
        fifty_game.update(0.05)
    second_pair = [enemy for enemy in fifty_game.enemies if enemy.enemy_type == "MilestoneBoss"]
    assert len(second_pair) == 2
    assert all(enemy.max_hp == expected_hp_50 * 2 for enemy in second_pair)
    fifty_game.draw()
    assert "cas" in fifty_game.ui.buttons

    obelisk_game = Game(create_display=False)
    obelisk_game.wave = 99
    obelisk_game.draw()
    obelisk_build = obelisk_game.ui.buttons["build:OBELISK"]
    obelisk_game._click(obelisk_build.center)
    assert obelisk_game.selected_build_type is None

    obelisk_game.wave = 100
    obelisk_game.last_wave_total_hp = 12_345
    obelisk_game.cash = 1_000_000
    obelisk_game.draw()
    obelisk_build = obelisk_game.ui.buttons["build:OBELISK"]
    obelisk_game._click(obelisk_build.center)
    assert obelisk_game.selected_build_type == "OBELISK"
    obelisk_tile = (GRID_OFFSET_X + 4 * TILE_SIZE + TILE_SIZE // 2,
                    GRID_OFFSET_Y + 4 * TILE_SIZE + TILE_SIZE // 2)
    obelisk_game._click(obelisk_tile)
    obelisk = obelisk_game.selected_tower
    assert obelisk is not None and obelisk.name == "OBELISK"
    assert obelisk.tier == 3 and obelisk.obelisk_base_damage == 2_000_000
    assert obelisk.damage == 2_000_000
    assert obelisk.fire_rate == 0.80
    assert obelisk.upgrade_cost("damage") == 500_000
    assert obelisk.upgrade_cost("rate") == 500_000
    obelisk.damage_level = 1
    assert obelisk.damage == int(2_400_000)
    obelisk.rate_level = 73
    assert obelisk.fire_rate == 2.26
    obelisk.damage_level = 15
    damage_15 = obelisk.damage
    obelisk.damage_level = 16
    assert obelisk.damage == damage_15 * 2.5
    obelisk.damage_level = 0
    assert obelisk.range_level == 0 and obelisk.range == 570
    assert obelisk.range_level == 0
    obelisk.range_level = 10
    assert obelisk.range == 720 and obelisk.range == 9 * TILE_SIZE
    assert obelisk.range_maxed and not obelisk.can_upgrade("range")
    assert obelisk.upgrade_cost("range") == int(500_000 * (1.20 ** 10))

    tesla = Tower(0, 0, "Tesla Arc")
    railgun = Tower(0, 0, "Railgun Sniper")
    assert tesla.max_damage_level == 15 and railgun.max_damage_level == 20
    tesla.post_wave_100 = railgun.post_wave_100 = True
    assert tesla.max_damage_level == 17 and railgun.max_damage_level == 22

    boss_game = Game(create_display=False)
    boss_game.wave = 175
    boss_game.last_wave_total_hp = 1_000_000_000_000
    hp_175 = boss_game._milestone_boss_hp()
    boss_game.wave = 200
    hp_200 = boss_game._milestone_boss_hp()
    assert 30_000_000_000_000 <= hp_175 < 100_000_000_000_000
    assert hp_200 > hp_175
    boss_game.wave = 500
    assert boss_game._milestone_boss_hp() == 100_000_000_000_000

    boss_game.base_hp = 65
    boss_game.cash = 3_000_000
    base_col, base_row = PATH_TILES[-1]
    boss_game._click((GRID_OFFSET_X + base_col * TILE_SIZE + TILE_SIZE // 2,
                      GRID_OFFSET_Y + base_row * TILE_SIZE + TILE_SIZE // 2))
    assert boss_game.base_selected and boss_game.selected_tower is None
    boss_game.draw()
    repair_button = boss_game.ui.buttons["repair_base"]
    boss_game._click(repair_button.center)
    assert boss_game.base_hp == 80
    assert boss_game.cash == 2_000_000 and boss_game.base_repair_count == 1

    boss_game.cash = 2_000_000
    boss_game.draw()
    armour_button = boss_game.ui.buttons["buy_plated_armour"]
    shield_button = boss_game.ui.buttons["buy_energy_shield"]
    boss_game._click(armour_button.center)
    boss_game._click(shield_button.center)
    assert boss_game.plated_armour_hp == 150 and boss_game.plated_armour_waves == 5
    assert boss_game.energy_shield_hp == 200 and boss_game.energy_shield_waves == 5
    boss_game.draw()
    armour_button = boss_game.ui.buttons["buy_plated_armour"]
    shield_button = boss_game.ui.buttons["buy_energy_shield"]
    cas_button = boss_game.ui.buttons["cas"]
    base_panel_bottom = boss_game.ui.u(428) - boss_game.ui.u(8) + boss_game.ui.u(242)
    assert armour_button.top > boss_game.ui.u(428 + 74)
    assert shield_button.bottom <= base_panel_bottom
    assert shield_button.bottom < cas_button.top

    visual_game = Game(create_display=False)
    visual_game.paused = True
    visual_surface = pygame.Surface((WIDTH, HEIGHT))
    base_x, base_y = map(round, PATH_POINTS[-1])
    roof_pixel = (base_x, base_y - 20)
    visual_game.ui.draw_map(visual_surface, visual_game)
    standard_base_pixel = visual_surface.get_at(roof_pixel)
    visual_game.plated_armour_hp = 150
    visual_game.plated_armour_waves = 5
    visual_game.ui.draw_map(visual_surface, visual_game)
    steel_base_pixel = visual_surface.get_at(roof_pixel)
    assert steel_base_pixel != standard_base_pixel
    assert steel_base_pixel.r > standard_base_pixel.r and steel_base_pixel.b > standard_base_pixel.b
    unshielded_pixel = visual_surface.get_at((base_x + visual_game.ui.u(35), base_y))
    visual_game.energy_shield_hp = 200
    visual_game.energy_shield_waves = 5
    visual_game.ui.draw_map(visual_surface, visual_game)
    shielded_pixel = visual_surface.get_at((base_x + visual_game.ui.u(35), base_y))
    assert shielded_pixel.b > shielded_pixel.r and shielded_pixel != unshielded_pixel
    visual_game.update(0.01)
    visual_game.energy_shield_hp = 0
    visual_game.energy_shield_waves = 0
    visual_game.update(0.01)
    assert visual_game.energy_shield_fade == visual_game.ENERGY_SHIELD_FADE_DURATION
    visual_game.update(0.2)
    assert 0 < visual_game.energy_shield_fade < visual_game.ENERGY_SHIELD_FADE_DURATION
    visual_game.update(0.3)
    assert visual_game.energy_shield_fade == 0

    boss_game._apply_regular_breach()
    assert boss_game.energy_shield_hp == 190
    boss_game.energy_shield_hp = 5
    boss_game._apply_regular_breach()
    assert boss_game.energy_shield_hp == 0
    assert boss_game.plated_armour_hp == 145

    boss_game.base_hp = 100
    boss_game._apply_milestone_breach()
    assert boss_game.base_hp == 80
    assert boss_game.base_defenses_shattered

    tier_game = Game(create_display=False)
    tier_game.base_hp = 100
    tier_game._apply_milestone_breach()
    assert tier_game.base_hp == 75
    tier_game.base_hp = 100
    tier_game.plated_armour_hp = 150
    tier_game.plated_armour_waves = 5
    tier_game._apply_milestone_breach()
    assert tier_game.base_hp == 80
    tier_game.base_hp = 100
    tier_game.plated_armour_hp = 0
    tier_game.plated_armour_waves = 0
    tier_game.energy_shield_hp = 200
    tier_game.energy_shield_waves = 5
    tier_game._apply_milestone_breach()
    assert tier_game.base_hp == 85
    tier_game.base_hp = 100
    tier_game.plated_armour_hp = 150
    tier_game.plated_armour_waves = 5
    tier_game._apply_milestone_breach()
    assert tier_game.base_hp == 95

    countdown_game = Game(create_display=False)
    countdown_game.energy_shield_hp = 200
    countdown_game.energy_shield_waves = 5
    countdown_game.plated_armour_hp = 150
    countdown_game.plated_armour_waves = 5
    countdown_game.wave = 1
    countdown_game._start_next_wave()
    assert countdown_game.energy_shield_waves == 4
    assert countdown_game.plated_armour_waves == 4

    boss_game.wave = 501
    boss_game.inter_wave_timer = 2.0
    boss_game._start_next_wave()
    assert boss_game.energy_shield_waves == 0 and boss_game.plated_armour_waves == 0
    assert boss_game.energy_shield_hp == 0 and boss_game.plated_armour_hp == 0

    target = Enemy(100, "Walker")
    target.hp = 100_000
    obelisk_game.enemies = [target]
    obelisk_game._tower_attack(obelisk, target)
    assert len(obelisk_game.beams) == 1 and len(obelisk_game.plasma_zones) == 1
    assert obelisk_game.plasma_zones[0]["life"] == 2.0
    burn_target = Enemy(100, "Walker")
    burn_target.distance = 0.0
    burn_target.burn_slow = False
    burn_target.update(0.1)
    normal_distance = burn_target.distance
    burn_target.distance = 0.0
    burn_target.burn_slow = True
    burn_target.update(0.1)
    assert burn_target.distance == normal_distance * 0.5

    invested_before = obelisk.total_invested
    obelisk_game.draw()
    sell_refund = int(invested_before * 0.15)
    cash_before_sell = obelisk_game.cash
    obelisk_game._click(obelisk_game.ui.buttons["sell_turret"].center)
    assert obelisk not in obelisk_game.towers and obelisk_game.selected_tower is None
    assert obelisk_game.cash == cash_before_sell + sell_refund

    nav_game = Game(create_display=False)
    nav_center = Tower(5, 5, "Single Shooter")
    nav_right = Tower(7, 5, "Rocket Launcher")
    nav_right_low = Tower(6, 7, "Tesla Arc")
    nav_left = Tower(3, 5, "Railgun Sniper")
    nav_down = Tower(5, 8, "OBELISK")
    nav_game.towers = [nav_center, nav_right, nav_right_low, nav_left, nav_down]
    nav_game.selected_tower = nav_center
    nav_game.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RIGHT))
    assert nav_game.selected_tower is nav_right
    nav_game.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN))
    assert nav_game.selected_tower is nav_right_low
    nav_game.selected_tower = nav_center
    nav_game.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_LEFT))
    assert nav_game.selected_tower is nav_left

    countdown_game = Game(create_display=False)
    countdown_game.waiting_for_start = False
    countdown_game.inter_wave_timer = 2.0
    countdown_game.wave = 4
    countdown_game.draw()
    send_button = countdown_game.ui.buttons["send_next_wave"]
    countdown_game._click(send_button.center)
    assert countdown_game.wave == 5 and countdown_game.inter_wave_timer is None
    assert f"{nav_center.range / TILE_SIZE:.1f}" != ""

    info_game = Game(create_display=False)
    info_game.draw()
    info_game._click(info_game.ui.buttons["info"].center)
    assert info_game.info_modal_open and info_game.paused
    before_selected = info_game.selected_tower
    info_game._click((GRID_OFFSET_X + TILE_SIZE // 2, GRID_OFFSET_Y + TILE_SIZE // 2))
    assert info_game.selected_tower is before_selected and not info_game.info_modal_open
    assert not info_game.paused

    info_game.open_info_modal()
    info_game.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
    assert not info_game.info_modal_open and not info_game.paused
    assert TOWER_DATA["Rocket Launcher"]["cost"] == 1800
    assert TOWER_DATA["Tesla Arc"]["cost"] == 4500
    assert TOWER_DATA["Railgun Sniper"]["cost"] == 8000
    assert Tower(0, 0, "Single Shooter").max_range_level == 8
    assert Tower(0, 0, "Rocket Launcher").max_range_level == 6
    assert Tower(0, 0, "Tesla Arc").max_range_level == 10
    assert Tower(0, 0, "Railgun Sniper").max_range_level == 5
    print("Self-test passed: 1600x1000 layout, route, 2-second inter-wave, relocation, cinematic CAS, milestone bosses, warnings, Obelisk, sell, range caps, and rendering.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Last Light endless zombie tower defense")
    parser.add_argument("--self-test", action="store_true", help="Run a headless gameplay smoke test")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        pygame.quit()
        return
    Game().run()


if __name__ == "__main__":
    main()