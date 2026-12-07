"""HUD, upgrade panel, and procedural map rendering."""

from __future__ import annotations

import math
import random
from copy import copy

import pygame

from settings import BOARD_WIDTH, COLORS, GRID_COLS, GRID_OFFSET_X, GRID_OFFSET_Y, GRID_ROWS, HEIGHT, PATH_CELLS, PATH_POINTS, SIDEBAR_WIDTH, TILE_SIZE, TOWER_DATA, WIDTH


class UI:
    RANGE_COLORS = {
        "ballistic": (177, 255, 91),
        "rocket": (255, 119, 68),
        "tesla": (80, 224, 255),
        "railgun": (218, 120, 255),
        "obelisk": (255, 191, 74),
    }

    def __init__(self):
        self.scale = WIDTH / 1280
        self.font = pygame.font.SysFont("trebuchetms", round(17 * self.scale), bold=True)
        self.small = pygame.font.SysFont("trebuchetms", round(13 * self.scale))
        self.large = pygame.font.SysFont("trebuchetms", round(32 * self.scale), bold=True)
        self.buttons: dict[str, pygame.Rect] = {}
        self.terrain = {(col, row): self._make_terrain_tile(col, row)
                        for row in range(GRID_ROWS) for col in range(GRID_COLS)}
        self.a10_sprite, self.a10_shadow = self._make_a10_sprites()
        self.a10_shadow = pygame.transform.smoothscale(
            self.a10_shadow,
            (round(self.a10_shadow.get_width() * 1.15), round(self.a10_shadow.get_height() * 1.15)))
        self.a10_shadow.set_alpha(150)
        self.blast_overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)

    def u(self, value: float) -> int:
        return round(value * self.scale)

    def draw_range_ring(self, surface: pygame.Surface, center: tuple[float, float],
                        radius: float, color: tuple[int, int, int]) -> None:
        center = (int(center[0]), int(center[1]))
        radius = max(1, int(radius))
        diameter = radius * 2 + 6
        fill_surface = pygame.Surface((diameter, diameter), pygame.SRCALPHA)
        fill_center = (diameter // 2, diameter // 2)
        pygame.draw.circle(fill_surface, (*color, 30), fill_center, radius)
        surface.blit(fill_surface, (center[0] - diameter // 2, center[1] - diameter // 2))
        pygame.draw.circle(surface, (8, 11, 10), center, radius + 2, 1)
        pygame.draw.circle(surface, color, center, radius, 4)

    def _make_a10_sprites(self) -> tuple[pygame.Surface, pygame.Surface]:
        sprite = pygame.Surface((128, 96), pygame.SRCALPHA)
        shadow = pygame.Surface((128, 96), pygame.SRCALPHA)
        silhouette = [(112, 48), (94, 43), (70, 43), (69, 10), (58, 10), (52, 43),
                      (43, 41), (32, 27), (20, 28), (29, 45), (17, 48), (29, 52),
                      (20, 68), (32, 69), (43, 55), (52, 53), (58, 86), (69, 86),
                      (70, 53), (94, 53)]
        pygame.draw.polygon(shadow, (12, 16, 15, 235), silhouette)
        pygame.draw.ellipse(shadow, (12, 16, 15, 235), (31, 20, 25, 16))
        pygame.draw.ellipse(shadow, (12, 16, 15, 235), (31, 60, 25, 16))
        pygame.draw.polygon(sprite, (47, 54, 49), [(110, 48), (92, 42), (50, 42), (39, 38), (28, 29), (20, 30), (29, 45), (16, 48), (29, 51), (20, 66), (28, 67), (39, 58), (50, 54), (92, 54)])
        pygame.draw.polygon(sprite, (99, 103, 91), [(55, 42), (62, 11), (69, 11), (67, 45), (73, 85), (65, 85), (52, 54)])
        pygame.draw.ellipse(sprite, (35, 41, 39), (31, 21, 25, 15))
        pygame.draw.ellipse(sprite, (35, 41, 39), (31, 60, 25, 15))
        pygame.draw.ellipse(sprite, (136, 140, 123), (34, 23, 18, 11))
        pygame.draw.ellipse(sprite, (136, 140, 123), (34, 62, 18, 11))
        pygame.draw.ellipse(sprite, (22, 27, 27), (36, 25, 13, 7))
        pygame.draw.ellipse(sprite, (22, 27, 27), (36, 64, 13, 7))
        pygame.draw.polygon(sprite, (63, 71, 65), [(30, 34), (19, 29), (16, 33), (28, 45)])
        pygame.draw.polygon(sprite, (63, 71, 65), [(30, 62), (19, 67), (16, 63), (28, 51)])
        pygame.draw.polygon(sprite, (126, 128, 112), [(103, 46), (111, 48), (103, 50), (86, 51), (49, 51), (40, 54), (31, 65), (26, 64), (35, 50), (28, 48), (35, 46), (26, 32), (31, 31), (40, 42), (49, 45), (86, 45)])
        pygame.draw.polygon(sprite, (72, 81, 76), [(37, 46), (20, 38), (10, 37), (15, 47), (10, 58), (20, 57), (37, 50)])
        pygame.draw.line(sprite, (176, 175, 151), (47, 46), (94, 46), 1)
        pygame.draw.ellipse(sprite, (53, 105, 117), (81, 45, 13, 6))
        pygame.draw.line(sprite, (41, 48, 47), (108, 48), (116, 48), 3)
        return pygame.transform.rotate(sprite, -34), pygame.transform.rotate(shadow, -34)

    def _make_terrain_tile(self, col: int, row: int) -> pygame.Surface:
        rng = random.Random(col * 7919 + row * 104729)
        tile = pygame.Surface((TILE_SIZE, TILE_SIZE))
        if (col, row) not in PATH_CELLS:
            base = rng.choice(((48, 65, 50), (52, 69, 53), (45, 61, 48), (56, 70, 53)))
            tile.fill(base)
            for _ in range(25):
                x, y = rng.randrange(3, TILE_SIZE - 3), rng.randrange(3, TILE_SIZE - 3)
                tint = rng.choice(((63, 81, 60), (39, 54, 43), (70, 79, 56)))
                pygame.draw.line(tile, tint, (x, y), (x + rng.randrange(-3, 5), y + rng.randrange(2, 6)), 1)
            for _ in range(4):
                x, y = rng.randrange(5, TILE_SIZE - 5), rng.randrange(5, TILE_SIZE - 5)
                pygame.draw.ellipse(tile, (37, 51, 41), (x, y, rng.randrange(3, 8), 2))
            pygame.draw.line(tile, (66, 79, 59), (1, 1), (TILE_SIZE - 2, 1), 1)
            pygame.draw.line(tile, (34, 49, 39), (1, TILE_SIZE - 2), (TILE_SIZE - 2, TILE_SIZE - 2), 1)
        else:
            tile.fill((54, 59, 55))
            road = pygame.Rect(2, 2, TILE_SIZE - 4, TILE_SIZE - 4)
            pygame.draw.rect(tile, (68, 70, 63), road)
            pygame.draw.rect(tile, (43, 48, 46), road, 1)
            curb = (128, 124, 105)
            if (col, row - 1) not in PATH_CELLS:
                pygame.draw.line(tile, curb, (2, 3), (TILE_SIZE - 3, 3), 3)
            if (col, row + 1) not in PATH_CELLS:
                pygame.draw.line(tile, curb, (2, TILE_SIZE - 4), (TILE_SIZE - 3, TILE_SIZE - 4), 3)
            if (col - 1, row) not in PATH_CELLS:
                pygame.draw.line(tile, curb, (3, 2), (3, TILE_SIZE - 3), 3)
            if (col + 1, row) not in PATH_CELLS:
                pygame.draw.line(tile, curb, (TILE_SIZE - 4, 2), (TILE_SIZE - 4, TILE_SIZE - 3), 3)
            for _ in range(17):
                x, y = rng.randrange(7, TILE_SIZE - 7), rng.randrange(7, TILE_SIZE - 7)
                pygame.draw.line(tile, rng.choice(((77, 80, 72), (60, 65, 61), (82, 81, 71))),
                                 (x, y), (x + rng.randrange(-3, 4), y + rng.randrange(-3, 4)), 1)
            crack_x, crack_y = rng.randrange(12, TILE_SIZE - 12), rng.randrange(12, TILE_SIZE - 12)
            pygame.draw.lines(tile, (39, 43, 42), False,
                              ((crack_x, crack_y), (crack_x + 3, crack_y + 4),
                               (crack_x + 1, crack_y + 8), (crack_x + 5, crack_y + 12)), 1)
        return tile

    def text(self, surface: pygame.Surface, value: str, pos: tuple[int, int], color=COLORS["text"], font=None) -> None:
        surface.blit((font or self.font).render(value, True, color), pos)

    def _wrapped_text(self, surface: pygame.Surface, value: str, rect: pygame.Rect,
                      color=COLORS["text"], font=None, line_height: int | None = None) -> int:
        font = font or self.small
        words = value.split()
        lines: list[str] = []
        current = ""
        for word in words:
            candidate = f"{current} {word}".strip()
            if font.size(candidate)[0] <= rect.width:
                current = candidate
            else:
                if current:
                    lines.append(current)
                current = word
        if current:
            lines.append(current)
        step = line_height or round(font.get_height() * 1.35)
        y = rect.y
        for line in lines:
            self.text(surface, line, (rect.x, y), color, font)
            y += step
        return y

    def button(self, surface: pygame.Surface, key: str, label: str, rect: pygame.Rect,
               enabled: bool = True, active: bool = False, detail: str = "", center_detail: str = "") -> None:
        self.buttons[key] = rect
        fill = (64, 83, 68) if active else ((59, 72, 66) if enabled else (43, 49, 47))
        pygame.draw.rect(surface, fill, rect, border_radius=5)
        pygame.draw.rect(surface, (95, 116, 97) if enabled else (59, 67, 63), rect, 1, border_radius=5)
        label_color = COLORS["text"] if enabled else COLORS["muted"]
        self.text(surface, label, (rect.x + self.u(10), rect.y + self.u(6)), label_color, self.small)
        if center_detail:
            center_surface = self.small.render(center_detail, True, label_color)
            center_x = rect.centerx - center_surface.get_width() // 2
            surface.blit(center_surface, (center_x, rect.y + self.u(6)))
        if detail:
            detail_surface = self.small.render(detail, True, COLORS["gold"] if enabled else COLORS["muted"])
            surface.blit(detail_surface, (rect.right - self.u(8) - detail_surface.get_width(), rect.y + self.u(6)))

    def _draw_shop_tooltip(self, surface: pygame.Surface, game, name: str, rect: pygame.Rect) -> None:
        data = TOWER_DATA[name]
        summaries = {
            "Single Shooter": "Balanced ballistic fire",
            "Rocket Launcher": "Explosive splash damage",
            "Tesla Arc": "Chain lightning hits multiple targets",
            "Railgun Sniper": "High-velocity armor-piercing beam",
            "OBELISK": "2M plasma impact + 95% splash; burn slows 50%",
        }
        base_range_tiles = data["range"] / TILE_SIZE
        width, height = self.u(278), self.u(118)
        tooltip_rect = pygame.Rect(max(4, rect.left - width - self.u(12)), rect.top,
                                   width, height)
        overlay = pygame.Surface((tooltip_rect.width, tooltip_rect.height), pygame.SRCALPHA)
        overlay.fill((20, 27, 27, 230))
        surface.blit(overlay, tooltip_rect)
        accent = data["color"]
        pygame.draw.rect(surface, accent, tooltip_rect, 2, border_radius=6)
        y = tooltip_rect.y + self.u(10)
        self.text(surface, name, (tooltip_rect.x + self.u(12), y), accent, self.small)
        y += self.u(20)
        damage_text = f"DMG {data['damage']:,}" if name == "OBELISK" else f"DMG {data['damage']}"
        self.text(surface, f"COST ${data['cost']:,}", (tooltip_rect.x + self.u(12), y), COLORS["text"], self.small)
        y += self.u(18)
        self.text(surface, damage_text, (tooltip_rect.x + self.u(12), y), COLORS["text"], self.small)
        y += self.u(18)
        self.text(surface, f"RATE {data['rate']}/s   Base Range: {base_range_tiles:.1f} tiles",
                  (tooltip_rect.x + self.u(12), y), COLORS["muted"], self.small)
        y += self.u(20)
        role_font = pygame.font.SysFont("trebuchetms", round(11 * self.scale))
        self.text(surface, summaries[name], (tooltip_rect.x + self.u(12), y), COLORS["text"], role_font)

    def draw_map(self, surface: pygame.Surface, game) -> None:
        surface.fill(COLORS["ground"], (0, 0, BOARD_WIDTH, surface.get_height()))
        pygame.draw.rect(surface, (35, 43, 44), (0, 0, BOARD_WIDTH, GRID_OFFSET_Y))
        pygame.draw.line(surface, (80, 92, 84), (0, GRID_OFFSET_Y - 1), (BOARD_WIDTH, GRID_OFFSET_Y - 1), 2)
        title_font = pygame.font.SysFont("trebuchetms", round(26 * self.scale), bold=True)
        title = title_font.render("LAST LIGHT", True, COLORS["gold"])
        subtitle_font = pygame.font.SysFont("trebuchetms", round(12 * self.scale), bold=True)
        subtitle = subtitle_font.render("ENDLESS DEFENSE", True, COLORS["muted"])
        title_center = (BOARD_WIDTH // 2, self.u(21))
        surface.blit(title, title.get_rect(center=title_center))
        surface.blit(subtitle, subtitle.get_rect(center=(BOARD_WIDTH // 2, self.u(43))))
        for row in range(GRID_ROWS):
            for col in range(GRID_COLS):
                surface.blit(self.terrain[(col, row)], (GRID_OFFSET_X + col * TILE_SIZE, GRID_OFFSET_Y + row * TILE_SIZE))
        self._draw_bunker(surface, PATH_POINTS[0], fortified=False)
        base_x, base_y = PATH_POINTS[-1]
        armour_active = game.plated_armour_waves > 0 and game.plated_armour_hp > 0
        shield_active = game.energy_shield_waves > 0 and game.energy_shield_hp > 0
        self._draw_bunker(surface, (base_x, base_y), fortified=True, armoured=armour_active)
        if shield_active:
            shield_alpha = 1.0
        else:
            shield_alpha = game.energy_shield_fade / game.ENERGY_SHIELD_FADE_DURATION
        if shield_alpha > 0:
            self._draw_energy_shield(surface, (base_x, base_y), min(1.0, shield_alpha))

    def _draw_bunker(self, surface: pygame.Surface, center: tuple[float, float], fortified: bool,
                     armoured: bool = False) -> None:
        x, y = map(int, center)
        pygame.draw.ellipse(surface, (17, 24, 21), (x - 26, y + 14, 52, 14))
        body = pygame.Rect(x - 22, y - 19, 44, 37)
        if armoured:
            shadow_color, body_color, highlight_color = (43, 53, 61), (157, 171, 183), (218, 227, 234)
            inset_color, roof_color, trim_color = (91, 108, 121), (127, 145, 159), (225, 233, 239)
        else:
            shadow_color, body_color, highlight_color = (45, 54, 53), (111, 121, 111), (144, 151, 133)
            inset_color, roof_color, trim_color = (70, 82, 78), (83, 96, 91), (207, 204, 169)
        pygame.draw.rect(surface, shadow_color, (body.x + 2, body.y + 3, body.width, body.height), border_radius=3)
        pygame.draw.rect(surface, body_color, body, border_radius=3)
        pygame.draw.rect(surface, highlight_color, (body.x + 3, body.y + 3, body.width - 6, 8), border_radius=2)
        pygame.draw.rect(surface, inset_color, (body.x + 4, body.y + 12, body.width - 8, 20))
        pygame.draw.polygon(surface, roof_color, [(x - 25, y - 14), (x - 17, y - 24), (x + 17, y - 24), (x + 25, y - 14)])
        for slit_x in (x - 12, x, x + 12):
            pygame.draw.rect(surface, (24, 32, 32), (slit_x - 3, y - 3, 6, 3))
            pygame.draw.line(surface, highlight_color if armoured else (178, 191, 157),
                             (slit_x - 2, y - 2), (slit_x + 2, y - 2), 1)
        pygame.draw.rect(surface, (34, 41, 40), (x - 6, y + 5, 12, 14), border_radius=2)
        pygame.draw.rect(surface, highlight_color if armoured else (160, 167, 146), (x - 7, y + 3, 14, 3))
        if fortified:
            for sandbag_x in (x - 26, x + 19):
                bag_color = (151, 166, 178) if armoured else (117, 124, 103)
                pygame.draw.ellipse(surface, bag_color, (sandbag_x, y + 9, 10, 7))
            pygame.draw.line(surface, (173, 181, 151), (x + 16, y - 24), (x + 16, y - 38), 2)
            pygame.draw.polygon(surface, (177, 82, 65), [(x + 18, y - 36), (x + 29, y - 33), (x + 18, y - 29)])
            pygame.draw.line(surface, trim_color, (body.left, body.bottom - 3), (body.right, body.bottom - 3), 2)

    def _draw_energy_shield(self, surface: pygame.Surface, center: tuple[float, float], alpha: float) -> None:
        diameter = self.u(116)
        center_local = diameter // 2
        radius = self.u(52)
        bubble = pygame.Surface((diameter, diameter), pygame.SRCALPHA)
        pygame.draw.circle(bubble, (83, 190, 255, round(20 * alpha)), (center_local, center_local), radius)
        pygame.draw.circle(bubble, (113, 213, 255, round(12 * alpha)), (center_local, center_local), radius - self.u(5))
        pulse = 0.5 + 0.5 * math.sin(pygame.time.get_ticks() * 0.004)
        rim_alpha = round((150 + 70 * pulse) * alpha)
        pygame.draw.circle(bubble, (133, 225, 255, rim_alpha), (center_local, center_local), radius, max(1, self.u(2)))
        shimmer_rect = pygame.Rect(center_local - radius + self.u(5), center_local - radius + self.u(5),
                                   (radius - self.u(5)) * 2, (radius - self.u(5)) * 2)
        pygame.draw.arc(bubble, (205, 244, 255, round(175 * alpha)), shimmer_rect,
                        0.25 + pulse * 0.5, 1.5 + pulse * 0.5, max(1, self.u(2)))
        pygame.draw.arc(bubble, (113, 206, 255, round(130 * alpha)), shimmer_rect,
                        3.2 + pulse * 0.4, 4.4 + pulse * 0.4, max(1, self.u(1)))
        bubble_rect = bubble.get_rect(center=(round(center[0]), round(center[1])))
        surface.blit(bubble, bubble_rect)

    def draw_sidebar(self, surface: pygame.Surface, game) -> None:
        x0 = BOARD_WIDTH
        pygame.draw.rect(surface, COLORS["panel"], (x0, 0, SIDEBAR_WIDTH, surface.get_height()))
        pygame.draw.line(surface, (76, 91, 82), (x0, 0), (x0, surface.get_height()), 2)
        x = x0 + self.u(17)
        info_rect = pygame.Rect(x0 + SIDEBAR_WIDTH - self.u(86), self.u(10), self.u(32), self.u(32))
        hovered_info = info_rect.collidepoint(game.mouse_position)
        self.button(surface, "info", "", info_rect, True, hovered_info)
        gold = (240, 198, 84)
        pygame.draw.circle(surface, gold, (info_rect.centerx - self.u(2), info_rect.y + self.u(8)), self.u(3))
        stem = pygame.Rect(info_rect.centerx - self.u(4), info_rect.y + self.u(13), self.u(8), self.u(11))
        pygame.draw.polygon(surface, gold, [(stem.left, stem.top), (stem.right - self.u(1), stem.top),
                                              (stem.right - self.u(3), stem.bottom), (stem.left - self.u(2), stem.bottom)])
        pygame.draw.arc(surface, gold, (stem.left - self.u(4), stem.top - self.u(5), self.u(12), self.u(9)), 0.15, 2.7, 2)
        pygame.draw.arc(surface, gold, (stem.left - self.u(3), stem.bottom - self.u(3), self.u(12), self.u(9)), 0.2, 2.9, 2)
        sound_rect = pygame.Rect(x0 + SIDEBAR_WIDTH - self.u(46), self.u(10), self.u(36), self.u(32))
        self.button(surface, "sound", "", sound_rect, True)
        icon_x = sound_rect.left + self.u(7)
        icon_y = sound_rect.centery
        pygame.draw.polygon(surface, COLORS["text"], [(icon_x, icon_y - self.u(4)), (icon_x + self.u(5), icon_y - self.u(4)),
                                                       (icon_x + self.u(10), icon_y - self.u(8)), (icon_x + self.u(10), icon_y + self.u(8)),
                                                       (icon_x + self.u(5), icon_y + self.u(4)), (icon_x, icon_y + self.u(4))])
        if game.audio.muted:
            pygame.draw.line(surface, COLORS["red"], (icon_x + self.u(10), icon_y - self.u(8)),
                             (icon_x + self.u(20), icon_y + self.u(8)), 3)
            pygame.draw.line(surface, COLORS["red"], (icon_x + self.u(20), icon_y - self.u(8)),
                             (icon_x + self.u(10), icon_y + self.u(8)), 3)
        else:
            pygame.draw.arc(surface, COLORS["text"], (icon_x + self.u(8), icon_y - self.u(7), self.u(12), self.u(14)), -1.25, 1.25, 2)
            pygame.draw.arc(surface, (174, 224, 178), (icon_x + self.u(11), icon_y - self.u(10), self.u(18), self.u(20)), -1.25, 1.25, 1)
        self.text(surface, f"WAVE  {game.wave:03d}", (x, self.u(48)), COLORS["text"], self.large)
        self.text(surface, f"BASE  {max(0, game.base_hp)} / {game.base_max_hp}", (x, self.u(84)), COLORS["red"] if game.base_hp < 40 else COLORS["green"])
        cash_font = self.large if len(f"${game.cash:,}") <= 10 else pygame.font.SysFont("trebuchetms", round(26 * self.scale), bold=True)
        self.text(surface, f"${game.cash:,}", (x, self.u(108)), COLORS["gold"], cash_font)
        self.text(surface, f"KILLS  {game.total_kills:,}", (x, self.u(143)), COLORS["muted"])
        self.text(surface, "GAME SPEED", (x, self.u(168)), COLORS["muted"], self.small)
        for index, speed in enumerate((1, 2, 3)):
            self.button(surface, f"speed_{speed}", f"{speed}x", pygame.Rect(x + index * self.u(75), self.u(188), self.u(66), self.u(28)), True, game.speed == speed)
        self.text(surface, "DEFENSE NETWORK", (x, self.u(226)), COLORS["muted"], self.small)
        build_y = self.u(244)
        for index, (name, data) in enumerate(TOWER_DATA.items()):
            locked = not game.is_tower_unlocked(name)
            if name == "OBELISK":
                detail = game.obelisk_shop_detail()
            else:
                detail = "LOCK" if locked else (f"${data['cost']}" if game.cash >= data["cost"] else "SHORT")
            rect = pygame.Rect(x, build_y + index * self.u(34), self.u(242), self.u(30))
            selected = game.selected_build_type == name
            enabled = not locked
            if name == "OBELISK":
                enabled = enabled and game.can_purchase_obelisk()
            self.button(surface, f"build:{name}", name, rect, enabled, selected, detail)
            if game.shop_hover_name == name and game.shop_hover_timer >= 1.5:
                self._draw_shop_tooltip(surface, game, name, rect)
            pygame.draw.rect(surface, data["color"], (rect.x, rect.y, self.u(5), rect.height), border_radius=2)

        panel_y = self.u(428)
        tower = game.selected_tower
        if tower:
            panel_rect = pygame.Rect(x - self.u(8), panel_y - self.u(8), self.u(258), self.u(242))
            pygame.draw.rect(surface, (35, 44, 44), panel_rect, border_radius=8)
            pygame.draw.rect(surface, (70, 82, 74), panel_rect, 1, border_radius=8)
            self.text(surface, f"{tower.name.upper()}  T{tower.tier}", (x, panel_y), tower.data["color"])
            stat_y = panel_y + self.u(22)
            damage_text = f"DMG {int(tower.damage):,}"
            rate_text = f"RATE {tower.fire_rate:.1f}/s"
            self.text(surface, damage_text, (x, stat_y), COLORS["muted"], self.small)
            rate_surface = self.small.render(rate_text, True, COLORS["muted"])
            surface.blit(rate_surface, (x + self.u(242) - rate_surface.get_width(), stat_y))
            self.text(surface, f"RANGE {tower.range / TILE_SIZE:.1f} tiles", (x, panel_y + self.u(40)), COLORS["muted"], self.small)
            upgrade_stats = (("damage", "Damage +"), ("rate", "Fire Rate +"), ("range", "Range +"))
            for index, (stat, label) in enumerate(upgrade_stats):
                cost = tower.upgrade_cost(stat)
                maxed = not tower.can_upgrade(stat)
                if stat == "damage":
                    center_detail = f"({tower.damage_level}/{tower.max_damage_level})"
                elif stat == "rate":
                    if tower.kind == "obelisk":
                        center_detail = f"({tower.rate_level}/73)"
                    else:
                        center_detail = "MAX" if maxed else f"(Lv {tower.rate_level})"
                else:
                    center_detail = f"({tower.range_level}/{tower.max_range_level})"
                detail = "MAXED" if maxed else f"${cost:,}"
                enabled = not maxed and game.cash >= cost
                self.button(surface, f"upgrade:{stat}", label, pygame.Rect(x, panel_y + self.u(62 + index * 30), self.u(242), self.u(26)), enabled, False, detail, center_detail)
            evolve_y = panel_y + self.u(148)
            if tower.kind == "obelisk":
                self.text(surface, "ORBITAL CLASS", (x, evolve_y + self.u(5)), COLORS["gold"], self.small)
            elif tower.can_evolve():
                cost = tower.evolve_cost()
                self.button(surface, "evolve", f"Evolve: {tower.evolution_name()}", pygame.Rect(x, evolve_y, self.u(242), self.u(26)), game.cash >= cost, False, f"${cost:,}")
            else:
                self.text(surface, "UNIT AT MAX TIER", (x, evolve_y + self.u(5)), COLORS["muted"], self.small)
            self.button(surface, "move_turret", "Cancel Move" if game.move_mode else "Move Turret",
                        pygame.Rect(x, panel_y + self.u(178), self.u(242), self.u(26)), True, game.move_mode)
            refund = int(tower.total_invested * 0.15)
            self.button(surface, "sell_turret", f"Sell Turret (${refund:,})",
                        pygame.Rect(x, panel_y + self.u(208), self.u(242), self.u(26)), True)
        elif game.base_selected:
            panel_rect = pygame.Rect(x - self.u(8), panel_y - self.u(8), self.u(258), self.u(242))
            pygame.draw.rect(surface, (35, 44, 44), panel_rect, border_radius=8)
            pygame.draw.rect(surface, (70, 82, 74), panel_rect, 1, border_radius=8)
            self.text(surface, "BASE STATUS", (x, panel_y), COLORS["gold"])
            hp_color = COLORS["red"] if game.base_hp < 40 else COLORS["green"]
            self.text(surface, f"BASE HP: {game.base_hp} / {game.base_max_hp}", (x, panel_y + self.u(28)), hp_color)
            self.text(surface, f"REPAIRS USED: {game.base_repair_count}", (x, panel_y + self.u(52)), COLORS["muted"], self.small)
            shield_active = game.energy_shield_hp > 0 and game.energy_shield_waves > 0
            armour_active = game.plated_armour_hp > 0 and game.plated_armour_waves > 0
            if not shield_active and not armour_active:
                self.text(surface, "DEFENSES: NONE", (x, panel_y + self.u(74)), COLORS["muted"], self.small)
                action_y = 104
            else:
                defense_y = 74
                if armour_active:
                    self.text(surface, f"ARMOUR: {game.plated_armour_hp} / 150 ({game.plated_armour_waves}W)",
                              (x, panel_y + self.u(defense_y)), COLORS["gold"], self.small)
                    defense_y += 18
                if shield_active:
                    self.text(surface, f"SHIELD: {game.energy_shield_hp} / 200 ({game.energy_shield_waves}W)",
                              (x, panel_y + self.u(defense_y)), COLORS["cyan"], self.small)
                    defense_y += 18
                action_y = defense_y + 8
            repair_cost = 1_000_000 * (2 ** game.base_repair_count)
            full_hp = game.base_hp >= game.base_max_hp
            repair_enabled = not full_hp and game.cash >= repair_cost
            self.button(surface, "repair_base", f"REPAIR BASE (+15 HP) — ${repair_cost:,}",
                        pygame.Rect(x, panel_y + self.u(action_y), self.u(242), self.u(28)), repair_enabled)

            armour_active = game.plated_armour_waves > 0
            armour_enabled = not armour_active and game.cash >= 500_000
            armour_detail = f"{game.plated_armour_hp} HP | {game.plated_armour_waves}W" if armour_active else "150"
            if armour_active:
                armour_label = f"PLATED ARMOUR (ACTIVE | {armour_detail})"
            else:
                armour_label = "PLATED ARMOUR (5W | 150) — $500,000"
            self.button(surface, "buy_plated_armour", armour_label,
                        pygame.Rect(x, panel_y + self.u(action_y + 34), self.u(242), self.u(28)), armour_enabled)

            shield_active = game.energy_shield_waves > 0
            shield_enabled = not shield_active and game.cash >= 750_000
            shield_detail = f"{game.energy_shield_hp} HP | {game.energy_shield_waves}W" if shield_active else "200"
            if shield_active:
                shield_label = f"ENERGY SHIELD (ACTIVE | {shield_detail})"
            else:
                shield_label = "ENERGY SHIELD (5W | 200) — $750,000"
            self.button(surface, "buy_energy_shield", shield_label,
                        pygame.Rect(x, panel_y + self.u(action_y + 68), self.u(242), self.u(28)), shield_enabled)
        else:
            self.text(surface, "SELECT A TURRET", (x, panel_y), COLORS["muted"])
            self.text(surface, "Choose a unit, then place it", (x, panel_y + self.u(24)), COLORS["muted"], self.small)

        boss_wave_locked = game.wave > 0 and game.wave % 25 == 0
        ability_ready = not boss_wave_locked and game.cas_cooldown <= 0 and game.cash >= game.cas_cost and not game.game_over
        if boss_wave_locked:
            ability_label = "A-10 OFFLINE - RUNWAY REPAIRS"
        elif game.cas_cooldown <= 0:
            ability_label = "A-10 CAS FLYBY"
        else:
            ability_label = f"REARM  {game.cas_cooldown:.0f}s"
        cas_detail = "" if boss_wave_locked else f"${game.cas_cost}"
        self.button(surface, "cas", ability_label, pygame.Rect(x, self.u(704), self.u(242), self.u(38)), ability_ready, False, cas_detail)
        self.text(surface, "WAVES AUTO-DEPLOY  |  SPACE: PAUSE", (x, self.u(750)), COLORS["muted"], self.small)
        self.text(surface, "ESC: CANCEL/DESELECT  |  Q: SPEED", (x, self.u(770)), COLORS["muted"], self.small)

    def draw(self, surface: pygame.Surface, game) -> None:
        self.buttons.clear()
        self.draw_map(surface, game)
        if not game.waiting_for_start and (game.wave + 1) % 25 == 0:
            pulse = (pygame.time.get_ticks() // 180) % 2 == 0
            banner = pygame.Rect(0, GRID_OFFSET_Y + self.u(6), BOARD_WIDTH, self.u(44))
            pygame.draw.rect(surface, (188, 35, 42) if pulse else (92, 20, 28), banner)
            pygame.draw.rect(surface, (255, 194, 82), banner, 3)
            self.buttons["warning"] = banner
            warning_font = pygame.font.SysFont("trebuchetms", round(22 * self.scale), bold=True)
            warning_text = "WARNING: A-10 DISABLED NEXT WAVE — RUNWAY REPAIRS IN PROGRESS"
            rendered = warning_font.render(warning_text, True, (255, 250, 220))
            surface.blit(rendered, rendered.get_rect(center=banner.center))
        if not game.waiting_for_start and game.inter_wave_timer is not None:
            countdown = pygame.Rect(BOARD_WIDTH // 2 - self.u(145), GRID_OFFSET_Y + self.u(10), self.u(290), self.u(38))
            pygame.draw.rect(surface, (38, 48, 43), countdown, border_radius=4)
            pygame.draw.rect(surface, (211, 172, 92), countdown, 2, border_radius=4)
            countdown_text = f"NEXT WAVE IN {max(0.0, game.inter_wave_timer):.1f}s"
            countdown_font = pygame.font.SysFont("trebuchetms", round(20 * self.scale), bold=True)
            rendered = countdown_font.render(countdown_text, True, (255, 241, 188))
            surface.blit(rendered, rendered.get_rect(center=countdown.center))
            self.buttons["countdown"] = countdown
            send_rect = pygame.Rect(BOARD_WIDTH // 2 - self.u(105), GRID_OFFSET_Y + self.u(54), self.u(210), self.u(34))
            self.button(surface, "send_next_wave", "SEND NEXT WAVE", send_rect, True, True)
        if game.waiting_for_start:
            start_rect = pygame.Rect(BOARD_WIDTH // 2 - self.u(140), GRID_OFFSET_Y + self.u(10), self.u(280), self.u(46))
            self.button(surface, "start_wave", "START WAVE 1", start_rect, True, True)
        if game.move_mode:
            overlay = pygame.Surface((BOARD_WIDTH, HEIGHT), pygame.SRCALPHA)
            for row in range(GRID_ROWS):
                for col in range(GRID_COLS):
                    tile = (col, row)
                    rect = pygame.Rect(GRID_OFFSET_X + col * TILE_SIZE, GRID_OFFSET_Y + row * TILE_SIZE, TILE_SIZE, TILE_SIZE)
                    color = COLORS["green"] if game.can_relocate_to(tile) else COLORS["red"]
                    pygame.draw.rect(overlay, (*color, 35), rect)
                    pygame.draw.rect(overlay, (*color, 125), rect, 1)
            surface.blit(overlay, (0, 0))
            mouse_pos = game.mouse_position
            tile = game.tile_from_screen(mouse_pos)
            if tile is not None and game.selected_tower:
                center = (GRID_OFFSET_X + tile[0] * TILE_SIZE + TILE_SIZE / 2,
                          GRID_OFFSET_Y + tile[1] * TILE_SIZE + TILE_SIZE / 2)
                tint = (92, 255, 123) if game.can_relocate_to(tile) else (255, 77, 73)
                self.draw_range_ring(surface, center, game.selected_tower.range, tint)
                ghost = copy(game.selected_tower)
                ghost.center = center
                ghost.col, ghost.row = tile
                ghost_surface = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
                ghost.draw(ghost_surface)
                ghost_surface.set_alpha(145)
                surface.blit(ghost_surface, (0, 0))
            self.text(surface, "MOVE MODE  |  SELECT A GREEN TILE  |  RIGHT-CLICK TO CANCEL",
                      (GRID_OFFSET_X + 12, GRID_OFFSET_Y + 10), COLORS["text"], self.small)
        build_preview: tuple[pygame.Surface, tuple[int, int]] | None = None
        if game.selected_build_type and game.build_ghost:
            tile = game.tile_from_screen(game.mouse_position)
            if tile is not None:
                col, row = tile
                center = (GRID_OFFSET_X + col * TILE_SIZE + TILE_SIZE / 2,
                          GRID_OFFSET_Y + row * TILE_SIZE + TILE_SIZE / 2)
                valid = game.can_build_on(tile)
                color = (92, 255, 123) if valid else (255, 77, 73)
                tile_rect = pygame.Rect(GRID_OFFSET_X + col * TILE_SIZE, GRID_OFFSET_Y + row * TILE_SIZE,
                                        TILE_SIZE, TILE_SIZE)
                pygame.draw.rect(surface, (*color, 65), tile_rect)
                pygame.draw.rect(surface, color, tile_rect, 3)
                self.draw_range_ring(surface, center, game.build_ghost.range, color)
                ghost = copy(game.build_ghost)
                ghost.center = center
                ghost.col, ghost.row = tile
                ghost_sprite = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
                ghost.draw(ghost_sprite)
                ghost_sprite.set_alpha(160)
                build_preview = (ghost_sprite, (0, 0))
        if game.hovered_tile and game.hovered_tile not in game.occupied_tiles:
            col, row = game.hovered_tile
            if (col, row) not in game.path_cells:
                pygame.draw.rect(surface, (134, 173, 129), (GRID_OFFSET_X + col * TILE_SIZE, GRID_OFFSET_Y + row * TILE_SIZE, TILE_SIZE, TILE_SIZE), 2)
        mouse_x, mouse_y = game.mouse_position
        hover_tower = next((tower for tower in game.towers if math.hypot(tower.center[0] - mouse_x, tower.center[1] - mouse_y) < 22), None)
        inspect = game.selected_tower or hover_tower
        if inspect:
            self.draw_range_ring(surface, inspect.center, inspect.range, self.RANGE_COLORS[inspect.kind])
        for tower in game.towers:
            tower.draw(surface, tower is game.selected_tower)
        for projectile in game.projectiles:
            projectile.draw(surface)
        for tracer in game.tracers:
            pygame.draw.line(surface, (126, 62, 42), tracer["start"], tracer["end"], 5)
            pygame.draw.line(surface, (255, 215, 143), tracer["start"], tracer["end"], 2)
        self.blast_overlay.fill((0, 0, 0, 0))
        for impact in game.cas_impacts:
            progress = 1 - impact["life"] / impact["max_life"]
            radius = impact["radius"]
            center = tuple(map(int, impact["position"]))
            scorch_alpha = max(0, int(145 * impact["life"] / impact["max_life"]))
            fire_alpha = max(0, int(205 * (1 - progress)))
            pygame.draw.ellipse(self.blast_overlay, (20, 19, 16, scorch_alpha),
                                (center[0] - radius, center[1] - radius // 2,
                                 radius * 2, radius))
            flame_radius = max(3, int(radius * (0.25 + 0.22 * progress)))
            pygame.draw.circle(self.blast_overlay, (189, 70, 38, fire_alpha), center, flame_radius)
            pygame.draw.circle(self.blast_overlay, (237, 141, 57, fire_alpha), center, max(2, flame_radius // 2))
            pygame.draw.circle(self.blast_overlay, (255, 213, 125, fire_alpha), center, max(1, flame_radius // 4))
        surface.blit(self.blast_overlay, (0, 0))
        for zone in game.plasma_zones:
            life_ratio = max(0.0, zone["life"] / zone["max_life"])
            radius = int(TILE_SIZE * (0.75 + 0.25 * life_ratio))
            center = tuple(map(int, zone["position"]))
            zone_surface = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
            pygame.draw.circle(zone_surface, (120, 42, 18, int(155 * life_ratio)), (radius, radius), radius)
            pygame.draw.circle(zone_surface, (255, 126, 42, int(205 * life_ratio)), (radius, radius), int(radius * 0.72))
            pygame.draw.circle(zone_surface, (255, 244, 190, int(230 * life_ratio)), (radius, radius), int(radius * 0.34))
            surface.blit(zone_surface, (center[0] - radius, center[1] - radius))
        for beam in game.beams:
            if beam.get("kind") == "obelisk":
                pygame.draw.line(surface, (255, 244, 190), beam["start"], beam["end"], 10)
                pygame.draw.line(surface, (255, 166, 54), beam["start"], beam["end"], 5)
                pygame.draw.line(surface, (255, 255, 225), beam["start"], beam["end"], 2)
            else:
                pygame.draw.line(surface, (211, 231, 245), beam["start"], beam["end"], 4)
            pygame.draw.line(surface, (132, 190, 219), beam["start"], beam["end"], 1)
        for arc in game.arcs:
            pygame.draw.lines(surface, (38, 129, 165), False, arc["points"], 5)
            pygame.draw.lines(surface, (172, 245, 248), False, arc["points"], 2)
        for enemy in game.enemies:
            enemy.draw(surface, self.small)
        for particle in game.particles:
            particle.draw(surface)
        for label in game.floating_texts:
            label.draw(surface, self.small)
        if build_preview:
            surface.blit(*build_preview)
        if game.flyby:
            self._draw_flyby(surface, game.flyby)
        if game.paused and not game.game_over:
            overlay = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
            overlay.fill((8, 12, 11, 145))
            surface.blit(overlay, (0, 0))
            self.text(surface, "PAUSED", (BOARD_WIDTH // 2 - self.u(60), HEIGHT // 2 - self.u(20)), COLORS["text"], self.large)
        self.draw_sidebar(surface, game)
        if game.game_over:
            self._draw_game_over(surface, game)
        info_rect = pygame.Rect(BOARD_WIDTH + SIDEBAR_WIDTH - self.u(86), self.u(10), self.u(32), self.u(32))
        if info_rect.collidepoint(game.mouse_position):
            hint = self.small.render("Game Info & Credits", True, (255, 241, 188))
            hint_rect = pygame.Rect(info_rect.left - hint.get_width() - self.u(10), info_rect.bottom + self.u(4),
                                    hint.get_width() + self.u(14), hint.get_height() + self.u(8))
            pygame.draw.rect(surface, (24, 32, 28), hint_rect, border_radius=4)
            pygame.draw.rect(surface, (226, 180, 72), hint_rect, 1, border_radius=4)
            surface.blit(hint, (hint_rect.x + self.u(7), hint_rect.y + self.u(4)))
        if game.info_modal_open:
            self._draw_info_modal(surface, game)

    def _draw_info_modal(self, surface: pygame.Surface, game) -> None:
        backdrop = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        backdrop.fill((8, 12, 12, 205))
        surface.blit(backdrop, (0, 0))
        card = pygame.Rect(WIDTH // 2 - self.u(280), HEIGHT // 2 - self.u(330), self.u(560), self.u(660))
        pygame.draw.rect(surface, (31, 40, 41), card, border_radius=10)
        pygame.draw.rect(surface, COLORS["gold"], card, 2, border_radius=10)

        title_font = pygame.font.SysFont("trebuchetms", round(28 * self.scale), bold=True)
        section_font = pygame.font.SysFont("trebuchetms", round(16 * self.scale), bold=True)
        body_font = pygame.font.SysFont("trebuchetms", round(14 * self.scale))

        y = card.y + self.u(24)
        title = title_font.render("LAST LIGHT: ENDLESS DEFENSE", True, COLORS["gold"])
        surface.blit(title, title.get_rect(center=(card.centerx, y)))
        y += self.u(36)
        subtitle = body_font.render("Created by MuddyOCAU — 100% Vibe Coded", True, COLORS["text"])
        surface.blit(subtitle, subtitle.get_rect(center=(card.centerx, y)))

        y += self.u(38)
        for heading, paragraphs in (
            ("ABOUT THE CREATOR", [
                '"Built from scratch through pure prompt-driven vibe coding by MuddyOCAU — homelab tinkerer, fiction writer, and late-night code experimenter."'
            ]),
            ("HOW TO PLAY", [
                "Objective: Hold the line against endless waves of increasingly lethal zombies before they breach your base.",
                "Build & Upgrade: Place and evolve turrets along the perimeter, navigate selected units with the Arrow Keys, and balance single-target DPS against crowd control.",
                "Milestones & A-10: Every 25 waves brings a massive Milestone Boss (and 2 Bosses every 50 waves) while A-10 CAS Flyby is offline for runway repairs. Survive to Wave 100 to unlock the Obelisk."
            ]),
            ("SPECIAL THANKS", [
                "Special thanks to Wizz and Seri for playtesting, breaking things, and helping dial in the balance."
            ]),
        ):
            self.text(surface, heading, (card.x + self.u(28), y), COLORS["gold"], section_font)
            y += self.u(24)
            for paragraph in paragraphs:
                y = self._wrapped_text(surface, paragraph,
                                       pygame.Rect(card.x + self.u(28), y, card.width - self.u(56), self.u(180)),
                                       COLORS["text"], body_font, self.u(19))
                y += self.u(8)
            y += self.u(12)

        close_rect = pygame.Rect(card.centerx - self.u(70), card.bottom - self.u(54), self.u(140), self.u(34))
        self.buttons["close_info"] = close_rect
        self.button(surface, "close_info", "CLOSE", close_rect, True)

    def _draw_flyby(self, surface: pygame.Surface, flyby: dict) -> None:
        progress = flyby["progress"]
        x = -90 + progress * (BOARD_WIDTH + 180)
        y = 50 + progress * (HEIGHT - 100)
        surface.blit(self.a10_shadow, self.a10_shadow.get_rect(center=(int(x + self.u(22)), int(y + self.u(48)))))
        surface.blit(self.a10_sprite, self.a10_sprite.get_rect(center=(int(x), int(y))))

    def _draw_game_over(self, surface: pygame.Surface, game) -> None:
        overlay = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        overlay.fill((10, 13, 12, 210))
        surface.blit(overlay, (0, 0))
        center_x = BOARD_WIDTH // 2
        self.text(surface, "THE BASE HAS FALLEN", (center_x - self.u(184), self.u(250)), COLORS["red"], self.large)
        self.text(surface, f"HIGHEST WAVE   {game.highest_wave}", (center_x - self.u(112), self.u(310)), COLORS["text"])
        self.text(surface, f"TOTAL KILLS   {game.total_kills:,}", (center_x - self.u(108), self.u(340)), COLORS["text"])
        rect = pygame.Rect(center_x - self.u(83), self.u(395), self.u(166), self.u(44))
        self.button(surface, "restart", "RESTART DEFENSE", rect)