import pygame as pg
import math
import random

WIDTH, HEIGHT = 2000, 1000
GRAVITY = 0.3
FPS = 60


class Canvas:
    def __init__(self, *objects):
        self.objects = list(objects)
        self.projectiles = []

    def detect_collision(self, obj):
        for other in self.objects:
            if obj != other and obj.rect.colliderect(other.rect):
                return True, other
        return False

    def add_projectile(self, projectile):
        self.projectiles.append(projectile)

    def draw(self, screen):
        for obj in self.objects:
            obj.draw(screen)

        for projectile in self.projectiles[:]:
            projectile.update()

            for obj in self.objects:
                if obj.rect.collidepoint(projectile.pos):
                    if isinstance(obj, Tank):
                        obj.hit()
                    self.projectiles.remove(projectile)
                    break

            projectile.draw(screen)


class Obstacle:
    def __init__(self, image_path, x, y):
        self.image = pg.transform.scale_by(
            pg.image.load(image_path).convert_alpha(), 0.25
        )
        self.rect = self.image.get_rect(midbottom=(x, y))

    def draw(self, screen):
        screen.blit(self.image, self.rect)


class Projectile:
    def __init__(self, x, y, angle, power=20):
        self.pos = pg.math.Vector2(x, y)

        radians = math.radians(angle)
        self.velocity = pg.math.Vector2(
            power * math.cos(radians),
            -power * math.sin(radians),
        )

        self.radius = 5

    def update(self):
        self.velocity.y += GRAVITY
        self.pos += self.velocity

    def draw(self, screen):
        pg.draw.circle(
            screen,
            (255, 0, 0),
            (int(self.pos.x), int(self.pos.y)),
            self.radius,
        )


class Tank:
    def __init__(self, x, y, body_image_path, canon_image_path, player_name="1"):
        self.body_image = pg.transform.scale_by(
            pg.image.load(body_image_path).convert_alpha(), 0.5
        )
        self.rect = self.body_image.get_rect(midbottom=(x, y))

        self.canon_image = pg.transform.scale_by(
            pg.image.load(canon_image_path).convert_alpha(), 0.5
        )

        self.player_name = player_name

        if player_name == "2":
            self.body_image = pg.transform.flip(self.body_image, True, False)

        self.canon_angle = 0
        self.health = 3
        self.power = 5
        self.ammo = 5
        self.cooldown_time = 0

    def move(self, dx, canvas):
        self.rect.x += dx

        if self.rect.left < 0:
            self.rect.left = 0
        if self.rect.right > WIDTH:
            self.rect.right = WIDTH

        if canvas.detect_collision(self):
            self.rect.x -= dx

    def rotate_canon_left(self):
        self.canon_angle = min(90, self.canon_angle + 1)

    def rotate_canon_right(self):
        self.canon_angle = max(0, self.canon_angle - 1)

    def fire(self, time, canvas):
        if self.ammo == 0:
            return

        y_offset = self.canon_image.get_rect().centery
        angle = self.canon_angle

        x = self.rect.right if self.player_name != "2" else self.rect.left

        if self.player_name == "2":
            angle = 180 - angle

        projectile = Projectile(x, self.rect.centery - y_offset, angle)
        canvas.add_projectile(projectile)

        self.ammo -= 1

        if self.ammo == 0:
            self.cooldown_time = time + 3600

    def reload(self, time):
        if self.cooldown_time <= time and self.ammo == 0:
            self.ammo = 5

    def hit(self):
        self.health -= 1

    def draw(self, screen):
        screen.blit(self.body_image, self.rect)

        offset = self.canon_image.get_rect().centery
        pivot = pg.math.Vector2(self.rect.centerx, self.rect.top - offset)

        rotated_image = pg.transform.rotate(
            self.canon_image, self.canon_angle
        )

        if self.player_name == "2":
            rotated_image = pg.transform.flip(rotated_image, True, False)

        rotated_rect = rotated_image.get_rect(center=pivot)
        screen.blit(rotated_image, rotated_rect)


class IconBar:
    def __init__(self, x, y, image_path, scale_factor):
        self.pos = pg.math.Vector2(x, y)
        self.image = pg.transform.scale_by(
            pg.image.load(image_path).convert_alpha(),
            scale_factor,
        )

    def draw(self, amount, screen):
        if amount == 1:
            screen.blit(
                self.image,
                self.pos + pg.Vector2(random.randint(-3, 3), 0),
            )
        else:
            for i in range(amount):
                screen.blit(
                    self.image,
                    self.pos + i * pg.math.Vector2(20, 0),
                )


class Game:
    def __init__(self):
        pg.init()

        self.window = pg.display.set_mode((WIDTH, HEIGHT))
        pg.display.set_caption("2D Tank Game")

        self.clock = pg.time.Clock()
        self.running = True

        self.tank1 = Tank(
            WIDTH * 0.25,
            HEIGHT,
            "assets/tank_body.png",
            "assets/tank_top.png",
            "1",
        )

        self.tank2 = Tank(
            WIDTH * 0.75,
            HEIGHT,
            "assets/tank_body.png",
            "assets/tank_top.png",
            "2",
        )

        self.pipe = Obstacle(
            "assets/pipe.png",
            WIDTH // 2,
            HEIGHT,
        )

        self.canvas = Canvas(self.tank1, self.tank2, self.pipe)

        self.health1 = IconBar(
            WIDTH // 20,
            200,
            "assets/minecraft-heart-icon.png",
            0.02,
        )

        self.health2 = IconBar(
            18 * WIDTH // 20,
            200,
            "assets/minecraft-heart-icon.png",
            0.02,
        )

        self.ammo1 = IconBar(
            WIDTH // 20 - 10,
            150,
            "assets/bullet.png",
            0.1,
        )

        self.ammo2 = IconBar(
            18 * WIDTH // 20 - 10,
            150,
            "assets/bullet.png",
            0.1,
        )

    def run(self):
        while self.running:
            self.clock.tick(FPS)
            self.handle_events()
            self.update()
            self.draw()

        pg.quit()

    def handle_events(self):
        for event in pg.event.get():
            if event.type == pg.QUIT:
                self.running = False

            if event.type == pg.KEYDOWN:
                if event.key == pg.K_SPACE:
                    self.tank1.fire(pg.time.get_ticks(), self.canvas)

                if event.key == pg.K_RETURN:
                    self.tank2.fire(pg.time.get_ticks(), self.canvas)

    def update(self):
        keys = pg.key.get_pressed()

        if keys[pg.K_a]:
            self.tank1.move(-2, self.canvas)
        if keys[pg.K_d]:
            self.tank1.move(2, self.canvas)

        if keys[pg.K_j]:
            self.tank2.move(-2, self.canvas)
        if keys[pg.K_l]:
            self.tank2.move(2, self.canvas)

        if keys[pg.K_w]:
            self.tank1.rotate_canon_left()
        if keys[pg.K_s]:
            self.tank1.rotate_canon_right()

        if keys[pg.K_k]:
            self.tank2.rotate_canon_right()
        if keys[pg.K_i]:
            self.tank2.rotate_canon_left()

        self.tank1.reload(pg.time.get_ticks())
        self.tank2.reload(pg.time.get_ticks())

    def draw(self):
        self.window.fill((30, 30, 30))

        self.canvas.draw(self.window)

        self.health1.draw(self.tank1.health, self.window)
        self.health2.draw(self.tank2.health, self.window)

        self.ammo1.draw(self.tank1.ammo, self.window)
        self.ammo2.draw(self.tank2.ammo, self.window)

        pg.display.flip()


def main():
    game = Game()
    game.run()


if __name__ == "__main__":
    main()