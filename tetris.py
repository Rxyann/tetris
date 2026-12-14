
"""
TETRIS - Game lengkap menggunakan Python + Pygame
====================================================
Fitur:
- Menu awal untuk memilih LEVEL kesulitan: EASY / MEDIUM / HARD
- 7 bentuk balok standar Tetris (I, O, T, S, Z, J, L)
- Sistem HOLD dan preview NEXT (3 balok berikutnya)
- Ghost piece (bayangan posisi jatuh)
- Lock delay
- Tombol BACK untuk kembali ke menu
- Tombol X untuk keluar dari permainan
- Halaman PROFILE berisi riwayat skor tertinggi
- Sistem skor, level otomatis naik, dan game over detection

Cara install:
    pip install pygame

Cara jalankan:
    python tetris.py

Kontrol umum:
    Mouse         -> Klik tombol
    Tombol X      -> Keluar dari game
    Esc           -> Keluar dari game

Kontrol di Menu:
    Atas / Bawah  -> Pilih level
    Enter / Spasi -> Mulai bermain
    P             -> Buka Profile

Kontrol saat Bermain:
    Mouse         -> Drag and drop balok
    Kiri / Kanan  -> Gerakkan balok
    Bawah         -> Soft drop
    Atas / X      -> Putar balok
    Spasi         -> Hard drop
    C             -> Hold
    B             -> Kembali ke menu
"""

import pygame
import random
import copy
import json
import os
from datetime import datetime

# =========================================================
# KONFIGURASI DASAR
# =========================================================

COL_COUNT = 10
ROW_COUNT = 20
CELL_SIZE = 32

BOARD_X = 220
BOARD_Y = 70

SCREEN_W = 760
SCREEN_H = ROW_COUNT * CELL_SIZE + BOARD_Y + 40
FPS = 60

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
HIGHSCORE_FILE = os.path.join(SCRIPT_DIR, "tetris_highscores.json")

MAX_STORED_RECORDS = 50
MAX_SHOWN_RECORDS = 10

# Warna
BLACK = (18, 18, 28)
DARK_BLUE = (28, 30, 48)
PANEL = (36, 38, 58)
GRID_COLOR = (45, 48, 70)
WHITE = (240, 240, 245)
GRAY = (90, 92, 110)
LIGHT_GRAY = (150, 152, 170)
GOLD = (250, 200, 60)
GREEN = (95, 220, 110)
RED = (235, 80, 90)
BLUE = (90, 150, 250)

# Warna setiap bentuk balok
PIECE_COLORS = {
    "I": (60, 210, 230),
    "J": (60, 90, 220),
    "L": (235, 140, 40),
    "O": (245, 205, 40),
    "S": (80, 200, 100),
    "T": (170, 70, 210),
    "Z": (225, 60, 70),
}

# Bentuk balok Tetris
SHAPES = {
    "I": [
        ["....", "XXXX", "....", "...."],
        ["..X.", "..X.", "..X.", "..X."],
    ],

    "O": [
        [".XX.", ".XX.", "....", "...."],
    ],

    "T": [
        [".X..", "XXX.", "....", "...."],
        [".X..", ".XX.", ".X..", "...."],
        ["....", "XXX.", ".X..", "...."],
        [".X..", "XX..", ".X..", "...."],
    ],

    "S": [
        [".XX.", "XX..", "....", "...."],
        [".X..", ".XX.", "..X.", "...."],
    ],

    "Z": [
        ["XX..", ".XX.", "....", "...."],
        ["..X.", ".XX.", ".X..", "...."],
    ],

    "J": [
        ["X...", "XXX.", "....", "...."],
        [".XX.", ".X..", ".X..", "...."],
        ["....", "XXX.", "..X.", "...."],
        [".X..", ".X..", "XX..", "...."],
    ],

    "L": [
        ["..X.", "XXX.", "....", "...."],
        [".X..", ".X..", ".XX.", "...."],
        ["....", "XXX.", "X...", "...."],
        ["XX..", ".X..", ".X..", "...."],
    ],
}

SHAPE_KEYS = list(SHAPES.keys())

# Pengaturan tingkat kesulitan
DIFFICULTIES = [
    {
        "name": "EASY",
        "start_speed": 900,
        "goal": 12,
        "speed_step": 35,
        "min_speed": 300,
        "lock_delay": 650
    },
    {
        "name": "MEDIUM",
        "start_speed": 650,
        "goal": 10,
        "speed_step": 50,
        "min_speed": 180,
        "lock_delay": 480
    },
    {
        "name": "HARD",
        "start_speed": 380,
        "goal": 8,
        "speed_step": 65,
        "min_speed": 100,
        "lock_delay": 300
    },
]

# =========================================================
# PENYIMPANAN SKOR TERTINGGI
# =========================================================

class HighScoreManager:

    def __init__(self, filepath):
        self.filepath = filepath
        self.records = self._load()

    def _load(self):
        if not os.path.exists(self.filepath):
            return []

        try:
            with open(self.filepath, "r", encoding="utf-8") as f:
                data = json.load(f)

                if isinstance(data, list):
                    return data

        except (json.JSONDecodeError, OSError):
            pass

        return []

    def save_record(self, mode, score, level, lines):

        record = {
            "mode": mode,
            "score": score,
            "level": level,
            "lines": lines,
            "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
        }

        self.records.append(record)

        self.records.sort(
            key=lambda r: r["score"],
            reverse=True
        )

        self.records = self.records[:MAX_STORED_RECORDS]

        try:
            with open(self.filepath, "w", encoding="utf-8") as f:
                json.dump(self.records, f, indent=2)

        except OSError:
            pass

    def top_records(self, limit=MAX_SHOWN_RECORDS):
        return self.records[:limit]

    def best_score(self):
        return self.records[0]["score"] if self.records else 0

# =========================================================
# KELAS TOMBOL
# =========================================================

class Button:

    def __init__(
        self,
        rect,
        label,
        font,
        bg_color,
        text_color=WHITE,
        border_color=None
    ):

        self.rect = pygame.Rect(rect)
        self.label = label
        self.font = font
        self.bg_color = bg_color
        self.text_color = text_color
        self.border_color = border_color if border_color else WHITE

    def draw(self, surface):

        pygame.draw.rect(
            surface,
            self.bg_color,
            self.rect,
            border_radius=8
        )

        pygame.draw.rect(
            surface,
            self.border_color,
            self.rect,
            width=2,
            border_radius=8
        )

        text = self.font.render(
            self.label,
            True,
            self.text_color
        )

        text_rect = text.get_rect(
            center=self.rect.center
        )

        surface.blit(text, text_rect)

    def is_clicked(self, pos):
        return self.rect.collidepoint(pos)

# =========================================================
# KELAS PIECE (BALOK)
# =========================================================

class Piece:

    def __init__(self, kind):

        self.kind = kind
        self.rotation = 0
        self.states = SHAPES[kind]
        self.color = PIECE_COLORS[kind]

        self.col = COL_COUNT // 2 - 2
        self.row = -2

    def cells(self, rotation=None, col=None, row=None):

        rotation = self.rotation if rotation is None else rotation
        col = self.col if col is None else col
        row = self.row if row is None else row

        state = self.states[rotation % len(self.states)]

        result = []

        for r, line in enumerate(state):

            for c, ch in enumerate(line):

                if ch == "X":
                    result.append((col + c, row + r))

        return result

    def rotated_copy(self):

        new_piece = copy.copy(self)

        new_piece.rotation = (
            self.rotation + 1
        ) % len(self.states)

        return new_piece

# =========================================================
# KELAS UTAMA GAME
# =========================================================

class Tetris:

    STATE_MENU = "menu"
    STATE_PLAYING = "playing"
    STATE_GAMEOVER = "gameover"
    STATE_PROFILE = "profile"

    MAX_LOCK_RESETS = 12

    def __init__(self):

        pygame.init()

        pygame.display.set_caption("TETRIS")

        self.screen = pygame.display.set_mode(
            (SCREEN_W, SCREEN_H)
        )

        self.clock = pygame.time.Clock()

        self.font_big = pygame.font.SysFont(
            "arial", 34, bold=True
        )

        self.font_med = pygame.font.SysFont(
            "arial", 22, bold=True
        )

        self.font_small = pygame.font.SysFont(
            "arial", 16, bold=True
        )

        self.font_tiny = pygame.font.SysFont(
            "arial", 14, bold=False
        )

        self.font_title = pygame.font.SysFont(
            "arial", 54, bold=True
        )

        self.scores = HighScoreManager(
            HIGHSCORE_FILE
        )

        self.state = self.STATE_MENU
        self.menu_index = 1
        self.score_saved = False

        # Drag and drop
        self.dragging = False
        self.drag_offset_col = 0
        self.drag_offset_row = 0
        self.drag_last_col = None
        self.drag_last_row = None

        self.build_menu_buttons()

    # -----------------------------------------------------
    # BUTTON LAYOUTS
    # -----------------------------------------------------

    def build_menu_buttons(self):

        self.diff_buttons = []

        colors_by_index = [GREEN, GOLD, RED]

        start_y = 260
        gap = 88

        for i, diff in enumerate(DIFFICULTIES):

            box_w = 320
            box_h = 62

            box_x = SCREEN_W // 2 - box_w // 2
            box_y = start_y + i * gap

            btn = Button(
                (box_x, box_y, box_w, box_h),
                diff["name"],
                self.font_med,
                DARK_BLUE,
                WHITE,
                colors_by_index[i]
            )

            self.diff_buttons.append(btn)

        profile_y = start_y + len(DIFFICULTIES) * gap + 25

        self.profile_button = Button(
            (SCREEN_W // 2 - 160, profile_y, 320, 54),
            "PROFILE (Riwayat Skor)",
            self.font_small,
            PANEL,
            GOLD,
            GOLD
        )

        self.back_button_ingame = Button(
            (20, 18, 100, 36),
            "< BACK",
            self.font_small,
            PANEL,
            WHITE,
            GRAY
        )

        # Tombol Close X
        self.close_button = Button(
            (SCREEN_W - 58, 18, 40, 36),
            "X",
            self.font_small,
            RED,
            WHITE,
            RED
        )

        self.profile_back_button = Button(
            (SCREEN_W // 2 - 90, SCREEN_H - 70, 180, 46),
            "< MENU",
            self.font_med,
            PANEL,
            WHITE,
            GRAY
        )

        self.gameover_restart_button = Button(
            (SCREEN_W // 2 - 170, SCREEN_H // 2 + 80, 160, 48),
            "MAIN LAGI",
            self.font_small,
            GREEN,
            BLACK,
            GREEN
        )

        self.gameover_menu_button = Button(
            (SCREEN_W // 2 + 10, SCREEN_H // 2 + 80, 160, 48),
            "MENU",
            self.font_small,
            PANEL,
            WHITE,
            GRAY
        )

    # -----------------------------------------------------
    # SETUP PERMAINAN BARU
    # -----------------------------------------------------

    def start_game(self, difficulty_index):

        diff = DIFFICULTIES[difficulty_index]

        self.difficulty = diff

        self.grid = [
            [None for _ in range(COL_COUNT)]
            for _ in range(ROW_COUNT)
        ]

        self.bag = []

        self.next_queue = [
            self._next_from_bag()
            for _ in range(3)
        ]

        self.current = Piece(
            self._next_from_bag()
        )

        self.hold_kind = None
        self.can_hold = True

        self.score = 0
        self.lines_cleared_total = 0

        self.level = 1
        self.goal = diff["goal"]

        self.fall_time = 0
        self.fall_speed = diff["start_speed"]

        self.soft_drop = False

        # Lock delay
        self.lock_timer = 0
        self.lock_resets = 0
        self.on_ground = False

        self.score_saved = False

        # Reset drag and drop
        self.dragging = False
        self.drag_offset_col = 0
        self.drag_offset_row = 0
        self.drag_last_col = None
        self.drag_last_row = None

        self.state = self.STATE_PLAYING

    def _next_from_bag(self):

        if not self.bag:

            self.bag = SHAPE_KEYS.copy()

            random.shuffle(self.bag)

        return self.bag.pop()

    def return_to_menu(self, save_if_scored=True):

        if save_if_scored and self.state in (
            self.STATE_PLAYING,
            self.STATE_GAMEOVER
        ):

            self._save_current_score()

        self.state = self.STATE_MENU

    def _save_current_score(self):

        if not self.score_saved and self.score > 0:

            self.scores.save_record(
                self.difficulty["name"],
                self.score,
                self.level,
                self.lines_cleared_total
            )

            self.score_saved = True

    # -----------------------------------------------------
    # LOGIKA PERMAINAN
    # -----------------------------------------------------

    def valid_position(
        self,
        piece,
        rotation=None,
        col=None,
        row=None
    ):

        for c, r in piece.cells(rotation, col, row):

            if c < 0 or c >= COL_COUNT or r >= ROW_COUNT:
                return False

            if r >= 0 and self.grid[r][c] is not None:
                return False

        return True

    def lock_piece(self):

        for c, r in self.current.cells():

            if r < 0:

                self._save_current_score()
                self.state = self.STATE_GAMEOVER

                return

            self.grid[r][c] = self.current.color

        self.clear_lines()

        self.spawn_next()

        self.lock_timer = 0
        self.lock_resets = 0

    def spawn_next(self):

        kind = self.next_queue.pop(0)

        self.next_queue.append(
            self._next_from_bag()
        )

        self.current = Piece(kind)

        self.can_hold = True

        if not self.valid_position(self.current):

            self._save_current_score()
            self.state = self.STATE_GAMEOVER

    def clear_lines(self):

        full_rows = [
            r for r in range(ROW_COUNT)
            if all(
                self.grid[r][c] is not None
                for c in range(COL_COUNT)
            )
        ]

        if not full_rows:
            return

        for r in full_rows:

            del self.grid[r]

            self.grid.insert(
                0,
                [None for _ in range(COL_COUNT)]
            )

        n = len(full_rows)

        line_scores = {
            1: 100,
            2: 300,
            3: 500,
            4: 800
        }

        self.score += line_scores.get(
            n, 100 * n
        ) * self.level

        self.lines_cleared_total += n

        while self.lines_cleared_total >= self.goal:

            self.level += 1
            self.goal += 10

            self.fall_speed = max(
                self.difficulty["min_speed"],
                self.fall_speed - self.difficulty["speed_step"]
            )

    def _refresh_ground_state(self):

        self.on_ground = not self.valid_position(
            self.current,
            row=self.current.row + 1
        )

    def move(self, dx):

        if self.valid_position(
            self.current,
            col=self.current.col + dx
        ):

            self.current.col += dx

            self._register_successful_action()

    def rotate(self):

        rotated = self.current.rotated_copy()

        for kick in (0, -1, 1, -2, 2):

            if self.valid_position(
                rotated,
                col=rotated.col + kick
            ):

                rotated.col += kick

                self.current = rotated

                self._register_successful_action()

                return

    def _register_successful_action(self):

        self._refresh_ground_state()

        if (
            self.on_ground
            and self.lock_resets < self.MAX_LOCK_RESETS
        ):

            self.lock_timer = 0
            self.lock_resets += 1

    def hard_drop(self):

        while self.valid_position(
            self.current,
            row=self.current.row + 1
        ):

            self.current.row += 1

        self.lock_piece()

    def hold(self):

        if not self.can_hold:
            return

        if self.hold_kind is None:

            self.hold_kind = self.current.kind

            self.spawn_next()

        else:

            self.hold_kind, kind = (
                self.current.kind,
                self.hold_kind
            )

            self.current = Piece(kind)

        self.lock_timer = 0
        self.lock_resets = 0
        self.can_hold = False

    def ghost_row(self):

        row = self.current.row

        while self.valid_position(
            self.current,
            row=row + 1
        ):

            row += 1

        return row

    def update(self, dt):

        if self.state != self.STATE_PLAYING:
            return

        self._refresh_ground_state()

        if self.on_ground:

            self.lock_timer += dt

            if self.lock_timer >= self.difficulty["lock_delay"]:
                self.lock_piece()

            return

        self.fall_time += dt

        speed = (
            self.fall_speed // 12
            if self.soft_drop
            else self.fall_speed
        )

        if self.fall_time >= speed:

            self.fall_time = 0

            if self.valid_position(
                self.current,
                row=self.current.row + 1
            ):

                self.current.row += 1

            self._refresh_ground_state()

            self.lock_timer = 0
            self.lock_resets = 0

    # -----------------------------------------------------
    # RENDERING - PERMAINAN
    # -----------------------------------------------------

    def draw_cell(
        self,
        surface,
        x,
        y,
        color,
        size=CELL_SIZE,
        border=True
    ):

        rect = pygame.Rect(x, y, size, size)

        pygame.draw.rect(
            surface,
            color,
            rect.inflate(-3, -3),
            border_radius=4
        )

        if border:

            pygame.draw.rect(
                surface,
                WHITE,
                rect.inflate(-3, -3),
                width=2,
                border_radius=4
            )

    def draw_board_frame(self):

        board_rect = pygame.Rect(
            BOARD_X,
            BOARD_Y,
            COL_COUNT * CELL_SIZE,
            ROW_COUNT * CELL_SIZE
        )

        pygame.draw.rect(
            self.screen,
            DARK_BLUE,
            board_rect
        )

        for c in range(COL_COUNT + 1):

            x = BOARD_X + c * CELL_SIZE

            pygame.draw.line(
                self.screen,
                GRID_COLOR,
                (x, BOARD_Y),
                (x, BOARD_Y + ROW_COUNT * CELL_SIZE)
            )

        for r in range(ROW_COUNT + 1):

            y = BOARD_Y + r * CELL_SIZE

            pygame.draw.line(
                self.screen,
                GRID_COLOR,
                (BOARD_X, y),
                (BOARD_X + COL_COUNT * CELL_SIZE, y)
            )

        pygame.draw.rect(
            self.screen,
            WHITE,
            board_rect,
            width=3
        )

    def draw_locked_blocks(self):

        for r in range(ROW_COUNT):

            for c in range(COL_COUNT):

                color = self.grid[r][c]

                if color is not None:

                    self.draw_cell(
                        self.screen,
                        BOARD_X + c * CELL_SIZE,
                        BOARD_Y + r * CELL_SIZE,
                        color
                    )

    def draw_current_piece(self):

        ghost_r = self.ghost_row()

        for c, r in self.current.cells(row=ghost_r):

            if r >= 0:

                x = BOARD_X + c * CELL_SIZE
                y = BOARD_Y + r * CELL_SIZE

                rect = pygame.Rect(
                    x, y, CELL_SIZE, CELL_SIZE
                )

                pygame.draw.rect(
                    self.screen,
                    self.current.color,
                    rect.inflate(-6, -6),
                    width=2,
                    border_radius=4
                )

        for c, r in self.current.cells():

            if r >= 0:

                self.draw_cell(
                    self.screen,
                    BOARD_X + c * CELL_SIZE,
                    BOARD_Y + r * CELL_SIZE,
                    self.current.color
                )

    def draw_mini_shape(
        self,
        kind,
        x,
        y,
        box_size=110
    ):

        pygame.draw.rect(
            self.screen,
            DARK_BLUE,
            (x, y, box_size, box_size),
            border_radius=8
        )

        pygame.draw.rect(
            self.screen,
            GRAY,
            (x, y, box_size, box_size),
            width=2,
            border_radius=8
        )

        if kind is None:
            return

        state = SHAPES[kind][0]

        cells = [
            (c, r)
            for r, line in enumerate(state)
            for c, ch in enumerate(line)
            if ch == "X"
        ]

        min_c = min(c for c, r in cells)
        max_c = max(c for c, r in cells)
        min_r = min(r for c, r in cells)
        max_r = max(r for c, r in cells)

        w = max_c - min_c + 1
        h = max_r - min_r + 1

        size = 22

        offset_x = x + (box_size - w * size) // 2
        offset_y = y + (box_size - h * size) // 2

        for c, r in cells:

            self.draw_cell(
                self.screen,
                offset_x + (c - min_c) * size,
                offset_y + (r - min_r) * size,
                PIECE_COLORS[kind],
                size=size
            )

    def draw_sidebar(self):

        label = self.font_med.render(
            "HOLD", True, WHITE
        )

        self.screen.blit(label, (30, BOARD_Y))

        self.draw_mini_shape(
            self.hold_kind,
            20,
            BOARD_Y + 35
        )

        label = self.font_med.render(
            "NEXT", True, WHITE
        )

        self.screen.blit(
            label,
            (SCREEN_W - 150, BOARD_Y)
        )

        ny = BOARD_Y + 35

        for kind in self.next_queue:

            self.draw_mini_shape(
                kind,
                SCREEN_W - 160,
                ny,
                box_size=90
            )

            ny += 105

        y = BOARD_Y + 380

        label = self.font_med.render(
            "LEVEL", True, WHITE
        )

        self.screen.blit(label, (30, y))

        val = self.font_big.render(
            str(self.level), True, BLUE
        )

        self.screen.blit(val, (30, y + 30))

        y += 95

        label = self.font_med.render(
            "LINES", True, WHITE
        )

        self.screen.blit(label, (30, y))

        val = self.font_med.render(
            f"{self.lines_cleared_total}/{self.goal}",
            True,
            BLUE
        )

        self.screen.blit(val, (30, y + 30))

        y += 80

        label = self.font_med.render(
            "MODE", True, WHITE
        )

        self.screen.blit(label, (30, y))

        val = self.font_med.render(
            self.difficulty["name"],
            True,
            GOLD
        )

        self.screen.blit(val, (30, y + 30))

        hint = self.font_tiny.render(
            "DRAG: klik + geser + lepas",
            True,
            LIGHT_GRAY
        )

        self.screen.blit(hint, (20, y + 70))

    def draw_score(self):

        score_text = self.font_big.render(
            f"SCORE  {self.score}",
            True,
            WHITE
        )

        rect = score_text.get_rect(
            center=(SCREEN_W // 2, 30)
        )

        self.screen.blit(score_text, rect)

        self.back_button_ingame.draw(self.screen)

    def draw_game_over(self):

        overlay = pygame.Surface(
            (SCREEN_W, SCREEN_H),
            pygame.SRCALPHA
        )

        overlay.fill((0, 0, 0, 185))

        self.screen.blit(overlay, (0, 0))

        title = self.font_big.render(
            "GAME OVER",
            True,
            RED
        )

        rect = title.get_rect(
            center=(SCREEN_W // 2, SCREEN_H // 2 - 70)
        )

        self.screen.blit(title, rect)

        info = self.font_med.render(
            f"Skor akhir: {self.score}  "
            f"(Mode {self.difficulty['name']})",
            True,
            WHITE
        )

        rect2 = info.get_rect(
            center=(SCREEN_W // 2, SCREEN_H // 2 - 20)
        )

        self.screen.blit(info, rect2)

        best = self.scores.best_score()

        best_info = self.font_small.render(
            f"Skor tertinggi tersimpan: {best}",
            True,
            GOLD
        )

        rect3 = best_info.get_rect(
            center=(SCREEN_W // 2, SCREEN_H // 2 + 15)
        )

        self.screen.blit(best_info, rect3)

        self.gameover_restart_button.draw(self.screen)
        self.gameover_menu_button.draw(self.screen)

    # -----------------------------------------------------
    # RENDERING - MENU
    # -----------------------------------------------------

    def draw_menu(self):

        self.screen.fill(BLACK)

        title = self.font_title.render(
            "TETRIS", True, WHITE
        )

        rect = title.get_rect(
            center=(SCREEN_W // 2, 110)
        )

        self.screen.blit(title, rect)

        subtitle = self.font_med.render(
            "Pilih Level Kesulitan",
            True,
            GRAY
        )

        rect2 = subtitle.get_rect(
            center=(SCREEN_W // 2, 170)
        )

        self.screen.blit(subtitle, rect2)

        colors_by_index = [GREEN, GOLD, RED]

        desc_by_index = [
            "Santai - jatuh pelan, waktu geser lebih lama",
            "Seimbang - kecepatan & tantangan standar",
            "Menantang - jatuh cepat, waktu geser singkat",
        ]

        for i, btn in enumerate(self.diff_buttons):

            selected = i == self.menu_index

            btn.bg_color = (
                colors_by_index[i]
                if selected
                else DARK_BLUE
            )

            btn.text_color = BLACK if selected else WHITE

            btn.draw(self.screen)

            desc = self.font_tiny.render(
                desc_by_index[i],
                True,
                LIGHT_GRAY
            )

            desc_rect = desc.get_rect(
                center=(SCREEN_W // 2, btn.rect.bottom + 14)
            )

            self.screen.blit(desc, desc_rect)

        self.profile_button.draw(self.screen)

        best = self.scores.best_score()

        best_text = self.font_small.render(
            f"Skor tertinggi sepanjang masa: {best}",
            True,
            GOLD
        )

        best_rect = best_text.get_rect(
            center=(
                SCREEN_W // 2,
                self.profile_button.rect.bottom + 30
            )
        )

        self.screen.blit(best_text, best_rect)

        hint = self.font_tiny.render(
            "Klik mode untuk langsung main, "
            "atau Atas/Bawah + Enter. Tekan P untuk Profile.",
            True,
            GRAY
        )

        hint_rect = hint.get_rect(
            center=(SCREEN_W // 2, SCREEN_H - 25)
        )

        self.screen.blit(hint, hint_rect)

        # Tombol Close di menu
        self.close_button.draw(self.screen)

        pygame.display.flip()

    # -----------------------------------------------------
    # RENDERING - PROFILE
    # -----------------------------------------------------

    def draw_profile(self):

        self.screen.fill(BLACK)

        title = self.font_big.render(
            "PROFILE - Riwayat Skor Tertinggi",
            True,
            WHITE
        )

        rect = title.get_rect(
            center=(SCREEN_W // 2, 50)
        )

        self.screen.blit(title, rect)

        records = self.scores.top_records()

        panel_rect = pygame.Rect(
            80,
            100,
            SCREEN_W - 160,
            SCREEN_H - 210
        )

        pygame.draw.rect(
            self.screen,
            PANEL,
            panel_rect,
            border_radius=10
        )

        pygame.draw.rect(
            self.screen,
            GRAY,
            panel_rect,
            width=2,
            border_radius=10
        )

        header_y = panel_rect.top + 16

        headers = [
            ("#", 110),
            ("MODE", 220),
            ("SKOR", 380),
            ("LEVEL", 500),
            ("TANGGAL", 620)
        ]

        for text, x in headers:

            h = self.font_small.render(
                text, True, GOLD
            )

            self.screen.blit(h, (x, header_y))

        pygame.draw.line(
            self.screen,
            GRAY,
            (panel_rect.left + 15, header_y + 28),
            (panel_rect.right - 15, header_y + 28),
            2
        )

        if not records:

            empty = self.font_small.render(
                "Belum ada riwayat skor. Yuk main dulu!",
                True,
                LIGHT_GRAY
            )

            empty_rect = empty.get_rect(
                center=panel_rect.center
            )

            self.screen.blit(empty, empty_rect)

        else:

            row_y = header_y + 42
            row_h = 34

            mode_colors = {
                "EASY": GREEN,
                "MEDIUM": GOLD,
                "HARD": RED
            }

            for i, rec in enumerate(records):

                color = WHITE if i > 0 else GOLD

                rank = self.font_small.render(
                    f"{i + 1}", True, color
                )

                self.screen.blit(rank, (110, row_y))

                mode_col = mode_colors.get(
                    rec["mode"], WHITE
                )

                mode_txt = self.font_small.render(
                    rec["mode"],
                    True,
                    mode_col
                )

                self.screen.blit(mode_txt, (220, row_y))

                score_txt = self.font_small.render(
                    str(rec["score"]),
                    True,
                    color
                )

                self.screen.blit(score_txt, (380, row_y))

                level_txt = self.font_small.render(
                    str(rec["level"]),
                    True,
                    WHITE
                )

                self.screen.blit(level_txt, (500, row_y))

                date_txt = self.font_tiny.render(
                    rec["date"],
                    True,
                    LIGHT_GRAY
                )

                self.screen.blit(date_txt, (620, row_y + 2))

                row_y += row_h

        self.profile_back_button.draw(self.screen)

        # Tombol Close di Profile
        self.close_button.draw(self.screen)

        pygame.display.flip()

    def draw(self):

        self.screen.fill(BLACK)

        self.draw_score()
        self.draw_board_frame()
        self.draw_locked_blocks()

        if self.state != self.STATE_GAMEOVER:
            self.draw_current_piece()

        self.draw_sidebar()

        if self.state == self.STATE_GAMEOVER:
            self.draw_game_over()

        # Tombol Close digambar paling akhir
        # supaya tetap terlihat saat Game Over.
        self.close_button.draw(self.screen)

        pygame.display.flip()

    # -----------------------------------------------------
    # INPUT HANDLING
    # -----------------------------------------------------

    def handle_menu_keydown(self, event):

        if event.key == pygame.K_UP:

            self.menu_index = (
                self.menu_index - 1
            ) % len(DIFFICULTIES)

        elif event.key == pygame.K_DOWN:

            self.menu_index = (
                self.menu_index + 1
            ) % len(DIFFICULTIES)

        elif event.key in (
            pygame.K_RETURN,
            pygame.K_SPACE
        ):

            self.start_game(self.menu_index)

        elif event.key == pygame.K_p:

            self.state = self.STATE_PROFILE

    def handle_menu_click(self, pos):

        for i, btn in enumerate(self.diff_buttons):

            if btn.is_clicked(pos):

                self.menu_index = i

                self.start_game(i)

                return

        if self.profile_button.is_clicked(pos):

            self.state = self.STATE_PROFILE

    def handle_playing_keydown(self, event):

        if event.key == pygame.K_LEFT:

            self.move(-1)

        elif event.key == pygame.K_RIGHT:

            self.move(1)

        elif event.key in (
            pygame.K_UP,
            pygame.K_x
        ):

            self.rotate()

        elif event.key == pygame.K_DOWN:

            self.soft_drop = True

        elif event.key == pygame.K_SPACE:

            self.hard_drop()

        elif event.key == pygame.K_c:

            self.hold()

        elif event.key == pygame.K_b:

            self.return_to_menu()

    def _board_cell_from_mouse(self, pos):

        mx, my = pos

        col = int((mx - BOARD_X) // CELL_SIZE)
        row = int((my - BOARD_Y) // CELL_SIZE)

        return col, row

    def _piece_hit_test(self, pos):

        if self.state != self.STATE_PLAYING:
            return False

        col, row = self._board_cell_from_mouse(pos)

        return any(
            c == col and r == row
            for c, r in self.current.cells()
            if r >= 0
        )

    def _begin_drag(self, pos):

        if not self._piece_hit_test(pos):
            return False

        mouse_col, mouse_row = self._board_cell_from_mouse(pos)

        self.dragging = True

        self.drag_offset_col = mouse_col - self.current.col
        self.drag_offset_row = mouse_row - self.current.row

        self.drag_last_col = self.current.col
        self.drag_last_row = self.current.row

        return True

    def _drag_piece(self, pos):

        if not self.dragging:
            return

        mouse_col, mouse_row = self._board_cell_from_mouse(pos)

        target_col = mouse_col - self.drag_offset_col
        target_row = mouse_row - self.drag_offset_row

        if self.valid_position(
            self.current,
            col=target_col,
            row=target_row
        ):

            moved = (
                target_col != self.current.col
                or target_row != self.current.row
            )

            self.current.col = target_col
            self.current.row = target_row

            if moved:
                self._register_successful_action()

        else:

            if (
                self.drag_last_col is not None
                and self.drag_last_row is not None
            ):

                if self.valid_position(
                    self.current,
                    col=self.drag_last_col,
                    row=self.drag_last_row
                ):

                    self.current.col = self.drag_last_col
                    self.current.row = self.drag_last_row

        self.drag_last_col = self.current.col
        self.drag_last_row = self.current.row

    def _end_drag(self, pos):

        if not self.dragging:
            return

        self._drag_piece(pos)

        self.dragging = False

        self.drag_last_col = None
        self.drag_last_row = None

        self.hard_drop()

    def handle_playing_click(self, pos):

        if self.back_button_ingame.is_clicked(pos):

            self.return_to_menu()

            return

        self._begin_drag(pos)

    def handle_gameover_click(self, pos):

        if self.gameover_restart_button.is_clicked(pos):

            self.start_game(
                DIFFICULTIES.index(self.difficulty)
            )

        elif self.gameover_menu_button.is_clicked(pos):

            self.return_to_menu(
                save_if_scored=False
            )

    def handle_profile_click(self, pos):

        if self.profile_back_button.is_clicked(pos):

            self.state = self.STATE_MENU

    # -----------------------------------------------------
    # LOOP UTAMA
    # -----------------------------------------------------

    def run(self):

        running = True

        while running:

            dt = self.clock.tick(FPS)

            for event in pygame.event.get():

                if event.type == pygame.QUIT:

                    running = False

                elif event.type == pygame.KEYDOWN:

                    if event.key == pygame.K_ESCAPE:

                        running = False

                    elif self.state == self.STATE_MENU:

                        self.handle_menu_keydown(event)

                    elif self.state == self.STATE_PLAYING:

                        self.handle_playing_keydown(event)

                    elif self.state == self.STATE_PROFILE:

                        if event.key == pygame.K_p:
                            self.state = self.STATE_MENU

                elif event.type == pygame.KEYUP:

                    if event.key == pygame.K_DOWN:

                        self.soft_drop = False

                elif (
                    event.type == pygame.MOUSEBUTTONDOWN
                    and event.button == 1
                ):

                    # CEK TOMBOL CLOSE TERLEBIH DAHULU
                    if self.close_button.is_clicked(event.pos):

                        running = False

                    elif self.state == self.STATE_MENU:

                        self.handle_menu_click(event.pos)

                    elif self.state == self.STATE_PLAYING:

                        self.handle_playing_click(event.pos)

                    elif self.state == self.STATE_GAMEOVER:

                        self.handle_gameover_click(event.pos)

                    elif self.state == self.STATE_PROFILE:

                        self.handle_profile_click(event.pos)

                elif event.type == pygame.MOUSEMOTION:

                    if (
                        self.state == self.STATE_PLAYING
                        and self.dragging
                    ):

                        self._drag_piece(event.pos)

                elif (
                    event.type == pygame.MOUSEBUTTONUP
                    and event.button == 1
                ):

                    if (
                        self.state == self.STATE_PLAYING
                        and self.dragging
                    ):

                        self._end_drag(event.pos)

            if self.state == self.STATE_MENU:

                self.draw_menu()

            elif self.state == self.STATE_PROFILE:

                self.draw_profile()

            else:

                self.update(dt)
                self.draw()

        pygame.quit()

# =========================================================
# ENTRY POINT
# =========================================================

if __name__ == "__main__":

    game = Tetris()

    game.run()