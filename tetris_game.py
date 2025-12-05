import pygame
import random
import sys

pygame.init()

WIDTH, HEIGHT = 600, 700
BLOCK_SIZE = 30
PLAY_WIDTH = 10 * BLOCK_SIZE
PLAY_HEIGHT = 20 * BLOCK_SIZE
PLAY_X = 50
PLAY_Y = 50

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Tetris Auto-Play Human Mode")

FONT = pygame.font.SysFont("Arial", 24)
BIG_FONT = pygame.font.SysFont("Arial", 36)

# Shapes
shapes = [
    [['.....', '.....', '..00.', '.00..', '.....'],
     ['.....', '..0..', '..00.', '...0.', '.....']],
    [['.....', '.....', '.00..', '..00.', '.....'],
     ['.....', '..0..', '.00..', '.0...', '.....']],
    [['.....', '..0..', '..0..', '..0..', '..0..']],
    [['.....', '.....', '.00..', '.00..', '.....']],
    [['.....', '.0...', '.000.', '.....', '.....'],
     ['.....', '..00.', '..0..', '..0..', '.....'],
     ['.....', '.....', '.000.', '...0.', '.....'],
     ['.....', '..0..', '..0..', '.00..', '.....']],
    [['.....', '...0.', '.000.', '.....', '.....'],
     ['.....', '..0..', '..0..', '..00.', '.....'],
     ['.....', '.....', '.000.', '.0...', '.....'],
     ['.....', '.00..', '..0..', '..0..', '.....']],
    [['.....', '..0..', '.000.', '.....', '.....'],
     ['.....', '..0..', '..00.', '..0..', '.....']]
]

colors = [
    (0,255,255),
    (0,255,0),
    (255,0,0),
    (255,255,0),
    (255,165,0),
    (0,0,255),
    (128,0,128)
]

class Piece:
    def __init__(self, x, y, shape):
        self.x = x
        self.y = y
        self.shape = shape
        self.rot = 0
        self.color = colors[shapes.index(shape)]

    def image(self):
        return self.shape[self.rot % len(self.shape)]

    def rotate(self, grid):
        old = self.rot
        self.rot = (self.rot + 1) % len(self.shape)
        if not valid_position(self, grid):
            self.rot = old

    def move(self, dx, dy, grid):
        old_x, old_y = self.x, self.y
        self.x += dx
        self.y += dy
        if not valid_position(self, grid):
            self.x, self.y = old_x, old_y
            return False
        return True

def create_grid(locked_positions):
    grid = [[(30,30,30) for _ in range(10)] for _ in range(20)]
    for (x,y), color in locked_positions.items():
        grid[y][x] = color
    return grid

def valid_position(piece, grid):
    for i, line in enumerate(piece.image()):
        for j, col in enumerate(line):
            if col == '0':
                px, py = piece.x + j - 2, piece.y + i - 2
                if px < 0 or px > 9 or py > 19:
                    return False
                if py >= 0 and grid[py][px] != (30,30,30):
                    return False
    return True

def get_shape():
    return Piece(5, 0, random.choice(shapes))

def draw_grid(screen, grid):
    for y in range(20):
        for x in range(10):
            pygame.draw.rect(screen, grid[y][x],
                             (PLAY_X+x*BLOCK_SIZE, PLAY_Y+y*BLOCK_SIZE, BLOCK_SIZE, BLOCK_SIZE), 0)
    # Grid lines
    for x in range(11):
        pygame.draw.line(screen, (50,50,50),
                         (PLAY_X + x*BLOCK_SIZE, PLAY_Y),
                         (PLAY_X + x*BLOCK_SIZE, PLAY_Y + PLAY_HEIGHT))
    for y in range(21):
        pygame.draw.line(screen, (50,50,50),
                         (PLAY_X, PLAY_Y + y*BLOCK_SIZE),
                         (PLAY_X + PLAY_WIDTH, PLAY_Y + y*BLOCK_SIZE))

def draw_piece(screen, piece):
    for i, line in enumerate(piece.image()):
        for j, col in enumerate(line):
            if col == '0':
                x = PLAY_X + (piece.x + j - 2) * BLOCK_SIZE
                y = PLAY_Y + (piece.y + i - 2) * BLOCK_SIZE
                pygame.draw.rect(screen, piece.color, (x,y,BLOCK_SIZE,BLOCK_SIZE), 0)

def draw_side_panel(screen, next_piece, score, level, lines_cleared, ai_on):
    txt = FONT.render(f"Score: {score}", True, (255,255,255))
    screen.blit(txt, (350, 70))
    screen.blit(FONT.render(f"Level: {level}", True, (255,255,255)), (350, 110))
    screen.blit(FONT.render(f"Lines: {lines_cleared}", True, (255,255,255)), (350, 150))
    status = "ON" if ai_on else "OFF"
    screen.blit(FONT.render(f"AI: {status}", True, (0,255,0) if ai_on else (255,0,0)), (350, 190))

def clear_lines(locked):
    removed = 0
    for y in range(19, -1, -1):
        row = [(x,y) for x in range(10)]
        if all((pos in locked) for pos in row):
            removed += 1
            for pos in row:
                del locked[pos]
            for yy in range(y-1, -1, -1):
                for x in range(10):
                    if (x,yy) in locked:
                        locked[(x,yy+1)] = locked[(x,yy)]
                        del locked[(x,yy)]
    return removed

# Evaluate AI board
def evaluate_grid(grid):
    holes = 0
    bumpiness = 0

    heights = []
    for col in range(10):
        h = 0
        for row in range(20):
            if grid[row][col] != (30,30,30):
                h = 20-row
                break
        heights.append(h)

    for c in range(9):
        bumpiness += abs(heights[c] - heights[c+1])

    for c in range(10):
        block_seen = False
        for r in range(20):
            if grid[r][c] != (30,30,30):
                block_seen = True
            elif block_seen:
                holes += 1

    return -(holes*4 + bumpiness*0.5 + sum(heights)*0.3)

def simulate_piece(piece, grid, locked):
    best_score = -999999
    best_move = (0, piece.x)

    for rot in range(len(piece.shape)):
        test_piece = Piece(piece.x, piece.y, piece.shape)
        test_piece.rot = rot

        for x in range(10):
            test_piece.x = x
            test_piece.y = piece.y

            if not valid_position(test_piece, grid):
                continue

            while valid_position(test_piece, grid):
                test_piece.y += 1
            test_piece.y -= 1

            sim_lock = locked.copy()
            for i, line in enumerate(test_piece.image()):
                for j, col in enumerate(line):
                    if col == "0":
                        px = test_piece.x + j - 2
                        py = test_piece.y + i - 2
                        if py >= 0:
                            sim_lock[(px,py)] = test_piece.color

            sim_grid = create_grid(sim_lock)
            value = evaluate_grid(sim_grid)

            if value > best_score:
                best_score = value
                best_move = (rot, x)

    return best_move

# ------------------------------------------------------------------------------------

def main():
    clock = pygame.time.Clock()

    locked = {}
    grid = create_grid(locked)

    current_piece = get_shape()
    next_piece = get_shape()

    fall_time = 0
    fall_speed = 500

    ai_on = True

    score = 0
    level = 1
    lines_cleared = 0

    running = True

    while running:
        grid = create_grid(locked)
        fall_time += clock.get_rawtime()
        clock.tick()

        # ------------------------------------------------------------------------------------
        # HUMAN-LIKE AI
        # ------------------------------------------------------------------------------------
        if ai_on:

            # Decide best move once
            if not hasattr(current_piece, "plan"):
                rot, xx = simulate_piece(current_piece, grid, locked)
                current_piece.plan = (rot, xx)
                current_piece.phase = "rotate"
                current_piece.last_tick = pygame.time.get_ticks()

            target_rot, target_x = current_piece.plan
            now = pygame.time.get_ticks()

            # Delay → makes AI look human
            if now - current_piece.last_tick > 120:
                current_piece.last_tick = now

                if current_piece.phase == "rotate":
                    if current_piece.rot != target_rot:
                        current_piece.rotate(grid)
                    else:
                        current_piece.phase = "move"

                elif current_piece.phase == "move":
                    if current_piece.x < target_x:
                        current_piece.move(1, 0, grid)
                    elif current_piece.x > target_x:
                        current_piece.move(-1, 0, grid)
                    else:
                        current_piece.phase = "drop"

                elif current_piece.phase == "drop":
                    moved = current_piece.move(0, 1, grid)
                    if not moved:
                        # lock piece
                        for i, line in enumerate(current_piece.image()):
                            for j, col in enumerate(line):
                                if col == '0':
                                    px = current_piece.x + j - 2
                                    py = current_piece.y + i - 2
                                    if py >= 0:
                                        locked[(px,py)] = current_piece.color

                        cleared = clear_lines(locked)
                        if cleared:
                            lines_cleared += cleared
                            score += 100 * cleared

                        current_piece = next_piece
                        next_piece = get_shape()
                        if not valid_position(current_piece, create_grid(locked)):
                            running = False
                        continue

            # DRAW
            screen.fill((0,0,0))
            draw_grid(screen, grid)
            draw_piece(screen, current_piece)
            draw_side_panel(screen, next_piece, score, level, lines_cleared, ai_on)
            pygame.display.update()
            continue

        # Keys
        for event in pygame.event.get():
            if event.type==pygame.QUIT:
                running=False
            if event.type==pygame.KEYDOWN:
                if event.key==pygame.K_a:
                    ai_on = not ai_on

        # Gravity
        if fall_time >= fall_speed:
            fall_time = 0
            if not current_piece.move(0,1,grid):
                for i, line in enumerate(current_piece.image()):
                    for j, col in enumerate(line):
                        if col == '0':
                            px = current_piece.x + j - 2
                            py = current_piece.y + i - 2
                            if py >= 0:
                                locked[(px,py)] = current_piece.color

                cleared = clear_lines(locked)
                if cleared:
                    lines_cleared += cleared
                    score += 100 * cleared

                current_piece = next_piece
                next_piece = get_shape()
                if not valid_position(current_piece, create_grid(locked)):
                    running = False

        screen.fill((0,0,0))
        draw_grid(screen, grid)
        draw_piece(screen, current_piece)
        draw_side_panel(screen, next_piece, score, level, lines_cleared, ai_on)
        pygame.display.update()

    pygame.quit()
    sys.exit()

main()
