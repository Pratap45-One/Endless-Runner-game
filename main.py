
import pygame, random, sys, os, time
from pathlib import Path

BASE = Path(__file__).resolve().parent
ASSETS = BASE / "assets"
ASSETS.mkdir(exist_ok=True)

WIDTH, HEIGHT = 800, 400
FPS = 60
GROUND_Y = HEIGHT - 60
GRAVITY = 0.9

# Colors
WHITE = (255,255,255)
BLACK = (0,0,0)
SKY = (135, 206, 235)
GROUND = (50, 50, 50)
PLAYER_COLOR = (30, 144, 255)
OBSTACLE_COLOR = (220,20,60)
POWERUP_COLOR = (255,215,0)

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Endless Runner - Enhanced")
clock = pygame.time.Clock()
font = pygame.font.SysFont(None, 32)
big_font = pygame.font.SysFont(None, 64)

# Load sounds (some may be missing if not generated)
def load_sound(name):
    p = ASSETS / name
    if p.exists():
        try:
            return pygame.mixer.Sound(str(p))
        except Exception as e:
            print("Failed to load", p, e)
    return None

SOUND_JUMP = load_sound("jump.wav")
SOUND_GAMEOVER = load_sound("gameover.wav")
SOUND_POWER = load_sound("powerup.wav")

# High score file
HS_FILE = BASE / "highscore.txt"
if not HS_FILE.exists():
    HS_FILE.write_text("0")

def get_highscore():
    try:
        return int(HS_FILE.read_text().strip() or "0")
    except:
        return 0

def set_highscore(v):
    HS_FILE.write_text(str(v))

# Player with simple 2-frame animation
class Player:
    def __init__(self):
        self.width = 40
        self.height = 50
        self.x = 80
        self.y = GROUND_Y - self.height
        self.vel_y = 0
        self.on_ground = True
        self.rect = pygame.Rect(self.x, self.y, self.width, self.height)
        self.frame = 0
        self.anim_timer = 0
        self.invincible = False
        self.inv_timer = 0

    def jump(self):
        if self.on_ground:
            self.vel_y = -15
            self.on_ground = False
            if SOUND_JUMP: SOUND_JUMP.play()

    def update(self):
        self.vel_y += GRAVITY
        self.y += self.vel_y
        if self.y >= GROUND_Y - self.height:
            self.y = GROUND_Y - self.height
            self.vel_y = 0
            self.on_ground = True
        self.rect.topleft = (self.x, self.y)
        # animation
        self.anim_timer += 1
        if self.anim_timer > 10:
            self.frame = (self.frame + 1) % 2
            self.anim_timer = 0
        # invincibility timer
        if self.invincible:
            self.inv_timer -= 1
            if self.inv_timer <= 0:
                self.invincible = False

    def draw(self, surf):
        # different frame: raise leg
        h = self.height
        w = self.width
        if self.frame == 0:
            pygame.draw.rect(surf, PLAYER_COLOR, (self.x, self.y, w, h))
            pygame.draw.rect(surf, (20,20,20), (self.x+8, self.y+10, 6,6)) # eye
        else:
            pygame.draw.rect(surf, PLAYER_COLOR, (self.x, self.y, w, h-6))
            pygame.draw.rect(surf, PLAYER_COLOR, (self.x, self.y+h-6, w, 6))
            pygame.draw.rect(surf, (20,20,20), (self.x+8, self.y+6, 6,6)) # eye
        if self.invincible:
            # flash outline
            pygame.draw.rect(surf, (255,215,0), (self.x-2, self.y-2, w+4, h+4), 2)

# Obstacles
class Obstacle:
    def __init__(self, x, w, h, speed):
        self.rect = pygame.Rect(x, GROUND_Y - h, w, h)
        self.speed = speed

    def update(self):
        self.rect.x -= self.speed

    def draw(self, surf):
        pygame.draw.rect(surf, OBSTACLE_COLOR, self.rect)

    def off_screen(self):
        return self.rect.right < 0

# Power-up
class Powerup:
    def __init__(self, x, kind='score'):
        self.x = x
        self.y = GROUND_Y - 100
        self.rect = pygame.Rect(self.x, self.y, 20, 20)
        self.kind = kind  # 'score' or 'inv'
        self.speed = 5

    def update(self):
        self.rect.x -= self.speed

    def draw(self, surf):
        pygame.draw.circle(surf, POWERUP_COLOR, self.rect.center, 10)
        # star-like lines
        cx, cy = self.rect.center
        pygame.draw.line(surf, (255,255,255), (cx-6,cy), (cx+6,cy), 2)
        pygame.draw.line(surf, (255,255,255), (cx,cy-6), (cx,cy+6), 2)

    def off_screen(self):
        return self.rect.right < 0

def draw_ground(surf):
    pygame.draw.rect(surf, GROUND, (0, GROUND_Y, WIDTH, HEIGHT - GROUND_Y))

def draw_text(surf, text, size, x, y, center=False, color=BLACK):
    f = font if size=='small' else big_font
    rendered = f.render(text, True, color)
    r = rendered.get_rect()
    if center:
        r.center = (x, y)
    else:
        r.topleft = (x, y)
    surf.blit(rendered, r)

def start_screen():
    screen.fill(SKY)
    draw_ground(screen)
    draw_text(screen, "ENDLESS RUNNER", 'big', WIDTH//2, HEIGHT//2 - 40, center=True)
    draw_text(screen, "Press SPACE to start", 'small', WIDTH//2, HEIGHT//2 + 20, center=True)
    hs = get_highscore()
    draw_text(screen, f"High Score: {hs}", 'small', WIDTH//2, HEIGHT//2 + 60, center=True)
    pygame.display.flip()
    waiting = True
    while waiting:
        clock.tick(FPS)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_SPACE, pygame.K_UP):
                    waiting = False

def main():
    player = Player()
    obstacles = []
    powerups = []
    spawn_timer = 0
    spawn_interval = 80
    base_speed = 6
    score = 0
    score_timer = 0
    running = True
    game_over = False
    gameover_cool = 0

    while running:
        dt = clock.tick(FPS)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_SPACE, pygame.K_UP):
                    if not game_over:
                        player.jump()
                if event.key == pygame.K_r and game_over:
                    return True
                if event.key == pygame.K_ESCAPE:
                    running = False

        if not game_over:
            player.update()

            # spawn obstacles
            spawn_timer += 1
            if spawn_timer >= spawn_interval:
                spawn_timer = 0
                w = random.randint(20, 40)
                h = random.randint(30, 70)
                x = WIDTH + 20
                speed = base_speed + score // 100
                obstacles.append(Obstacle(x, w, h, speed))
                # occasionally spawn a powerup
                if random.random() < 0.2:
                    kind = 'inv' if random.random() < 0.3 else 'score'
                    powerups.append(Powerup(WIDTH + 40, kind=kind))
                if spawn_interval > 45:
                    spawn_interval -= 0.2

            for ob in obstacles:
                ob.update()
            obstacles = [o for o in obstacles if not o.off_screen()]

            for p in powerups:
                p.update()
            powerups = [p for p in powerups if not p.off_screen()]

            # collision detection
            for ob in obstacles:
                if player.rect.colliderect(ob.rect):
                    if not player.invincible:
                        game_over = True
                        if SOUND_GAMEOVER: SOUND_GAMEOVER.play()
                        # update high score
                        hs = get_highscore()
                        if score > hs:
                            set_highscore(score)
                        break

            # collect powerups
            for pu in list(powerups):
                if player.rect.colliderect(pu.rect):
                    if pu.kind == 'score':
                        score += 50
                    else:
                        player.invincible = True
                        player.inv_timer = FPS * 3  # 3 seconds
                    if SOUND_POWER: SOUND_POWER.play()
                    powerups.remove(pu)

            # score increment
            score_timer += 1
            if score_timer >= 6:
                score += 1
                score_timer = 0

        # draw
        screen.fill(SKY)
        draw_ground(screen)
        for ob in obstacles:
            ob.draw(screen)
        for pu in powerups:
            pu.draw(screen)
        player.draw(screen)

        draw_text(screen, f"Score: {score}", 'small', 10, 10)
        hs = get_highscore()
        draw_text(screen, f"High: {hs}", 'small', WIDTH-120, 10)

        if game_over:
            draw_text(screen, "GAME OVER", 'big', WIDTH//2, HEIGHT//2 - 20, center=True)
            draw_text(screen, "Press R to Restart", 'small', WIDTH//2, HEIGHT//2 + 30, center=True)

        pygame.display.flip()

    pygame.quit()
    return False

if __name__ == "__main__":
    # check assets existence - sounds should be present
    start_screen()
    while True:
        restart = main()
        if not restart:
            break
    pygame.quit()
    sys.exit()
