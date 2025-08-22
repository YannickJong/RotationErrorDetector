import pygame


class Player:
    def __init__(self, letter, color, start_zone, is_libero=False, radius=30):
        self.letter = letter
        self.color = color
        self.zone = start_zone   # current zone index (0–5)
        self.is_libero = is_libero
        self.radius = radius
        self.click = False
        self.x, self.y = 0, 0
        self.rect = pygame.Rect(0, 0, 2*self.radius, 2*self.radius)

    def snap_to_zone(self, screen, zones):
        """Move player to the center of its assigned zone."""
        w, h = screen.get_size()
        zx, zy = zones[self.zone]
        self.x, self.y = zx * w, zy * h
        self.rect.topleft = (self.x - self.radius, self.y - self.radius)

    def handle_event(self, event):
        """Mouse interaction for dragging."""
        if event.type == pygame.MOUSEBUTTONDOWN and self.rect.collidepoint(event.pos):
            self.click = True
        elif event.type == pygame.MOUSEBUTTONUP:
            self.click = False
        elif event.type == pygame.MOUSEMOTION and self.click:
            self.x, self.y = event.pos
            self.rect.topleft = (self.x - self.radius, self.y - self.radius)

    def draw(self, screen):
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), self.radius)
        font = pygame.font.Font(None, 36)
        text = font.render(self.letter, True, (255, 255, 255))
        text_rect = text.get_rect(center=(self.x, self.y))
        screen.blit(text, text_rect)


class Team:
    def __init__(self, screen):
        # Zones: 0=Zone1 (back right), 1=Zone2 (front right), … clockwise
        self.zones = [(2/3, 2/3), (2/3, 1/4), (1/2, 1/4),
                      (1/3, 1/4), (1/3, 2/3), (1/2, 2/3)]

        self.players = [
            Player("S", "orange", 0),
            Player("OH1", "green", 1),
            Player("MB2", "red", 2),
            Player("OP", "blue", 3),
            Player("OH2", "green", 4),
            Player("MB1", "red", 5),
            Player("L", "yellow", 0, is_libero=True),
        ]

        self.rotation = 1
        self.screen = screen
        self.snap_all_to_zones()

    def snap_all_to_zones(self):
        """Place all players at their zone positions."""
        for p in self.players:
            p.snap_to_zone(self.screen, self.zones)

    def draw(self, screen):
        active = self.get_active_players()
        for p in active:
            p.draw(screen)

        faults = self.check_rotation()

        # draw red lines for each fault
        for p, q in faults:
            pygame.draw.line(screen, (255, 0, 0), (p.x, p.y), (q.x, q.y), 4)

        # indicator
        color = (0, 200, 0) if not faults else (200, 0, 0)
        w, h = screen.get_size()
        pygame.draw.rect(screen, color, (w - 60, h - 60, 40, 40))

        font = pygame.font.Font(None, 36)
        text = font.render(f"Rotation {self.rotation}", True, (255, 255, 255))
        screen.blit(text, (20, h - 50))

    def handle_event(self, event):
        for p in self.players:  # use all players, so libero keeps state
            p.handle_event(event)

    def get_active_players(self):
        """Return 6 players on court (substitute libero if needed)."""
        active = [p for p in self.players if not p.is_libero]
        libero = next(pl for pl in self.players if pl.is_libero)

        def is_back_row(zone):
            return zone in (0, 5, 4)  # zones 1, 6, 5

        # Libero replaces MB2 in rotations 4 & 3
        if self.rotation in (3, 4):
            for i, p in enumerate(active):
                if p.letter == "MB2" and is_back_row(p.zone):
                    libero.zone = p.zone
                    libero.x, libero.y = p.x, p.y
                    libero.rect.topleft = (libero.x - libero.radius,
                                           libero.y - libero.radius)
                    active[i] = libero

        # Libero replaces MB1 in rotations 1 & 6
        elif self.rotation in (1, 6):
            for i, p in enumerate(active):
                if p.letter == "MB1" and is_back_row(p.zone):
                    libero.zone = p.zone
                    libero.x, libero.y = p.x, p.y
                    libero.rect.topleft = (libero.x - libero.radius,
                                           libero.y - libero.radius)
                    active[i] = libero

        return active

    def rotate(self):
        """Shift all players one zone clockwise."""
        for p in self.players:
            p.zone = (p.zone - 1) % 6
        self.rotation = ((self.rotation - 2) % 6) + 1
        print(f"Rotation changed to {self.rotation}")
        self.snap_all_to_zones()

    def check_rotation(self):
        active = self.get_active_players()
        pos_by_zone = {p.zone: p for p in active}
        faults = []

        constraints = {
            0: [("x>", 5), ("y>", 1)],
            1: [("x>", 2), ("y<", 0)],
            2: [("x<", 1), ("x>", 3)],
            3: [("x<", 2), ("y<", 4)],
            4: [("x<", 5), ("y>", 3)],
            5: [("x>", 4), ("x<", 0), ("y>", 2)],
        }

        for zone, checks in constraints.items():
            if zone not in pos_by_zone:
                continue
            p = pos_by_zone[zone]
            for cond, other_zone in checks:
                if other_zone not in pos_by_zone:
                    continue
                q = pos_by_zone[other_zone]

                if cond == "x>" and not (p.x > q.x):
                    faults.append((p, q))
                if cond == "x<" and not (p.x < q.x):
                    faults.append((p, q))
                if cond == "y>" and not (p.y > q.y):
                    faults.append((p, q))
                if cond == "y<" and not (p.y < q.y):
                    faults.append((p, q))

        return faults


# Pygame setup
pygame.display.set_caption('Rotation Checker')
Icon = pygame.image.load("SKC-logo.png")
pygame.display.set_icon(Icon)
pygame.init()
screen = pygame.display.set_mode((1020, 683))
clock = pygame.time.Clock()
bg = pygame.image.load("court.PNG")

team = Team(screen)
running = True

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_r:  # press "R" to rotate
                team.rotate()
        team.handle_event(event)

    screen.blit(bg, (0, 0))
    team.draw(screen)
    pygame.display.flip()
    clock.tick(60)

pygame.quit()
