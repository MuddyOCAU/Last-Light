"""Lightweight simulation entities and procedural battlefield drawing."""

from __future__ import annotations

import math
import random

import pygame

from settings import COLORS, GRID_OFFSET_X, GRID_OFFSET_Y, PATH_POINTS, TILE_SIZE, TOWER_DATA


def point_on_route(distance: float) -> tuple[float, float]:
    remaining = distance
    for start, end in zip(PATH_POINTS, PATH_POINTS[1:]):
        length = math.dist(start, end)
        if remaining <= length:
            ratio = remaining / max(length, 1)
            return start[0] + (end[0] - start[0]) * ratio, start[1] + (end[1] - start[1]) * ratio
        remaining -= length
    return PATH_POINTS[-1]


def route_length() -> float:
    return sum(math.dist(start, end) for start, end in zip(PATH_POINTS, PATH_POINTS[1:]))


def route_heading(distance: float) -> float:
    remaining = max(0, distance)
    for start, end in zip(PATH_POINTS, PATH_POINTS[1:]):
        length = math.dist(start, end)
        if remaining <= length:
            return math.atan2(end[1] - start[1], end[0] - start[0])
        remaining -= length
    return math.atan2(PATH_POINTS[-1][1] - PATH_POINTS[-2][1],
                      PATH_POINTS[-1][0] - PATH_POINTS[-2][0])


def _octagon(cx: int, cy: int, half_width: int, half_height: int) -> list[tuple[int, int]]:
    return [(cx - half_width // 2, cy - half_height), (cx + half_width // 2, cy - half_height),
            (cx + half_width, cy - half_height // 2), (cx + half_width, cy + half_height // 2),
            (cx + half_width // 2, cy + half_height), (cx - half_width // 2, cy + half_height),
            (cx - half_width, cy + half_height // 2), (cx - half_width, cy - half_height // 2)]


def _make_tower_base() -> pygame.Surface:
    sprite = pygame.Surface((64, 64), pygame.SRCALPHA)
    pygame.draw.ellipse(sprite, (12, 14, 13, 145), (7, 11, 52, 48))
    pygame.draw.polygon(sprite, (25, 29, 29), _octagon(32, 33, 30, 27))
    pygame.draw.polygon(sprite, (91, 96, 89), _octagon(32, 30, 29, 27))
    pygame.draw.polygon(sprite, (64, 69, 64), _octagon(32, 29, 25, 22))
    pygame.draw.polygon(sprite, (106, 105, 91), _octagon(32, 27, 21, 17))
    pygame.draw.polygon(sprite, (41, 46, 44), _octagon(32, 29, 17, 14), 2)
    pygame.draw.ellipse(sprite, (27, 30, 27), (18, 30, 10, 5))
    pygame.draw.ellipse(sprite, (34, 32, 27), (35, 40, 9, 4))
    for x, y in ((12, 22), (52, 22), (12, 47), (52, 47)):
        pygame.draw.circle(sprite, (25, 29, 28), (x, y), 4)
        pygame.draw.circle(sprite, (145, 145, 128), (x, y), 2)
        pygame.draw.line(sprite, (49, 53, 49), (x - 1, y), (x + 1, y), 1)
    pygame.draw.line(sprite, (135, 136, 121), (22, 18), (42, 18), 2)
    pygame.draw.rect(sprite, (27, 30, 28), (25, 48, 14, 4))
    for stripe_x in (27, 32, 37):
        pygame.draw.line(sprite, (149, 130, 77), (stripe_x, 48), (stripe_x + 2, 52), 2)
    return sprite


def _make_tower_housing(kind: str, tier: int, color: tuple[int, int, int]) -> pygame.Surface:
    sprite = pygame.Surface((64, 64), pygame.SRCALPHA)
    if kind == "ballistic":
        barrel_count = (1, 3, 4)[min(tier, 3) - 1]
        offsets = [round((index - (barrel_count - 1) / 2) * 7) for index in range(barrel_count)]
        for offset in offsets:
            x = 32 + offset
            pygame.draw.line(sprite, (25, 31, 31), (x, 34), (x, 4), 8)
            pygame.draw.line(sprite, (117, 131, 127), (x, 32), (x, 5), 5)
            pygame.draw.line(sprite, (190, 201, 188), (x - 1, 28), (x - 1, 7), 1)
            pygame.draw.circle(sprite, (22, 28, 29), (x, 5), 3)
        for x in (13, 51):
            pygame.draw.circle(sprite, (34, 41, 40), (x, 38), 8)
            pygame.draw.circle(sprite, (113, 120, 108), (x, 38), 6, 2)
            for vent_y in (35, 39, 42):
                pygame.draw.line(sprite, (31, 38, 37), (x - 3, vent_y), (x + 3, vent_y), 1)
    elif kind == "rocket":
        tube_positions = ((32, 13), (32, 31)) if tier == 1 else (
            (22, 13), (42, 13), (22, 31), (42, 31))
        for x, y in tube_positions:
                pygame.draw.circle(sprite, (23, 29, 30), (x, y), 8)
                pygame.draw.circle(sprite, (148, 153, 142), (x, y), 6, 2)
                pygame.draw.circle(sprite, (15, 19, 20), (x, y - 1), 4)
                pygame.draw.polygon(sprite, (188, 70, 56), [(x - 3, y - 2), (x + 3, y - 2), (x, y - 6)])
    elif kind == "obelisk":
        pygame.draw.polygon(sprite, (20, 22, 25), _octagon(32, 34, 29, 22))
        pygame.draw.polygon(sprite, (179, 126, 45), _octagon(32, 30, 24, 17))
        pygame.draw.polygon(sprite, (26, 28, 31), _octagon(32, 28, 18, 13))
        pygame.draw.circle(sprite, (242, 191, 72), (32, 27), 11)
        pygame.draw.circle(sprite, (255, 244, 178), (32, 27), 7)
        pygame.draw.circle(sprite, (255, 132, 42), (32, 27), 3)
        for angle in (0, math.pi / 2, math.pi, 3 * math.pi / 2):
            px = 32 + int(math.cos(angle) * 21)
            py = 27 + int(math.sin(angle) * 21)
            pygame.draw.line(sprite, (191, 150, 73), (32, 27), (px, py), 5)
            pygame.draw.circle(sprite, (39, 41, 42), (px, py), 7)
            pygame.draw.circle(sprite, (255, 210, 111), (px, py), 3)
    elif kind == "tesla":
        pygame.draw.line(sprite, (32, 41, 58), (32, 42), (32, 9), 6)
        pygame.draw.line(sprite, (67, 101, 166), (32, 40), (32, 11), 2)
        for y in (19, 25, 31):
            pygame.draw.arc(sprite, (69, 103, 172), (24, y - 4, 16, 8), 0.1, 3.05, 2)
        for x, y in ((22, 17), (42, 17), (22, 39), (42, 39)):
            pygame.draw.rect(sprite, (160, 163, 147), (x - 3, y - 3, 6, 7), border_radius=2)
            pygame.draw.line(sprite, (104, 109, 101), (x - 2, y - 2), (x - 2, y + 2), 1)
        pygame.draw.circle(sprite, (41, 48, 45), (32, 8), 8)
        pygame.draw.circle(sprite, (87, 96, 87), (32, 8), 5)
    else:
        barrel_xs = (32,) if tier == 1 else (25, 39)
        for barrel_x in barrel_xs:
            pygame.draw.line(sprite, (31, 39, 41), (barrel_x, 36), (barrel_x, 2), 8)
            pygame.draw.line(sprite, (117, 141, 147), (barrel_x, 34), (barrel_x, 3), 5)
        rail_xs = (23, 41) if tier == 1 else (15, 29, 35, 49)
        for rail_x in rail_xs:
            pygame.draw.line(sprite, (76, 62, 112), (rail_x, 30), (rail_x, 7), 2)
            for y in (11, 21, 30):
                pygame.draw.circle(sprite, (119, 96, 171), (rail_x, y), 1)

    pygame.draw.ellipse(sprite, (20, 26, 26), (14, 20, 36, 34))
    pygame.draw.polygon(sprite, (42, 51, 51), _octagon(32, 34, 17, 13))
    pygame.draw.polygon(sprite, color, _octagon(32, 31, 15, 12))
    pygame.draw.polygon(sprite, tuple(min(255, channel + 18) for channel in color), _octagon(32, 28, 9, 6))
    pygame.draw.line(sprite, (153, 157, 143), (25, 25), (39, 25), 2)
    pygame.draw.circle(sprite, (37, 45, 44), (32, 32), 3)
    for stripe_x in (22, 26, 42):
        pygame.draw.line(sprite, (27, 31, 30), (stripe_x, 42), (stripe_x + 3, 46), 2)
    pygame.draw.line(sprite, (151, 130, 78), (24, 42), (26, 45), 1)
    if kind == "tesla" and tier > 1:
        emitter_xs = (22, 42) if tier == 2 else (16, 32, 48)
        for emitter_x in emitter_xs:
            pygame.draw.line(sprite, (32, 41, 58), (emitter_x, 34), (emitter_x, 9), 4)
            pygame.draw.line(sprite, (67, 101, 166), (emitter_x, 32), (emitter_x, 11), 2)
            for coil_y in (17, 23, 29):
                pygame.draw.arc(sprite, (69, 103, 172), (emitter_x - 6, coil_y - 3, 12, 6), 0.1, 3.05, 2)
            for insulator_y in (13, 31):
                pygame.draw.rect(sprite, (160, 163, 147), (emitter_x - 3, insulator_y, 6, 4), border_radius=1)
    return sprite


def _make_enemy_sprite(enemy_type: str, skin: tuple[int, int, int], seed: int) -> pygame.Surface:
    randomizer = random.Random(seed)
    size = 75 if enemy_type == "Boss" else (65 if enemy_type == "Brute" else 60)
    center = size // 2
    sprite = pygame.Surface((size, size), pygame.SRCALPHA)
    scale = size / 48
    clothing_options = ((73, 91, 72), (99, 73, 68), (73, 83, 91), (111, 93, 62))
    clothing = clothing_options[randomizer.randrange(len(clothing_options))]
    if enemy_type == "Runner":
        clothing = (116, 48, 47)
    torso_width = 13 if enemy_type == "Runner" else (24 if enemy_type in ("Brute", "Boss") else 19)
    torso_top = int(center - 2 * scale)
    torso_bottom = int(center + 15 * scale)
    torso = [(center - torso_width // 2, torso_top), (center + torso_width // 2, torso_top),
             (center + torso_width // 2 - 2, torso_bottom), (center - torso_width // 2 + 2, torso_bottom)]
    pygame.draw.polygon(sprite, (31, 37, 34), [(x + 1, y + 2) for x, y in torso])
    pygame.draw.polygon(sprite, clothing, torso)
    pygame.draw.line(sprite, tuple(min(255, c + 35) for c in clothing), (center - 3, torso_top + 3), (center - 3, torso_bottom - 3), 2)
    for leg_x in (center - 6, center + 5):
        pygame.draw.line(sprite, (40, 46, 40), (leg_x, torso_bottom - 1), (leg_x - 2, torso_bottom + int(7 * scale)), 4)
        pygame.draw.ellipse(sprite, (49, 49, 39), (leg_x - 5, torso_bottom + int(5 * scale), 9, 5))
    head_y = int(center - 12 * scale)
    head_radius = max(5, int(6 * scale))
    pygame.draw.ellipse(sprite, (38, 42, 37), (center - head_radius - 1, head_y - head_radius - 1, head_radius * 2 + 2, head_radius * 2 + 3))
    pygame.draw.ellipse(sprite, skin, (center - head_radius, head_y - head_radius, head_radius * 2, head_radius * 2))
    pygame.draw.line(sprite, tuple(max(0, c - 34) for c in skin), (center - 3, head_y + 2), (center + 3, head_y + 2), 2)
    if enemy_type == "Brute":
        pygame.draw.ellipse(sprite, (50, 58, 60), (center - 8, head_y - 8, 16, 10))
        pygame.draw.line(sprite, (179, 185, 176), (center - 4, head_y - 5), (center + 4, head_y - 5), 1)
        for pad_x in (center - 13, center + 9):
            pygame.draw.polygon(sprite, (34, 42, 44), [(pad_x, torso_top + 1), (pad_x + 6, torso_top - 2), (pad_x + 9, torso_top + 6), (pad_x + 2, torso_top + 9)])
            pygame.draw.line(sprite, (132, 145, 142), (pad_x + 2, torso_top + 1), (pad_x + 7, torso_top + 6), 1)
    elif enemy_type == "Boss":
        pygame.draw.ellipse(sprite, (57, 48, 46), (center - 10, head_y - 9, 20, 15))
        pygame.draw.ellipse(sprite, (132, 67, 68), (center - 6, head_y - 6, 12, 9))
        for plate_y in (center - 1, center + 7):
            pygame.draw.arc(sprite, (162, 169, 155), (center - 15, plate_y - 7, 30, 17), 0.2, 2.9, 3)
        pygame.draw.circle(sprite, (240, 88, 63), (center + 5, center + 3), 3)
        pygame.draw.circle(sprite, (255, 191, 113), (center + 5, center + 3), 1)
    else:
        hair = (randomizer.randrange(35, 76), randomizer.randrange(35, 65), randomizer.randrange(30, 53))
        pygame.draw.arc(sprite, hair, (center - 7, head_y - 8, 14, 12), 0.2, 2.9, 3)
        if randomizer.random() < 0.34:
            pygame.draw.line(sprite, (164, 167, 146), (center - 5, torso_top + 4), (center + 4, torso_bottom - 3), 2)
    if enemy_type == "Runner":
        pygame.draw.line(sprite, (197, 62, 54), (center - 4, torso_top + 3), (center + 4, torso_bottom - 2), 3)
    return sprite


class Enemy:
    PROFILES = {
        "Walker": (1.0, 1.0, 8, (109, 157, 97)),
        "Runner": (0.58, 1.65, 11, (207, 165, 91)),
        "Brute": (3.4, 0.62, 18, (153, 101, 82)),
        "Boss": (12.0, 0.48, 65, (152, 74, 80)),
        "MilestoneBoss": (1.0, 0.38, 500, (126, 52, 62)),
    }

    def __init__(self, wave: int, enemy_type: str, max_hp_override: int | None = None):
        hp_scale = 1.15 ** max(0, wave - 1)
        speed_scale = 1.012 ** max(0, wave - 1)
        hp_factor, speed_factor, self.reward, self.color = self.PROFILES[enemy_type]
        self.enemy_type = enemy_type
        self.max_hp = max(1, int(max_hp_override)) if max_hp_override is not None else max(1, int(31 * hp_scale * hp_factor))
        self.hp = float(self.max_hp)
        world_scale = TILE_SIZE / 64
        self.speed = min(210 * world_scale, 43 * world_scale * speed_scale * speed_factor)
        self.slow_timer = 0.0
        self.burn_slow = False
        self.distance = -random.uniform(0, 18)
        self.radius = {"Walker": 15, "Runner": 12.5, "Brute": 18.75, "Boss": 27.5,
                       "MilestoneBoss": 38.0}[enemy_type]
        self.animation_time = random.random() * math.tau
        self.hit_flash = 0.0
        sprite_type = "Boss" if enemy_type == "MilestoneBoss" else enemy_type
        self.sprite = _make_enemy_sprite(sprite_type, self.color, random.randrange(1_000_000))
        self.alive = True

    @property
    def position(self) -> tuple[float, float]:
        return point_on_route(max(0, self.distance))

    def update(self, dt: float) -> bool:
        self.slow_timer = max(0, self.slow_timer - dt)
        self.animation_time += dt * (9 if self.enemy_type == "Runner" else 4.5)
        self.hit_flash = max(0, self.hit_flash - dt)
        movement_multiplier = 0.5 if self.burn_slow else (0.55 if self.slow_timer > 0 else 1)
        self.distance += self.speed * movement_multiplier * dt
        return self.distance >= route_length()

    def draw(self, surface: pygame.Surface, font: pygame.font.Font) -> None:
        x, y = self.position
        center = (int(x), int(y))
        pygame.draw.ellipse(surface, (17, 22, 20), (x - self.radius * 1.3, y + self.radius * 0.45, self.radius * 2.6, self.radius * 0.8))
        if self.enemy_type == "MilestoneBoss":
            armor = (int(x - self.radius), int(y - self.radius - 18), int(self.radius * 2), int(self.radius * 0.85))
            pygame.draw.rect(surface, (69, 48, 49), armor)
            pygame.draw.rect(surface, (177, 83, 83), armor, 3)
            for plate_x in (int(x - self.radius * 0.65), int(x), int(x + self.radius * 0.65)):
                pygame.draw.circle(surface, (172, 132, 91), (plate_x, int(y - 2)), 5)
                pygame.draw.circle(surface, (52, 45, 43), (plate_x, int(y - 2)), 2)
        frame = self.sprite.copy()
        swing = math.sin(self.animation_time) * (5 if self.enemy_type == "Runner" else 3)
        arm_color = (96, 123, 80) if self.enemy_type != "Boss" else (125, 86, 75)
        for side in (-1, 1):
            shoulder = (frame.get_width() // 2 + side * 8, frame.get_height() // 2 - 2)
            elbow = (shoulder[0] + side * 9, shoulder[1] + int(swing * side))
            hand = (elbow[0] + side * 5, elbow[1] + int(3 * math.cos(self.animation_time)))
            pygame.draw.lines(frame, (33, 39, 35), False, (shoulder, elbow, hand), 7)
            pygame.draw.lines(frame, arm_color, False, (shoulder, elbow, hand), 4)
            pygame.draw.circle(frame, arm_color, hand, 3)
        angle = -math.degrees(route_heading(self.distance)) - 90
        rotated = pygame.transform.rotate(frame, angle)
        surface.blit(rotated, rotated.get_rect(center=center))
        bar_width = self.radius * 2 + (95 if self.enemy_type == "MilestoneBoss" else 5)
        bar_y = int(y - self.radius - (38 if self.enemy_type == "MilestoneBoss" else 12))
        bar_height = 10 if self.enemy_type == "MilestoneBoss" else 5
        bar = pygame.Rect(int(x - bar_width / 2), bar_y, int(bar_width), bar_height)
        pygame.draw.rect(surface, (40, 35, 32), bar, border_radius=2)
        fill = bar.copy()
        fill.width = max(0, int(bar.width * self.hp / self.max_hp))
        pygame.draw.rect(surface, COLORS["red"], fill, border_radius=2)
        pygame.draw.rect(surface, (206, 210, 192), bar, 1, border_radius=2)
        if self.enemy_type in ("Boss", "MilestoneBoss"):
            crown_x, crown_y = bar.left - 10, bar.centery
            pygame.draw.polygon(surface, (243, 194, 88), [(crown_x - 5, crown_y + 3), (crown_x - 4, crown_y - 4),
                                                         (crown_x, crown_y), (crown_x + 3, crown_y - 5),
                                                         (crown_x + 5, crown_y + 3)])
        if self.enemy_type == "Brute" and self.hit_flash > 0:
            for spark_x, spark_y in ((x - 14, y - 4), (x + 15, y + 2)):
                pygame.draw.line(surface, (255, 223, 129), (spark_x - 3, spark_y - 2), (spark_x + 2, spark_y + 2), 2)
                pygame.draw.line(surface, (255, 223, 129), (spark_x + 1, spark_y - 4), (spark_x - 1, spark_y + 3), 1)


class Tower:
    DAMAGE_LEVEL_CAPS = {"ballistic": 12, "rocket": 10, "tesla": 15, "railgun": 20, "obelisk": 25}
    EVOLUTIONS = {
        "ballistic": ((2, "Triple Shooter", 360), (3, "Quad Shooter", 530)),
        "rocket": ((2, "Double Rocket", 40_000),),
        "tesla": ((2, "Double Tesla", 10_000), (3, "Triple Tesla", 50_000)),
        "railgun": ((2, "Double Railgun", 75_000),),
    }
    MAX_FIRE_RATE = 7.7
    RANGE_LEVEL_CAPS = {"ballistic": 8, "rocket": 6, "tesla": 10, "railgun": 5, "obelisk": 10}

    def __init__(self, col: int, row: int, tower_name: str):
        self.col, self.row = col, row
        self.name = tower_name
        self.data = TOWER_DATA[tower_name]
        self.kind = self.data["kind"]
        self.tier = 3 if tower_name == "OBELISK" else 1
        self.damage_level = 0
        self.rate_level = 0
        self.range_level = 0
        self.cooldown = random.random() * 0.2
        self.angle = -math.pi / 2
        self.target_angle = self.angle
        self.flash = 0.0
        self.recoil = 0.0
        self.redeploy_cooldown = 0.0
        self.total_invested = self.data["cost"]
        self.obelisk_base_damage = 2_000_000 if tower_name == "OBELISK" else 0
        self.post_wave_100 = False
        self.center = (GRID_OFFSET_X + col * TILE_SIZE + TILE_SIZE / 2,
                       GRID_OFFSET_Y + row * TILE_SIZE + TILE_SIZE / 2)
        self.base_sprite = pygame.transform.smoothscale(_make_tower_base(), (TILE_SIZE, TILE_SIZE))
        self.housing_sprite = pygame.transform.smoothscale(
            _make_tower_housing(self.kind, self.tier, self.data["color"]), (TILE_SIZE, TILE_SIZE))
        self.sprite_tier = self.tier

    @property
    def damage(self) -> float:
        if self.kind == "obelisk":
            if self.damage_level <= 15:
                return self.obelisk_base_damage * (1.20 ** self.damage_level)
            return self.obelisk_base_damage * (1.20 ** 15) * (2.5 ** (self.damage_level - 15))
        upgrade_multiplier = {
            "ballistic": 2.0,
            "rocket": 2.25,
            "tesla": 2.25,
            "railgun": 2.5,
        }[self.kind] ** self.damage_level
        return self.data["damage"] * upgrade_multiplier * (1 + (self.tier - 1) * 0.7)

    @property
    def rate(self) -> float:
        if self.kind == "obelisk":
            return 1 / min(2.26, 0.80 + self.rate_level * 0.02)
        base_interval = self.data["rate"] * (0.84 ** self.rate_level) / (1 + (self.tier - 1) * 0.17)
        return max(1 / self.MAX_FIRE_RATE, base_interval)

    @property
    def fire_rate(self) -> float:
        if self.kind == "obelisk":
            return min(2.26, 0.80 + self.rate_level * 0.02)
        return min(self.MAX_FIRE_RATE, 1 / self.rate)

    @property
    def max_damage_level(self) -> int:
        bonus = 2 if self.post_wave_100 else 0
        return self.DAMAGE_LEVEL_CAPS[self.kind] + bonus

    @property
    def damage_maxed(self) -> bool:
        return self.damage_level >= self.max_damage_level

    @property
    def rate_maxed(self) -> bool:
        if self.kind == "obelisk":
            return self.rate_level >= 73
        return self.fire_rate >= self.MAX_FIRE_RATE - 1e-9

    def range_maxed(self) -> bool:
        return self.range_level >= self.RANGE_LEVEL_CAPS[self.kind]

    @property
    def max_range_level(self) -> int:
        return self.RANGE_LEVEL_CAPS[self.kind]

    def can_upgrade(self, stat: str) -> bool:
        if stat == "range":
            return not self.range_maxed()
        if self.kind == "obelisk":
            if stat == "damage":
                return not self.damage_maxed
            if stat == "rate":
                return not self.rate_maxed
            return False
        if stat == "damage":
            return not self.damage_maxed
        if stat == "rate":
            return not self.rate_maxed
        return stat == "range"

    @property
    def range(self) -> float:
        if self.kind == "obelisk":
            base_range = self.data["range"]
            return base_range + self.range_level * ((9 * TILE_SIZE - base_range) / 10)
        return self.data["range"] * (1 + self.range_level * 0.15)

    def upgrade_cost(self, stat: str) -> int:
        level = getattr(self, f"{stat}_level")
        if self.kind == "obelisk":
            if stat == "damage":
                return int(500_000 * (1.35 ** level))
            if stat == "rate":
                return int(500_000 * (1.06 ** level))
            if stat == "range":
                return int(500_000 * (1.20 ** level))
            return 0
        base = {"damage": 70, "rate": 75, "range": 65}[stat]
        return int(base * (1.85 ** level))

    def evolve_cost(self) -> int:
        evolution = next((entry for entry in self.EVOLUTIONS[self.kind] if entry[0] == self.tier + 1), None)
        return evolution[2] if evolution else 0

    def evolution_name(self) -> str | None:
        evolution = next((entry for entry in self.EVOLUTIONS[self.kind] if entry[0] == self.tier + 1), None)
        return evolution[1] if evolution else None

    def can_evolve(self) -> bool:
        return self.evolution_name() is not None

    def draw(self, surface: pygame.Surface, selected: bool = False) -> None:
        x, y = self.center
        surface.blit(self.base_sprite, self.base_sprite.get_rect(center=self.center))
        if self.kind == "obelisk":
            spin = pygame.time.get_ticks() * 0.002
            pygame.draw.circle(surface, (255, 164, 53), (int(x), int(y - 8)), 9, 2)
            core = (int(x + math.cos(spin) * 8), int(y - 8 + math.sin(spin) * 8))
            pygame.draw.circle(surface, (255, 244, 190), core, 4)
        if self.sprite_tier != self.tier:
            self.housing_sprite = pygame.transform.smoothscale(
                _make_tower_housing(self.kind, self.tier, self.data["color"]), (TILE_SIZE, TILE_SIZE))
            self.sprite_tier = self.tier
        rotated = pygame.transform.rotate(self.housing_sprite, -math.degrees(self.angle) - 90)
        recoil_distance = self.recoil * 3
        housing_center = (int(x - math.cos(self.angle) * recoil_distance),
                          int(y - math.sin(self.angle) * recoil_distance))
        surface.blit(rotated, rotated.get_rect(center=housing_center))
        if self.kind == "tesla" and self.flash > 0:
            apex = (int(x + math.cos(self.angle) * 23), int(y + math.sin(self.angle) * 23))
            pygame.draw.circle(surface, (62, 111, 121), apex, 5)
            pygame.draw.circle(surface, (170, 223, 224), apex, 2)
        elif self.kind == "railgun":
            charge = 1 - min(1, max(0, self.cooldown) / self.rate)
            direction = (math.cos(self.angle), math.sin(self.angle))
            perpendicular = (-direction[1], direction[0])
            glow = (int(49 + charge * 57), int(43 + charge * 44), int(73 + charge * 78))
            for offset in (-7, 7):
                start = (int(x + direction[0] * 5 + perpendicular[0] * offset),
                         int(y + direction[1] * 5 + perpendicular[1] * offset))
                end = (int(x + direction[0] * (8 + charge * 17) + perpendicular[0] * offset),
                       int(y + direction[1] * (8 + charge * 17) + perpendicular[1] * offset))
                pygame.draw.line(surface, glow, start, end, 2)
        if self.flash > 0:
            tip = (x + math.cos(self.angle) * 25, y + math.sin(self.angle) * 25)
            pygame.draw.circle(surface, (255, 225, 133), (int(tip[0]), int(tip[1])), 8)
            pygame.draw.circle(surface, (255, 248, 198), (int(tip[0]), int(tip[1])), 4)
        if selected:
            pygame.draw.polygon(surface, (245, 230, 169), _octagon(int(x), int(y), 28, 28), 2)


class Projectile:
    def __init__(self, origin: tuple[float, float], target: Enemy, damage: float, kind: str, color: tuple[int, int, int]):
        self.x, self.y = origin
        self.target = target
        self.damage = damage
        self.kind = kind
        self.color = color
        self.speed = (470 if kind != "rocket" else 290) * (TILE_SIZE / 64)
        self.dead = False
        self.trail: list[tuple[float, float]] = []

    def update(self, dt: float) -> tuple[bool, tuple[float, float]]:
        if not self.target.alive:
            self.dead = True
            return False, (self.x, self.y)
        target_x, target_y = self.target.position
        distance = math.hypot(target_x - self.x, target_y - self.y)
        self.trail.append((self.x, self.y))
        self.trail = self.trail[-5:]
        if distance <= self.speed * dt + self.target.radius:
            self.x, self.y = target_x, target_y
            self.dead = True
            return True, (target_x, target_y)
        angle = math.atan2(target_y - self.y, target_x - self.x)
        self.x += math.cos(angle) * self.speed * dt
        self.y += math.sin(angle) * self.speed * dt
        return False, (self.x, self.y)

    def draw(self, surface: pygame.Surface) -> None:
        for index, (x, y) in enumerate(self.trail):
            pygame.draw.circle(surface, self.color, (int(x), int(y)), max(1, index + 1))
        radius = 5 if self.kind == "rocket" else 3
        pygame.draw.circle(surface, (255, 231, 160), (int(self.x), int(self.y)), radius)


class Particle:
    def __init__(self, x: float, y: float, color: tuple[int, int, int], speed: float | None = None):
        angle = random.random() * math.tau
        velocity = speed or random.uniform(35, 180)
        self.x, self.y = x, y
        self.vx, self.vy = math.cos(angle) * velocity, math.sin(angle) * velocity
        self.color = color
        self.life = self.max_life = random.uniform(0.22, 0.62)
        self.radius = random.randint(2, 5)

    def update(self, dt: float) -> None:
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vx *= 0.97
        self.vy *= 0.97
        self.life -= dt

    def draw(self, surface: pygame.Surface) -> None:
        if self.life > 0:
            radius = max(1, int(self.radius * self.life / self.max_life))
            pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), radius)


class FloatingText:
    def __init__(self, x: float, y: float, text: str, color: tuple[int, int, int]):
        self.x, self.y, self.text, self.color = x, y, text, color
        self.life = 0.8

    def update(self, dt: float) -> None:
        self.y -= 27 * dt
        self.life -= dt

    def draw(self, surface: pygame.Surface, font: pygame.font.Font) -> None:
        label = font.render(self.text, True, self.color)
        surface.blit(label, (self.x - label.get_width() / 2, self.y - label.get_height() / 2))