import configparser
import random
import sys
from collections import deque

import pygame

CELL = 28
BG = (18, 18, 22)
GRID = (38, 38, 46)
SNAKE_HEAD = (240, 220, 70)
SNAKE_BODY = (90, 180, 100)
PLANT = (70, 210, 90)
PLANT_DIM = (50, 130, 60)
TEXT = (235, 235, 240)
GAME_OVER = (240, 80, 80)


def load_config(path="conf.ini"):
    cfg = configparser.ConfigParser()
    cfg.read(path, encoding="utf-8")
    s = cfg["game"]
    return {
        "n": int(s["n"]),
        "m": int(s["m"]),
        "t": int(s["t"]),
        "t_life": int(s["t_life"]),
        "t_dead": int(s["t_dead"]),
        "p": int(s["p"]),
    }


def bfs_next_step(head, snake_body, plants, n, m):
    """BFS от головы до ближайшего растения. Тело змейки и стены - препятствия.
    Возвращает первое направление (dx, dy) на пути или None, если еда недостижима."""
    if not plants:
        return None
    obstacles = set(snake_body)
    targets = set(plants.keys())

    parents = {head: None}
    queue = deque([head])
    found = None

    while queue:
        cur = queue.popleft()
        if cur in targets:
            found = cur
            break
        cx, cy = cur
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = cx + dx, cy + dy
            if not (0 <= nx < n and 0 <= ny < m):
                continue
            nxt = (nx, ny)
            if nxt in obstacles or nxt in parents:
                continue
            parents[nxt] = cur
            queue.append(nxt)

    if found is None:
        return None

    cur = found
    while parents[cur] != head:
        cur = parents[cur]
    return (cur[0] - head[0], cur[1] - head[1])


def survival_step(head, snake_body, n, m):
    """Если до еды не дойти - выбираем шаг, который оставляет максимум свободного места."""
    body_no_tail = set(list(snake_body)[:-1])
    best = None
    best_space = -1
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        nx, ny = head[0] + dx, head[1] + dy
        if not (0 <= nx < n and 0 <= ny < m):
            continue
        if (nx, ny) in body_no_tail:
            continue
        space = flood_fill_size((nx, ny), body_no_tail | {head}, n, m)
        if space > best_space:
            best_space = space
            best = (dx, dy)
    return best


def flood_fill_size(start, blocked, n, m, limit=400):
    seen = {start}
    queue = deque([start])
    while queue and len(seen) < limit:
        x, y = queue.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if not (0 <= nx < n and 0 <= ny < m):
                continue
            if (nx, ny) in blocked or (nx, ny) in seen:
                continue
            seen.add((nx, ny))
            queue.append((nx, ny))
    return len(seen)


def spawn_plants(plants, snake, n, m, p, t_life):
    occupied = set(snake) | set(plants.keys())
    free = [(x, y) for x in range(n) for y in range(m) if (x, y) not in occupied]
    if not free:
        return
    count = random.randint(0, p)
    count = min(count, len(free))
    for pos in random.sample(free, count):
        plants[pos] = random.randint(1, t_life)


def age_plants(plants):
    for pos in list(plants.keys()):
        plants[pos] -= 1
        if plants[pos] <= 0:
            del plants[pos]


def draw_field(screen, n, m, snake, plants, t_life, life, t_dead, font_small):
    screen.fill(BG)
    for x in range(n):
        for y in range(m):
            pygame.draw.rect(screen, GRID, (x * CELL, y * CELL, CELL, CELL), 1)

    for (x, y), remaining in plants.items():
        ratio = remaining / max(t_life, 1)
        r = int(PLANT_DIM[0] + (PLANT[0] - PLANT_DIM[0]) * ratio)
        g = int(PLANT_DIM[1] + (PLANT[1] - PLANT_DIM[1]) * ratio)
        b = int(PLANT_DIM[2] + (PLANT[2] - PLANT_DIM[2]) * ratio)
        pygame.draw.rect(screen, (r, g, b), (x * CELL + 4, y * CELL + 4, CELL - 8, CELL - 8))

    for i, (x, y) in enumerate(snake):
        color = SNAKE_HEAD if i == 0 else SNAKE_BODY
        pygame.draw.rect(screen, color, (x * CELL + 1, y * CELL + 1, CELL - 2, CELL - 2))

    hud = font_small.render(
        f"Длина: {len(snake)}   До голода: {life}/{t_dead}   Растений: {len(plants)}",
        True,
        TEXT,
    )
    screen.blit(hud, (8, m * CELL - 24))


def draw_game_over(screen, n, m, snake, font_big, font_small, reason):
    overlay = pygame.Surface((n * CELL, m * CELL), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 190))
    screen.blit(overlay, (0, 0))

    title = font_big.render("Игра окончена", True, GAME_OVER)
    screen.blit(title, title.get_rect(center=(n * CELL // 2, m * CELL // 2 - 40)))

    sub = font_small.render(reason, True, TEXT)
    screen.blit(sub, sub.get_rect(center=(n * CELL // 2, m * CELL // 2)))

    score = font_small.render(f"Длина змейки: {len(snake)}", True, TEXT)
    screen.blit(score, score.get_rect(center=(n * CELL // 2, m * CELL // 2 + 30)))

    hint = font_small.render("Нажмите Esc для выхода", True, TEXT)
    screen.blit(hint, hint.get_rect(center=(n * CELL // 2, m * CELL // 2 + 70)))


def main():
    cfg = load_config()
    n, m = cfg["n"], cfg["m"]
    t = cfg["t"]
    t_life = cfg["t_life"]
    t_dead = cfg["t_dead"]
    p = cfg["p"]

    pygame.init()
    screen = pygame.display.set_mode((n * CELL, m * CELL))
    pygame.display.set_caption("Snake AI")
    clock = pygame.time.Clock()
    font_big = pygame.font.SysFont("arial", 48, bold=True)
    font_small = pygame.font.SysFont("arial", 20)

    cx, cy = n // 2, m // 2
    snake = deque([(cx, cy)])
    plants = {}
    life = t_dead
    alive = True
    death_reason = ""

    spawn_plants(plants, snake, n, m, p, t_life)

    last_tick = pygame.time.get_ticks()

    while True:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit()
                return
            if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
                pygame.quit()
                return

        now = pygame.time.get_ticks()
        if alive and now - last_tick >= t:
            last_tick = now

            head = snake[0]
            direction = bfs_next_step(head, snake, plants, n, m)
            if direction is None:
                direction = survival_step(head, snake, n, m)

            if direction is None:
                alive = False
                death_reason = "Змейка зажата и не может ходить"
            else:
                nx, ny = head[0] + direction[0], head[1] + direction[1]
                if not (0 <= nx < n and 0 <= ny < m):
                    alive = False
                    death_reason = "Врезалась в стену"
                else:
                    new_head = (nx, ny)
                    ate = new_head in plants
                    body_block = set(snake) if ate else set(list(snake)[:-1])
                    if new_head in body_block:
                        alive = False
                        death_reason = "Врезалась в себя"
                    else:
                        snake.appendleft(new_head)
                        if ate:
                            del plants[new_head]
                            life = t_dead
                        else:
                            snake.pop()
                            life -= 1
                            if life <= 0:
                                alive = False
                                death_reason = "Умерла от голода"

            if alive:
                age_plants(plants)
                spawn_plants(plants, snake, n, m, p, t_life)

        draw_field(screen, n, m, snake, plants, t_life, life, t_dead, font_small)
        if not alive:
            draw_game_over(screen, n, m, snake, font_big, font_small, death_reason)
        pygame.display.flip()
        clock.tick(60)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pygame.quit()
        sys.exit(0)
