from kivy.app import App
from kivy.uix.widget import Widget
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.boxlayout import BoxLayout
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle, Ellipse, RoundedRectangle, Line
from kivy.metrics import dp
from kivy.storage.jsonstore import JsonStore
from random import randint, choice
from math import sin

Window.size = (960, 540)
Window.clearcolor = (0.45, 0.78, 0.98, 1)

class RunnerGame(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.store = JsonStore("eagle_run_save.json")
        self.best = self.store.get("record")["score"] if self.store.exists("record") else 0
        self.state = "menu"
        self.score = 0
        self.speed = dp(360)
        self.player_y = 0
        self.vy = 0
        self.gravity = -dp(1900)
        self.obstacles = []
        self.coins = []
        self.spawn_timer = 0
        self.coin_timer = 0
        self.elapsed = 0

        with self.canvas:
            # Sky
            Color(0.42, 0.76, 0.98, 1)
            self.sky = Rectangle(pos=self.pos, size=self.size)
            # Sun
            Color(1, 0.88, 0.25, 1)
            self.sun = Ellipse(size=(dp(76), dp(76)))
            # Distant hills
            Color(0.48, 0.79, 0.53, 1)
            self.hill1 = Ellipse()
            Color(0.35, 0.70, 0.43, 1)
            self.hill2 = Ellipse()
            # Ground
            Color(0.25, 0.67, 0.30, 1)
            self.ground = Rectangle()
            Color(0.55, 0.36, 0.19, 1)
            self.dirt = Rectangle()
            # Grass line
            Color(0.15, 0.48, 0.20, 1)
            self.grass = Line(points=[0, 0, 100, 0], width=dp(3))
            # Player shadow
            Color(0.12, 0.35, 0.18, 0.25)
            self.shadow = Ellipse(size=(dp(54), dp(13)))
            # Character body
            Color(1.0, 0.58, 0.12, 1)
            self.body = RoundedRectangle(radius=[dp(14)], size=(dp(42), dp(50)))
            # Face
            Color(1, 0.88, 0.70, 1)
            self.face = Ellipse(size=(dp(31), dp(29)))
            Color(0.12, 0.15, 0.20, 1)
            self.eye = Ellipse(size=(dp(5), dp(6)))
            # Shoes
            Color(0.12, 0.20, 0.55, 1)
            self.shoe = RoundedRectangle(radius=[dp(5)], size=(dp(24), dp(10)))

        self.hud = Label(text="", font_size="22sp", bold=True,
                         color=(0.10, 0.18, 0.25, 1),
                         size_hint=(None, None), size=(dp(240), dp(45)),
                         pos=(dp(12), dp(470)))
        self.add_widget(self.hud)

        self.title = Label(text="EAGLE RUN", font_size="48sp", bold=True,
                           color=(0.10, 0.25, 0.40, 1),
                           size_hint=(1, None), height=dp(70),
                           pos_hint={"center_x": .5, "center_y": .68})
        self.add_widget(self.title)

        self.info = Label(text="Tap PLAY to run!\nTap the screen or press SPACE to jump",
                          font_size="20sp", color=(0.10, 0.22, 0.30, 1),
                          halign="center", valign="middle",
                          size_hint=(1, None), height=dp(85),
                          pos_hint={"center_x": .5, "center_y": .49})
        self.add_widget(self.info)

        controls = BoxLayout(size_hint=(None, None), size=(dp(270), dp(52)),
                             spacing=dp(12), pos_hint={"center_x": .5, "center_y": .30})
        self.play_btn = Button(text="PLAY", bold=True, font_size="20sp",
                               background_normal="", background_color=(0.12, 0.68, 0.32, 1))
        self.play_btn.bind(on_release=lambda *_: self.start())
        self.pause_btn = Button(text="PAUSE", bold=True, font_size="18sp",
                                background_normal="", background_color=(0.15, 0.42, 0.75, 1))
        self.pause_btn.bind(on_release=lambda *_: self.toggle_pause())
        controls.add_widget(self.play_btn)
        controls.add_widget(self.pause_btn)
        self.add_widget(controls)
        self.controls = controls

        self.bind(size=self.layout_scene, pos=self.layout_scene)
        Clock.schedule_interval(self.update, 1 / 60)
        self.layout_scene()

    def layout_scene(self, *args):
        w, h = self.size
        self.sky.pos = self.pos
        self.sky.size = self.size
        self.sun.pos = (w * .82, h * .72)
        self.hill1.pos = (-w*.12, h*.18)
        self.hill1.size = (w*.58, h*.48)
        self.hill2.pos = (w*.43, h*.15)
        self.hill2.size = (w*.65, h*.43)
        self.ground.pos = (0, 0)
        self.ground.size = (w, h*.19)
        self.dirt.pos = (0, 0)
        self.dirt.size = (w, h*.055)
        self.grass.points = [0, h*.19, w, h*.19]
        self.place_player()

    def floor_y(self):
        return self.height * .19

    def place_player(self):
        x = self.width * .15
        y = self.floor_y() + self.player_y
        self.shadow.pos = (x-dp(5), self.floor_y()-dp(5))
        self.body.pos = (x, y)
        self.face.pos = (x+dp(7), y+dp(24))
        self.eye.pos = (x+dp(27), y+dp(39))
        self.shoe.pos = (x+dp(17), y-dp(3))

    def clear_items(self):
        for item in self.obstacles + self.coins:
            self.canvas.remove(item["shape"])
        self.obstacles.clear()
        self.coins.clear()

    def start(self):
        self.clear_items()
        self.score = 0
        self.speed = dp(360)
        self.player_y = 0
        self.vy = 0
        self.spawn_timer = .7
        self.coin_timer = 1.4
        self.elapsed = 0
        self.state = "running"
        self.title.opacity = 0
        self.info.opacity = 0
        self.play_btn.text = "RESTART"
        self.hud.text = "SCORE: 0     BEST: " + str(self.best)
        self.place_player()

    def jump(self):
        if self.state == "running" and self.player_y <= 1:
            self.vy = dp(790)

    def toggle_pause(self):
        if self.state == "running":
            self.state = "paused"
            self.title.text = "PAUSED"
            self.title.opacity = 1
            self.info.text = "Press PLAY to continue"
            self.info.opacity = 1
            self.play_btn.text = "RESUME"
        elif self.state == "paused":
            self.state = "running"
            self.title.opacity = 0
            self.info.opacity = 0
            self.play_btn.text = "RESTART"

    def game_over(self):
        self.state = "over"
        value = int(self.score)
        if value > self.best:
            self.best = value
            self.store.put("record", score=self.best)
        self.title.text = "GAME OVER"
        self.title.opacity = 1
        self.info.text = f"Score: {value}     Best: {self.best}\nTap PLAY to try again"
        self.info.opacity = 1
        self.play_btn.text = "PLAY AGAIN"

    def spawn_obstacle(self):
        x = self.width + dp(20)
        height = dp(randint(35, 68))
        width = dp(randint(25, 38))
        with self.canvas:
            Color(0.88, 0.20, 0.20, 1)
            shape = RoundedRectangle(pos=(x, self.floor_y()), size=(width, height),
                                     radius=[dp(7)])
            Color(1, .55, .35, 1)
            # small decorative highlight
            Ellipse(pos=(x+dp(5), self.floor_y()+height-dp(15)),
                    size=(dp(7), dp(7)))
        self.obstacles.append({"shape": shape, "w": width, "h": height})

    def spawn_coin(self):
        x = self.width + dp(20)
        y = self.floor_y() + dp(randint(75, 150))
        with self.canvas:
            Color(1, .82, .08, 1)
            shape = Ellipse(pos=(x, y), size=(dp(23), dp(23)))
            Color(1, .96, .55, 1)
            Ellipse(pos=(x+dp(6), y+dp(6)), size=(dp(11), dp(11)))
        self.coins.append({"shape": shape, "y": y})

    def update(self, dt):
        if self.state != "running":
            return
        dt = min(dt, .04)
        self.elapsed += dt
        self.score += dt * 12
        self.speed += dt * dp(7)
        self.vy += self.gravity * dt
        self.player_y += self.vy * dt
        if self.player_y < 0:
            self.player_y = 0
            self.vy = 0
        self.place_player()

        self.spawn_timer -= dt
        if self.spawn_timer <= 0:
            self.spawn_obstacle()
            self.spawn_timer = max(.72, 1.45 - self.elapsed * .008) + randint(0, 45)/100

        self.coin_timer -= dt
        if self.coin_timer <= 0:
            self.spawn_coin()
            self.coin_timer = randint(18, 30)/10

        px = self.width * .15
        py = self.floor_y() + self.player_y
        pw, ph = dp(42), dp(50)

        for item in self.obstacles[:]:
            shape = item["shape"]
            shape.pos = (shape.pos[0] - self.speed*dt, shape.pos[1])
            ox, oy = shape.pos
            if px+dp(8) < ox+item["w"] and px+pw-dp(5) > ox and py+dp(5) < oy+item["h"] and py+ph > oy:
                self.game_over()
                return
            if ox < -dp(60):
                self.canvas.remove(shape)
                self.obstacles.remove(item)

        for item in self.coins[:]:
            shape = item["shape"]
            shape.pos = (shape.pos[0] - self.speed*dt, shape.pos[1])
            cx, cy = shape.pos
            if abs((px+pw/2)-(cx+dp(11))) < dp(30) and abs((py+ph/2)-(cy+dp(11))) < dp(38):
                self.score += 25
                self.canvas.remove(shape)
                self.coins.remove(item)
            elif cx < -dp(40):
                self.canvas.remove(shape)
                self.coins.remove(item)

        self.hud.text = f"SCORE: {int(self.score)}     BEST: {self.best}"

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos):
            if self.state == "running":
                self.jump()
                return True
        return super().on_touch_down(touch)

    def on_key_down(self, window, key, *args):
        if key == 32:
            self.jump()
            return True
        return False

class EagleRunApp(App):
    def build(self):
        self.title = "EAGLE RUN"
        game = RunnerGame()
        Window.bind(on_key_down=game.on_key_down)
        return game

    def on_start(self):
        Window.bind(on_keyboard=self.keyboard)

    def keyboard(self, window, key, *args):
        if key == 32:
            self.root.jump()
            return True
        return False

if __name__ == "__main__":
    EagleRunApp().run()
