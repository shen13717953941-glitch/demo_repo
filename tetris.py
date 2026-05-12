#!/usr/bin/env python3
"""
俄罗斯方块 — 使用方向键操作，空格硬降，P 暂停。
"""

import random
import sys

import pygame

# 窗口与网格
CELL = 32
COLS, ROWS = 10, 20
WIDTH, HEIGHT = COLS * CELL, ROWS * CELL
SIDEBAR = 180
FPS = 60

# 颜色
BLACK = (18, 18, 24)
GRID = (40, 40, 55)
COLORS = [
    (0, 240, 240),  # I
    (0, 0, 240),  # J
    (240, 160, 0),  # L
    (240, 240, 0),  # O
    (0, 240, 0),  # S
    (160, 0, 240),  # T
    (240, 0, 0),  # Z
]

# 七种形状 (相对原点 0,0 的单元格偏移)
SHAPES = [
    [(0, 0), (1, 0), (2, 0), (3, 0)],  # I
    [(0, 0), (0, 1), (1, 1), (2, 1)],  # J
    [(2, 0), (0, 1), (1, 1), (2, 1)],  # L
    [(0, 0), (1, 0), (0, 1), (1, 1)],  # O
    [(1, 0), (2, 0), (0, 1), (1, 1)],  # S
    [(1, 0), (0, 1), (1, 1), (2, 1)],  # T
    [(0, 0), (1, 0), (1, 1), (2, 1)],  # Z
]


def rotate_cells(cells, clockwise: bool = True):
    """绕 (0,0) 旋转 90°，顺时针或逆时针。"""
    if clockwise:
        return [(-y, x) for x, y in cells]
    return [(y, -x) for x, y in cells]


class Piece:
    def __init__(self, kind: int):
        self.kind = kind
        self.color = COLORS[kind]
        self.cells = [tuple(c) for c in SHAPES[kind]]
        self.x = COLS // 2 - 2
        self.y = 0

    def get_positions(self):
        return [(self.x + dx, self.y + dy) for dx, dy in self.cells]


class Tetris:
    def __init__(self):
        self.grid: dict[tuple[int, int], tuple[int, int, int]] = {}
        self.current: Piece | None = None
        self.next_kind = random.randint(0, len(SHAPES) - 1)
        self.score = 0
        self.level = 1
        self.lines_cleared = 0
        self.game_over = False
        self.spawn()

    def spawn(self):
        kind = self.next_kind
        self.next_kind = random.randint(0, len(SHAPES) - 1)
        self.current = Piece(kind)
        if self.collision(self.current, 0, 0):
            self.game_over = True

    def collision(self, piece: Piece, dx: int, dy: int, cells=None) -> bool:
        cells = cells or piece.cells
        for cx, cy in cells:
            x, y = piece.x + dx + cx, piece.y + dy + cy
            if x < 0 or x >= COLS or y >= ROWS:
                return True
            if y >= 0 and (x, y) in self.grid:
                return True
        return False

    def try_move(self, dx: int, dy: int) -> bool:
        if not self.current or self.game_over:
            return False
        if not self.collision(self.current, dx, dy):
            self.current.x += dx
            self.current.y += dy
            return True
        return False

    def try_rotate(self, clockwise: bool = True) -> bool:
        if not self.current or self.game_over:
            return False
        p = self.current
        new_cells = rotate_cells(p.cells, clockwise)
        kicks = [0, -1, 1, -2, 2]
        for k in kicks:
            if not self.collision(p, k, 0, new_cells):
                p.x += k
                p.cells = new_cells
                return True
        return False

    def lock(self):
        if not self.current:
            return
        p = self.current
        for x, y in p.get_positions():
            if y >= 0:
                self.grid[(x, y)] = p.color
        self.clear_lines()
        self.spawn()

    def clear_lines(self):
        full_rows = [
            y for y in range(ROWS) if all((x, y) in self.grid for x in range(COLS))
        ]
        if not full_rows:
            return
        offset = 0
        new_grid: dict[tuple[int, int], tuple[int, int, int]] = {}
        for y in range(ROWS - 1, -1, -1):
            if y in full_rows:
                offset += 1
                continue
            for x in range(COLS):
                if (x, y) in self.grid:
                    new_grid[(x, y + offset)] = self.grid[(x, y)]
        self.grid = new_grid
        n = len(full_rows)
        if n:
            self.lines_cleared += n
            self.score += (100 * n * n) * self.level
            self.level = 1 + self.lines_cleared // 10

    def hard_drop(self):
        if not self.current or self.game_over:
            return
        while self.try_move(0, 1):
            self.score += 2
        self.lock()


def draw_board(screen, game: Tetris, font: pygame.font.Font, paused: bool):
    board_surf = pygame.Surface((WIDTH, HEIGHT))
    board_surf.fill(BLACK)
    for x in range(COLS + 1):
        pygame.draw.line(board_surf, GRID, (x * CELL, 0), (x * CELL, HEIGHT))
    for y in range(ROWS + 1):
        pygame.draw.line(board_surf, GRID, (0, y * CELL), (WIDTH, y * CELL))

    for (gx, gy), color in game.grid.items():
        pygame.draw.rect(
            board_surf,
            color,
            (gx * CELL + 1, gy * CELL + 1, CELL - 2, CELL - 2),
            border_radius=4,
        )

    if game.current and not game.game_over:
        for gx, gy in game.current.get_positions():
            if gy >= 0:
                pygame.draw.rect(
                    board_surf,
                    game.current.color,
                    (gx * CELL + 1, gy * CELL + 1, CELL - 2, CELL - 2),
                    border_radius=4,
                )

    screen.blit(board_surf, (0, 0))

    # 侧栏
    sx = WIDTH + 16
    sy = 16
    screen.blit(font.render("俄罗斯方块", True, (220, 220, 230)), (sx, sy))
    sy += 40
    screen.blit(font.render(f"分数: {game.score}", True, (200, 200, 210)), (sx, sy))
    sy += 32
    screen.blit(font.render(f"等级: {game.level}", True, (200, 200, 210)), (sx, sy))
    sy += 32
    screen.blit(font.render(f"消行: {game.lines_cleared}", True, (200, 200, 210)), (sx, sy))
    sy += 48
    screen.blit(font.render("下一块", True, (180, 180, 195)), (sx, sy))
    sy += 28
    preview = pygame.Surface((4 * CELL, 4 * CELL))
    preview.fill(BLACK)
    nk = game.next_kind
    for dx, dy in SHAPES[nk]:
        px, py = dx + 1, dy + 1
        pygame.draw.rect(
            preview,
            COLORS[nk],
            (px * CELL + 2, py * CELL + 2, CELL - 4, CELL - 4),
            border_radius=4,
        )
    screen.blit(preview, (sx, sy))
    sy += 4 * CELL + 24

    hints = [
        "← → 移动",
        "↑ 旋转",
        "↓ 加速",
        "空格 硬降",
        "P 暂停",
        "R 重开",
    ]
    small = pygame.font.Font(None, 22)
    for line in hints:
        screen.blit(small.render(line, True, (140, 140, 155)), (sx, sy))
        sy += 24

    if paused:
        overlay = pygame.Surface((WIDTH, HEIGHT))
        overlay.set_alpha(180)
        overlay.fill((0, 0, 0))
        screen.blit(overlay, (0, 0))
        big = pygame.font.Font(None, 48)
        t = big.render("暂停", True, (255, 255, 255))
        screen.blit(t, t.get_rect(center=(WIDTH // 2, HEIGHT // 2)))

    if game.game_over:
        overlay = pygame.Surface((WIDTH, HEIGHT))
        overlay.set_alpha(200)
        overlay.fill((30, 0, 0))
        screen.blit(overlay, (0, 0))
        big = pygame.font.Font(None, 44)
        t = big.render("游戏结束", True, (255, 220, 220))
        screen.blit(t, t.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 20)))
        t2 = pygame.font.Font(None, 26).render("按 R 重新开始", True, (255, 200, 200))
        screen.blit(t2, t2.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 24)))


def drop_interval_ms(level: int) -> int:
    return max(120, 800 - (level - 1) * 70)


def main():
    pygame.init()
    pygame.display.set_caption("俄罗斯方块")
    screen = pygame.display.set_mode((WIDTH + SIDEBAR, HEIGHT))
    clock = pygame.time.Clock()
    font = pygame.font.Font(None, 28)

    game = Tetris()
    paused = False
    soft_drop = False
    accum = 0
    last_tick = pygame.time.get_ticks()

    while True:
        now = pygame.time.get_ticks()
        dt = now - last_tick
        last_tick = now

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit(0)
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_p:
                    paused = not paused
                elif event.key == pygame.K_r:
                    game = Tetris()
                    paused = False
                    soft_drop = False
                    accum = 0
                elif not paused and not game.game_over:
                    if event.key == pygame.K_LEFT:
                        game.try_move(-1, 0)
                    elif event.key == pygame.K_RIGHT:
                        game.try_move(1, 0)
                    elif event.key == pygame.K_DOWN:
                        soft_drop = True
                    elif event.key == pygame.K_UP:
                        game.try_rotate(True)
                    elif event.key == pygame.K_SPACE:
                        game.hard_drop()
            if event.type == pygame.KEYUP:
                if event.key == pygame.K_DOWN:
                    soft_drop = False

        if not paused and not game.game_over:
            interval = drop_interval_ms(game.level)
            if soft_drop:
                interval = min(interval, 50)
            accum += dt
            while accum >= interval:
                accum -= interval
                if not game.try_move(0, 1):
                    game.lock()
                    if soft_drop:
                        game.score += 1
                    accum = 0
                if game.game_over:
                    accum = 0
                    break

        screen.fill(BLACK)
        draw_board(screen, game, font, paused)
        pygame.display.flip()
        clock.tick(FPS)


if __name__ == "__main__":
    main()
