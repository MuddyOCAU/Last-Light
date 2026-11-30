"""Shared game configuration and map geometry."""

WIDTH = 1600
HEIGHT = 1000
SIDEBAR_WIDTH = 360
BOARD_WIDTH = WIDTH - SIDEBAR_WIDTH
GRID_COLS = 15
GRID_ROWS = 11
TILE_SIZE = 80
GRID_WIDTH = GRID_COLS * TILE_SIZE
GRID_HEIGHT = GRID_ROWS * TILE_SIZE
GRID_OFFSET_X = (BOARD_WIDTH - GRID_WIDTH) // 2
GRID_OFFSET_Y = (HEIGHT - GRID_HEIGHT) // 2
FPS = 60
CAS_DURATION = 8.0

COLORS = {
    "background": (24, 31, 32),
    "ground": (43, 53, 47),
    "ground_alt": (47, 58, 51),
    "grid": (58, 69, 59),
    "path": (112, 99, 73),
    "path_edge": (139, 119, 83),
    "panel": (30, 38, 39),
    "panel_light": (43, 54, 53),
    "text": (233, 232, 210),
    "muted": (154, 165, 151),
    "green": (110, 190, 113),
    "red": (216, 92, 75),
    "gold": (238, 190, 76),
    "cyan": (97, 203, 205),
}

# Coordinates are (column, row); each segment is axis-aligned.
PATH_TILES = [
    (10, 2), (10, 5), (5, 5), (5, 1), (1, 1), (1, 6),
    (3, 6), (3, 7), (1, 7), (1, 9), (5, 9), (5, 7),
    (10, 7), (10, 9), (13, 9), (13, 3), (14, 3),
]
PATH_POINTS = [(GRID_OFFSET_X + col * TILE_SIZE + TILE_SIZE / 2,
                GRID_OFFSET_Y + row * TILE_SIZE + TILE_SIZE / 2) for col, row in PATH_TILES]

PATH_CELLS = set()
for (col_a, row_a), (col_b, row_b) in zip(PATH_TILES, PATH_TILES[1:]):
    col_step = 0 if col_a == col_b else (1 if col_b > col_a else -1)
    row_step = 0 if row_a == row_b else (1 if row_b > row_a else -1)
    col, row = col_a, row_a
    while True:
        PATH_CELLS.add((col, row))
        if (col, row) == (col_b, row_b):
            break
        col += col_step
        row += row_step

TOWER_DATA = {
    "Single Shooter": {"cost": 90, "damage": 13, "rate": 0.42, "range": 206, "color": (104, 127, 69), "kind": "ballistic"},
    "Rocket Launcher": {"cost": 1800, "damage": 48, "rate": 1.65, "range": 269, "color": (157, 57, 55), "kind": "rocket"},
    "Tesla Arc": {"cost": 4500, "damage": 24, "rate": 1.1, "range": 188, "color": (60, 104, 173), "kind": "tesla"},
    "Railgun Sniper": {"cost": 8000, "damage": 105, "rate": 2.4, "range": 413, "color": (104, 68, 151), "kind": "railgun"},
    "OBELISK": {"cost": 500_000, "damage": 2_000_000, "rate": 1.25, "range": 570, "color": (255, 191, 74), "kind": "obelisk"},
}
