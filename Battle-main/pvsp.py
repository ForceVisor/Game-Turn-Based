# local_1v1.py
import pygame
import random
import os

pygame.init()
clock = pygame.time.Clock()
FPS = 60

# Window
BOTTOM_PANEL = 140
SCREEN_W = 1000
SCREEN_H = 500 + BOTTOM_PANEL
screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
pygame.display.set_caption("Local 1v1 - 3 units each")

# Colors & font
WHITE = (255,255,255)
BLACK = (0,0,0)
RED = (200,40,40)
GREEN = (40,200,40)
BLUE = (40,120,200)
YELLOW = (240,220,60)
GREY = (80,80,80)
FONT = pygame.font.SysFont("arial", 20)

ASSET_ROOT = "img"  # tempat Anda taruh aset: img/Player1/Attacker/*.png dll

# Simple Button (rect) so we don't depend on external button.py
class SimpleButton:
    def __init__(self, x, y, w, h, text):
        self.rect = pygame.Rect(x,y,w,h)
        self.text = text
    def draw(self, surf):
        pygame.draw.rect(surf, GREY, self.rect)
        pygame.draw.rect(surf, BLACK, self.rect, 2)
        txt = FONT.render(self.text, True, WHITE)
        surf.blit(txt, (self.rect.centerx - txt.get_width()/2, self.rect.centery - txt.get_height()/2))
    def clicked(self, pos, mouse_down):
        return mouse_down and self.rect.collidepoint(pos)

# Fighter/Unit
class Unit:
    def __init__(self, x, y, player, role, max_hp, strength, potions=0):
        self.x = x; self.y = y
        self.player = player  # 1 or 2
        self.role = role  # 'Attacker','Healer','Shielder'
        self.max_hp = max_hp
        self.hp = max_hp
        self.strength = strength
        self.potions = potions
        self.alive = True
        self.shield = 0      # damage reduction for next incoming attack
        self.image = self.load_image()
        self.rect = self.image.get_rect(center=(x,y))
        self.action = 'idle' # for future animation hooks

    def load_image(self):
        # try load first idle frame: img/Player{n}/{Role}/idle.png
        path = os.path.join(ASSET_ROOT, f"Player{self.player}", self.role, "idle.png")
        if os.path.exists(path):
            try:
                img = pygame.image.load(path).convert_alpha()
                img = pygame.transform.scale(img, (int(img.get_width()*1.6), int(img.get_height()*1.6)))
                return img
            except Exception:
                pass
        # fallback placeholder
        surf = pygame.Surface((120,120), pygame.SRCALPHA)
        color = BLUE if self.player==1 else RED
        pygame.draw.rect(surf, color, (0,0,120,120))
        txt = FONT.render(self.role[0], True, WHITE)
        surf.blit(txt, (50,50))
        return surf

    def draw(self, surf, selected=False):
        surf.blit(self.image, self.rect)
        # border if selected
        if selected:
            pygame.draw.rect(surf, YELLOW, self.rect, 3)
        # hp bar
        bar_w = 100
        bar_h = 10
        bx = self.rect.centerx - bar_w//2
        by = self.rect.bottom + 6
        pygame.draw.rect(surf, RED, (bx,by,bar_w,bar_h))
        hp_ratio = max(0, self.hp) / self.max_hp
        pygame.draw.rect(surf, GREEN, (bx,by, int(bar_w*hp_ratio), bar_h))
        # shield indicator
        if self.shield > 0:
            s_txt = FONT.render(f"Shield:{self.shield}", True, YELLOW)
            surf.blit(s_txt, (self.rect.left, self.rect.top - 20))
        # name/player label
        lbl = FONT.render(f"P{self.player} {self.role}", True, WHITE)
        surf.blit(lbl, (self.rect.left, self.rect.top - 40))

    def take_damage(self, amount):
        # shield reduces incoming damage (flat)
        reduce_amt = min(self.shield, amount)
        amount_after = max(0, amount - self.shield)
        self.shield = 0  # shield consumed after one hit
        self.hp -= amount_after
        if self.hp <= 0:
            self.hp = 0
            self.alive = False

    def heal(self, amount):
        if not self.alive: return
        self.hp = min(self.max_hp, self.hp + amount)

    def reset(self):
        self.hp = self.max_hp
        self.alive = True
        self.shield = 0

# set up two players each with 3 units (positions left/right)
def create_default_setup():
    p1_units = []
    p2_units = []
    # Player1 positions (left column)
    left_x = 200
    left_y_start = 140
    spacing = 150
    # Attacker, Healer, Shielder (you can change stats)
    p1_units.append(Unit(left_x, left_y_start + 0*spacing, 1, "Attacker", max_hp=60, strength=14))
    p1_units.append(Unit(left_x, left_y_start + 1*spacing, 1, "Healer",   max_hp=45, strength=6))
    p1_units.append(Unit(left_x, left_y_start + 2*spacing, 1, "Shielder", max_hp=80, strength=8))
    # Player2 positions (right column)
    right_x = SCREEN_W - 200
    right_y_start = 140
    p2_units.append(Unit(right_x, right_y_start + 0*spacing, 2, "Attacker", max_hp=60, strength=14))
    p2_units.append(Unit(right_x, right_y_start + 1*spacing, 2, "Healer",   max_hp=45, strength=6))
    p2_units.append(Unit(right_x, right_y_start + 2*spacing, 2, "Shielder", max_hp=80, strength=8))
    return p1_units, p2_units

p1_units, p2_units = create_default_setup()

# Buttons & state
attack_btn = SimpleButton(380, SCREEN_H - BOTTOM_PANEL + 20, 100, 40, "Attack")
heal_btn   = SimpleButton(500, SCREEN_H - BOTTOM_PANEL + 20, 100, 40, "Heal")
shield_btn = SimpleButton(620, SCREEN_H - BOTTOM_PANEL + 20, 140, 40, "Shield")
endturn_btn = SimpleButton(780, SCREEN_H - BOTTOM_PANEL + 20, 120, 40, "End Turn")
restart_btn = SimpleButton(20, SCREEN_H - BOTTOM_PANEL + 20, 120, 40, "Restart")

current_player = 1  # 1 or 2
selected_unit = None  # Unit object chosen to act
action_chosen = None  # 'attack','heal','shield' or None
mouse_down = False

def draw_bottom_panel():
    # panel bg
    pygame.draw.rect(screen, (30,30,30), (0, SCREEN_H - BOTTOM_PANEL, SCREEN_W, BOTTOM_PANEL))
    # info
    info = f"Player {current_player} turn. Select your unit -> choose action -> select target (if needed)."
    txt = FONT.render(info, True, WHITE)
    screen.blit(txt, (20, SCREEN_H - BOTTOM_PANEL + 70))
    # draw action buttons only when a unit of current player is selected
    if selected_unit and selected_unit.player == current_player and selected_unit.alive:
        attack_btn.draw(screen)
        heal_btn.draw(screen)
        shield_btn.draw(screen)
        endturn_btn.draw(screen)
    # always draw restart
    restart_btn.draw(screen)

def get_all_units():
    return p1_units + p2_units

def unit_at_pos(pos):
    for u in get_all_units():
        if u.rect.collidepoint(pos) and u.alive:
            return u
    return None

def next_player():
    global current_player, selected_unit, action_chosen
    current_player = 1 if current_player == 2 else 2
    selected_unit = None
    action_chosen = None
    # remove expired shields? Shield consumed on first hit; nothing automatic here

def check_victory():
    alive_p1 = any(u.alive for u in p1_units)
    alive_p2 = any(u.alive for u in p2_units)
    if not alive_p1:
        return 2
    if not alive_p2:
        return 1
    return None

def reset_game():
    global p1_units, p2_units, current_player, selected_unit, action_chosen
    p1_units, p2_units = create_default_setup()
    current_player = 1
    selected_unit = None
    action_chosen = None

# Simple damage text pool
floating_texts = []
class FloatText:
    def __init__(self, x,y,text,color):
        self.x=x; self.y=y; self.text=text; self.color=color; self.timer=0
    def update(self):
        self.y -= 0.8
        self.timer += 1
    def draw(self,surf):
        surf.blit(FONT.render(self.text, True, self.color), (self.x, self.y))

# Game loop
running = True
winner = None
while running:
    clock.tick(FPS)
    mouse_pos = pygame.mouse.get_pos()
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running=False
        elif event.type == pygame.MOUSEBUTTONDOWN:
            mouse_down = True
        elif event.type == pygame.MOUSEBUTTONUP:
            mouse_down = False

        if event.type == pygame.MOUSEBUTTONUP:
            # clicks handled on mouse up to avoid multiple triggers
            pos = pygame.mouse.get_pos()

            # restart
            if restart_btn.clicked(pos, True):
                reset_game()
                winner = None
                continue

            # if game over, ignore other clicks
            if winner:
                continue

            # select unit (only if clicking own units)
            clicked_unit = unit_at_pos(pos)
            if clicked_unit:
                # selecting unit of current player
                if clicked_unit.player == current_player and clicked_unit.alive:
                    selected_unit = clicked_unit
                    action_chosen = None
                    # selection made; next click choose action
                    continue
                else:
                    # if we clicked enemy or other player's unit and an action is chosen, process it
                    if selected_unit and action_chosen:
                        # ensure selected_unit belongs to current player
                        if selected_unit.player != current_player or not selected_unit.alive:
                            # invalid; ignore
                            continue
                        # attack action -> target must be enemy
                        if action_chosen == 'attack' and clicked_unit.player != current_player and clicked_unit.alive:
                            dmg = selected_unit.strength + random.randint(-3,3)
                            clicked_unit.take_damage(dmg)
                            floating_texts.append(FloatText(clicked_unit.rect.centerx, clicked_unit.rect.y, f"-{dmg}", RED))
                            # after performing action, end turn
                            action_chosen = None
                            selected_unit = None
                            next_player()
                            winner = check_victory()
                            continue
                        # heal action -> target must be ally
                        if action_chosen == 'heal' and clicked_unit.player == current_player and clicked_unit.alive:
                            # healer heals more, attacker minimal heal, shielder moderate
                            heal_amount = 0
                            if selected_unit.role == "Healer":
                                heal_amount = 20
                            else:
                                heal_amount = 8
                            clicked_unit.heal(heal_amount)
                            floating_texts.append(FloatText(clicked_unit.rect.centerx, clicked_unit.rect.y, f"+{heal_amount}", GREEN))
                            action_chosen = None
                            selected_unit = None
                            next_player()
                            winner = check_victory()
                            continue
                        # other combos ignored
                    # else ignore click on enemy if no action chosen
                    continue

            # if clicked empty space, check action buttons
            if selected_unit and selected_unit.player == current_player and selected_unit.alive:
                # Attack btn
                if attack_btn.clicked(pos, True):
                    action_chosen = 'attack'
                    continue
                if heal_btn.clicked(pos, True):
                    action_chosen = 'heal'
                    continue
                if shield_btn.clicked(pos, True):
                    # apply shield to self (flat value depending on role)
                    if selected_unit.role == "Shielder":
                        sh_val = 20
                    else:
                        sh_val = 10
                    selected_unit.shield = sh_val
                    floating_texts.append(FloatText(selected_unit.rect.centerx, selected_unit.rect.y - 10, f"Shield {sh_val}", YELLOW))
                    # action done -> end turn
                    selected_unit = None
                    action_chosen = None
                    next_player()
                    winner = check_victory()
                    continue
                if endturn_btn.clicked(pos, True):
                    # allow player to pass turn
                    selected_unit = None
                    action_chosen = None
                    next_player()
                    continue

    # draw
    screen.fill((16,16,16))
    # battlefield separation line
    pygame.draw.line(screen, (60,60,60), (SCREEN_W//2, 80), (SCREEN_W//2, SCREEN_H - BOTTOM_PANEL - 20), 2)

    # draw units
    for u in get_all_units():
        sel = (u is selected_unit)
        u.draw(screen, selected=sel)

    # draw floating texts
    for ft in floating_texts[:]:
        ft.update()
        ft.draw(screen)
        if ft.timer > 60:
            floating_texts.remove(ft)

    # bottom panel & UI
    draw_bottom_panel()

    # show selected + action info
    if selected_unit:
        s = f"Selected: P{selected_unit.player} {selected_unit.role}"
        screen.blit(FONT.render(s, True, WHITE), (20, SCREEN_H - BOTTOM_PANEL + 20))
    if action_chosen:
        screen.blit(FONT.render(f"ACTION: {action_chosen.upper()} - click target", True, WHITE), (240, SCREEN_H - BOTTOM_PANEL + 20))

    # display winner
    if not winner:
        w = check_victory()
        if w:
            winner = w
    if winner:
        screen.blit(FONT.render(f"Player {winner} WINS! (Restart to play again)", True, WHITE), (380, SCREEN_H - BOTTOM_PANEL + 70))

    pygame.display.update()

pygame.quit()
