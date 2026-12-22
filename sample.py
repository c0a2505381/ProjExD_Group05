import os
import random
import sys

import pygame as pg

import sound_manager

# このファイルがあるフォルダを基準に画像や音を読み込む
os.chdir(os.path.dirname(os.path.abspath(__file__)))

WIDTH = 960
HEIGHT = 640
NUM_STAGES = 5  # メンバー5人分の成長イベント数
TIME_LIMIT_SEC = 60  # 育成の制限時間（秒）
BOSS_NAME = "ラスボス"
BOSS_MP = 60  # ボスのMP（最終バランス調整で変更）

# MPごとの進化ライン（あとで数字を変えるだけで調整できる）
MP_NORMAL = 20
MP_MUSCLE = 40
MP_COMPUTER = 60

# キャラクター画像（4種類のこうかとんは背景透過済みPNG）
CHAR_IMAGE_PATHS = {
    "赤ちゃんこうかとん": "picture/赤ちゃんこうかとん.png",
    "通常こうかとん": "picture/通常こうかとん.png",
    "ムキムキこうかとん": "picture/ムキムキこうかとん.png",
    "コンピュータこうかとん": "picture/コンピュータこうかとん.png",
}
BOSS_IMAGE_PATH = "picture/ボス１.jpg"

# 背景画像のパス（拡張子の違いに注意：リザルト背景のみ .jpeg）
BG_IMAGE_PATHS = {
    "start": "picture/スタート背景.jpg",
    "event": None,  # イベント背景を追加する場合はここにパスを指定
    "boss": "picture/ボス戦背景.jpg",
    "result": "picture/リザルト背景.jpeg",
}

# ==========================================
# 3択イベント設定（他のメンバーの内容に合わせてここを編集するだけ）
# 3択のうち1つが正解（MPプラス）、残り2つは失敗（MPマイナス）
# ==========================================
EVENTS = {
    1: {
        "title": "EVENT 1：トイレそうじ",
        "question": "トイレにうんちがある！どう片づける？",
        "choices": [
            "トイレットペーパーで流す",
            "素手でひろって投げる",
            "見なかったことにする",
        ],
        "correct": 0,  # 正解の番号（0, 1, 2 のいずれか）
        "random_correct": False,
        "mp_win": 15,
        "mp_lose": -5,
        "msg_win": "ピカピカになった！ MP +15",
        "msg_lose": "失敗した… MP -5",
    },
    2: {
        "title": "EVENT 2：運ゲーくじ引き",
        "question": "運命の3択くじ！どれを引く？",
        "choices": [
            "左のくじを引く",
            "真ん中のくじを引く",
            "右のくじを引く",
        ],
        "correct": 0,  # random_correct=True のため毎回ランダムになる
        "random_correct": True,
        "mp_win": 20,
        "mp_lose": -5,
        "msg_win": "大当たり！！ MP +20",
        "msg_lose": "ハズレ… MP -5",
    },
    3: {
        "title": "EVENT 3：（未定）",
        "question": "仮イベント！どれを選ぶ？",
        "choices": [
            "選択肢 A（仮・正解）",
            "選択肢 B（仮・失敗）",
            "選択肢 C（仮・失敗）",
        ],
        "correct": 0,
        "random_correct": False,
        "mp_win": 15,
        "mp_lose": -5,
        "msg_win": "正解！ MP +15",
        "msg_lose": "失敗… MP -5",
    },
    4: {
        "title": "EVENT 4：ご飯タイム",
        "question": "どの食べ方でMPをためる？（仮3択）",
        "choices": [
            "よく噛んで大盛り完食",
            "丸飲みしてむせる",
            "ご飯を全部残す",
        ],
        "correct": 0,
        "random_correct": False,
        "mp_win": 15,
        "mp_lose": -5,
        "msg_win": "お腹いっぱい！ MP +15",
        "msg_lose": "失敗した… MP -5",
    },
    5: {
        "title": "EVENT 5：筋トレタイム",
        "question": "どの部位を重点的に鍛える？",
        "choices": [
            "大胸筋・背筋（BIG3）",
            "耳たぶだけ鍛える",
            "今日はサボって寝る",
        ],
        "correct": 0,
        "random_correct": False,
        "mp_win": 15,
        "mp_lose": -5,
        "msg_win": "いいパンプだ！ MP +15",
        "msg_lose": "全然効いてない… MP -5",
    },
}

# Supreme風のハイコントラスト配色
WHITE = (255, 255, 255)
BLACK = (12, 12, 14)
SUPREME_RED = (218, 41, 28)
DARK_RED = (165, 25, 18)
BLUE = (28, 130, 220)
GREEN = (25, 175, 105)
GOLD = (255, 210, 40)
DARK_PANEL = (24, 24, 30)


def draw_gradient_background(
    screen: pg.Surface,
    top: tuple[int, int, int],
    bottom: tuple[int, int, int],
) -> None:
    """背景画像がない画面用のシンプルなグラデーション背景。"""
    for y in range(HEIGHT):
        t = y / max(1, HEIGHT - 1)
        c = tuple(int(top[i] * (1 - t) + bottom[i] * t) for i in range(3))
        pg.draw.line(screen, c, (0, y), (WIDTH, y))


def draw_background(
    screen: pg.Surface,
    bg_images: dict[str, pg.Surface | None],
    scene: str,
    top: tuple[int, int, int],
    bottom: tuple[int, int, int],
) -> None:
    """背景画像が設定されていれば描画し、なければグラデーション背景を描画する。"""
    bg_img = bg_images.get(scene)
    if bg_img is not None:
        screen.blit(bg_img, (0, 0))
    else:
        draw_gradient_background(screen, top, bottom)


def draw_text(
    screen: pg.Surface,
    font: pg.font.Font,
    text: str,
    pos: tuple[int, int],
    color: tuple[int, int, int] = WHITE,
    center: bool = False,
    outline_color: tuple[int, int, int] = BLACK,
    outline_width: int = 3,
) -> None:
    """縁取り付きのくっきり見やすい文字を描画する。"""
    base_img = font.render(text, True, color)
    rect = base_img.get_rect(center=pos) if center else base_img.get_rect(topleft=pos)

    if outline_width > 0:
        outline_img = font.render(text, True, outline_color)
        for dx in range(-outline_width, outline_width + 1):
            for dy in range(-outline_width, outline_width + 1):
                if dx * dx + dy * dy <= outline_width * outline_width + 1:
                    screen.blit(outline_img, rect.move(dx, dy))

    screen.blit(base_img, rect)


def draw_box_label(
    screen: pg.Surface,
    font: pg.font.Font,
    text: str,
    center: tuple[int, int],
    bg_color: tuple[int, int, int] = SUPREME_RED,
    text_color: tuple[int, int, int] = WHITE,
    pad_x: int = 24,
    pad_y: int = 10,
) -> pg.Rect:
    """Supreme風のシャープなボックスロゴ風ラベルを描画する。"""
    txt_img = font.render(text, True, text_color)
    box = pg.Rect(0, 0, txt_img.get_width() + pad_x * 2, txt_img.get_height() + pad_y * 2)
    box.center = center

    pg.draw.rect(screen, BLACK, box.move(5, 5))
    pg.draw.rect(screen, bg_color, box)
    pg.draw.rect(screen, WHITE, box, 2)
    screen.blit(txt_img, txt_img.get_rect(center=box.center))
    return box


def draw_gauge(
    screen: pg.Surface,
    rect: tuple[int, int, int, int] | pg.Rect,
    value: float,
    maximum: float,
    color: tuple[int, int, int],
) -> None:
    """シャープで見やすいゲージを描画する。"""
    r = pg.Rect(rect)
    pg.draw.rect(screen, BLACK, r)
    fill = r.copy()
    fill.width = int(r.width * max(0.0, min(1.0, value / max(0.001, maximum))))
    if fill.width:
        pg.draw.rect(screen, color, fill)
    pg.draw.rect(screen, WHITE, r, 2)


def load_font(size: int, bold: bool = True) -> pg.font.Font:
    """日本語フォントを読み込む関数。"""
    candidates = (
        ["C:/Windows/Fonts/meiryob.ttc", "C:/Windows/Fonts/meiryo.ttc"]
        if bold
        else ["C:/Windows/Fonts/meiryo.ttc", "C:/Windows/Fonts/meiryob.ttc"]
    )
    for font_path in candidates:
        if os.path.exists(font_path):
            return pg.font.Font(font_path, size)
    return pg.font.SysFont(None, size)


def load_image_scaled(
    path: str,
    target_height: int,
    use_alpha: bool = True,
) -> pg.Surface | None:
    """画像を読み込み、縦横比を保って指定の高さに滑らかに拡大・縮小する。"""
    if not os.path.exists(path):
        return None
    img = pg.image.load(path)
    if use_alpha:
        img = img.convert_alpha()
    else:
        img = img.convert()
    orig_w, orig_h = img.get_size()
    new_w = int(orig_w * target_height / orig_h)
    return pg.transform.smoothscale(img, (new_w, target_height))


def load_bg_image(path: str | None) -> pg.Surface | None:
    """背景画像を画面サイズに合わせて読み込む（未設定ならNone）。"""
    if not path or not os.path.exists(path):
        return None
    img = pg.image.load(path).convert()
    return pg.transform.smoothscale(img, (WIDTH, HEIGHT))


class Character:
    """育成するキャラクターのMPと成長画像・描画を管理するクラス。"""

    def __init__(self, char_images: dict[str, pg.Surface | None]) -> None:
        self.mp: int = 10
        self.event_count: int = 0
        self.images = char_images

    def add_mp(self, amount: int) -> None:
        """MPを増減させ、進化して姿が変わったら落ブルSEを鳴らす。"""
        old_growth = self.get_growth_name()
        self.mp += amount
        if self.mp < 0:
            self.mp = 0
        if amount > 0 and self.get_growth_name() != old_growth:
            sound_manager.play_se("ochiburu")

    def get_growth_name(self) -> str:
        """現在のMPに応じたキャラクターの名前を返す。"""
        if self.mp >= MP_COMPUTER:
            return "コンピュータこうかとん"
        if self.mp >= MP_MUSCLE:
            return "ムキムキこうかとん"
        if self.mp >= MP_NORMAL:
            return "通常こうかとん"
        return "赤ちゃんこうかとん"

    def draw(self, screen: pg.Surface, center: tuple[int, int]) -> None:
        """透過済みのキャラクター画像を枠や背景装飾なしでそのまま描画する。"""
        growth = self.get_growth_name()
        img = self.images.get(growth)
        if img is not None:
            img_rct = img.get_rect(center=center)
            screen.blit(img, img_rct)
        else:
            pg.draw.circle(screen, BLUE, center, 60)
            pg.draw.circle(screen, BLACK, center, 60, 3)


class Button:
    """Supreme風のシャープで押しやすいボタン。"""

    def __init__(
        self,
        rect: tuple[int, int, int, int],
        text: str,
        color: tuple[int, int, int],
    ) -> None:
        self.rct = pg.Rect(rect)
        self.text = text
        self.color = color

    def draw(self, screen: pg.Surface, font: pg.font.Font) -> None:
        """マウスオーバーで明るくなる立体ボタン。"""
        hovered = self.rct.collidepoint(pg.mouse.get_pos())
        r = self.rct
        base = tuple(min(255, c + (30 if hovered else 0)) for c in self.color)
        pg.draw.rect(screen, BLACK, r.move(6, 6))
        pg.draw.rect(screen, base, r)
        pg.draw.rect(screen, WHITE, r, 3)
        draw_text(screen, font, self.text, r.center, WHITE, center=True, outline_width=2)

    def is_clicked(self, pos: tuple[int, int]) -> bool:
        """指定座標がボタン内か判定する。"""
        return self.rct.collidepoint(pos)


def get_remaining_sec(start_ticks: int) -> int:
    """制限時間までの残り秒数を返す。"""
    elapsed_sec = (pg.time.get_ticks() - start_ticks) // 1000
    return max(0, TIME_LIMIT_SEC - elapsed_sec)


def draw_status(
    screen: pg.Surface,
    font_md: pg.font.Font,
    font_sm: pg.font.Font,
    char: Character,
    remaining_sec: int,
) -> None:
    """情報量を絞った、ひと目でわかる上部HUD。"""
    bar = pg.Rect(20, 16, WIDTH - 40, 82)
    pg.draw.rect(screen, BLACK, bar)
    pg.draw.rect(screen, WHITE, bar, 2)

    draw_text(screen, font_md, char.get_growth_name(), (42, 36), WHITE, outline_width=0)
    draw_text(screen, font_sm, f"MP {char.mp}/{BOSS_MP}", (435, 26), GOLD, outline_width=0)
    draw_gauge(screen, (435, 60, 210, 16), char.mp, BOSS_MP, GOLD)

    time_color = SUPREME_RED if remaining_sec <= 10 else WHITE
    draw_text(screen, font_md, f"残り {remaining_sec:02d}秒", (735, 36), time_color, outline_width=0)


def draw_boss_image(
    screen: pg.Surface,
    boss_img: pg.Surface | None,
    center: tuple[int, int],
) -> None:
    """ボス画像を描画する。"""
    frame_rct = pg.Rect(0, 0, 240, 240)
    frame_rct.center = center
    pg.draw.rect(screen, BLACK, frame_rct.move(6, 6))
    pg.draw.rect(screen, DARK_RED, frame_rct)
    pg.draw.rect(screen, WHITE, frame_rct, 3)

    if boss_img is not None:
        img_rct = boss_img.get_rect(center=center)
        screen.blit(boss_img, img_rct)
    else:
        pg.draw.rect(screen, SUPREME_RED, (center[0] - 75, center[1] - 75, 150, 150))


def run_choice_event(
    screen: pg.Surface,
    clock: pg.time.Clock,
    char: Character,
    bg_images: dict[str, pg.Surface | None],
    event_data: dict,
    start_ticks: int,
    font_lg: pg.font.Font,
    font_md: pg.font.Font,
    font_sm: pg.font.Font,
) -> bool:
    """
    3択イベント（正解1つ・失敗2つ）を実行する関数。
    選択後に結果を表示し、クリックまたはSPACEキーで次のイベントへ進む。
    """
    last_tick_sec = get_remaining_sec(start_ticks)
    sound_manager.play_bgm("event")

    correct_idx = (
        random.randint(0, 2)
        if event_data.get("random_correct", False)
        else event_data["correct"]
    )

    buttons = [
        Button((180, 390 + i * 74, 600, 60), text, DARK_PANEL)
        for i, text in enumerate(event_data["choices"])
    ]

    result_msg = None
    result_color = WHITE

    while True:
        remaining_sec = get_remaining_sec(start_ticks)
        if remaining_sec <= 0 and result_msg is None:
            return True
        if remaining_sec <= 10 and remaining_sec != last_tick_sec:
            sound_manager.play_se("tick")
            last_tick_sec = remaining_sec

        for event in pg.event.get():
            if event.type == pg.QUIT:
                return False

            if result_msg is None:
                if event.type == pg.MOUSEBUTTONDOWN:
                    for i, btn in enumerate(buttons):
                        if btn.is_clicked(event.pos):
                            if i == correct_idx:
                                char.add_mp(event_data["mp_win"])
                                sound_manager.play_se("radar_near")
                                result_msg = event_data["msg_win"]
                                result_color = GOLD
                            else:
                                char.add_mp(event_data["mp_lose"])
                                sound_manager.play_se("radar_far")
                                result_msg = event_data["msg_lose"]
                                result_color = SUPREME_RED
                            break
            else:
                if event.type == pg.MOUSEBUTTONDOWN or (
                    event.type == pg.KEYDOWN and event.key == pg.K_SPACE
                ):
                    return True

        draw_background(screen, bg_images, "event", (20, 26, 38), (10, 12, 18))
        draw_status(screen, font_md, font_sm, char, remaining_sec)

        draw_box_label(
            screen, font_md, event_data["title"], (WIDTH // 2, 132), SUPREME_RED, pad_x=20, pad_y=6
        )
        char.draw(screen, (WIDTH // 2, 245))

        if result_msg is None:
            draw_text(screen, font_md, event_data["question"], (WIDTH // 2, 355), WHITE, center=True)
            for btn in buttons:
                btn.draw(screen, font_sm)
        else:
            draw_box_label(
                screen,
                font_lg,
                result_msg,
                (WIDTH // 2, 435),
                BLACK,
                text_color=result_color,
                pad_x=30,
                pad_y=14,
            )
            draw_text(screen, font_md, "クリック / SPACE で次へ", (WIDTH // 2, 535), WHITE, center=True)

        pg.display.update()
        clock.tick(60)


def main() -> None:
    """ゲーム全体の進行を管理する（スタート → イベントループ → 強制ラスボス）。"""
    pg.display.set_caption("育成してラスボスを倒せ！")
    screen = pg.display.set_mode((WIDTH, HEIGHT))
    clock = pg.time.Clock()

    sound_manager.init_sounds()

    font_xl = load_font(46, bold=True)
    font_lg = load_font(36, bold=True)
    font_md = load_font(26, bold=True)
    font_sm = load_font(22, bold=True)

    # キャラクター画像（透過維持）とボス画像を読み込む
    char_images = {
        name: load_image_scaled(path, 260, use_alpha=True)
        for name, path in CHAR_IMAGE_PATHS.items()
    }
    boss_img = load_image_scaled(BOSS_IMAGE_PATH, 210, use_alpha=False)

    # 背景画像を読み込む
    bg_images = {
        scene: load_bg_image(path)
        for scene, path in BG_IMAGE_PATHS.items()
    }

    char = Character(char_images)
    start_ticks = 0
    state = "start"  # start / playing / boss / result
    result_text = ""

    btn_start = Button((345, 505, 270, 72), "スタート", SUPREME_RED)
    btn_fight = Button((345, 520, 270, 72), "たたかう！", SUPREME_RED)
    btn_retry = Button((345, 455, 270, 72), "もういちど", GREEN)

    while True:
        if state == "playing":
            if get_remaining_sec(start_ticks) <= 0:
                state = "boss"
                sound_manager.play_bgm("boss")
                sound_manager.play_se("sakibare")
                continue

            event_num = random.randint(1, NUM_STAGES)
            sound_manager.play_se("warp")

            # ▼ 他のメンバーが作ったイベントを差し込む場所 ▼
            # 例：
            # if event_num == 4:
            #     keep_running = event_4.run(screen, clock, char, start_ticks)
            # else:
            keep_running = run_choice_event(
                screen,
                clock,
                char,
                bg_images,
                EVENTS[event_num],
                start_ticks,
                font_lg,
                font_md,
                font_sm,
            )

            if not keep_running:
                return

            if get_remaining_sec(start_ticks) <= 0:
                state = "boss"
                sound_manager.play_bgm("boss")
                sound_manager.play_se("sakibare")
            else:
                char.event_count += 1
            continue

        for event in pg.event.get():
            if event.type == pg.QUIT:
                return

            if event.type == pg.MOUSEBUTTONDOWN:
                if state == "start":
                    if btn_start.is_clicked(event.pos):
                        start_ticks = pg.time.get_ticks()
                        state = "playing"
                        sound_manager.play_se("start")
                        sound_manager.play_bgm("main")
                elif state == "boss":
                    if btn_fight.is_clicked(event.pos):
                        if char.mp >= BOSS_MP:
                            sound_manager.play_se("impact_flash")
                            if char.get_growth_name() == "コンピュータこうかとん":
                                sound_manager.play_se("clear_high")
                            else:
                                sound_manager.play_se("clear_normal")
                            result_text = f"勝利！ MP {char.mp}"
                        else:
                            sound_manager.play_se("radar_far")
                            result_text = f"敗北… MP {char.mp}"
                        state = "result"
                elif state == "result":
                    if btn_retry.is_clicked(event.pos):
                        sound_manager.play_se("lock")
                        char = Character(char_images)
                        sound_manager.stop_bgm()
                        state = "start"

        if state == "start":
            draw_background(screen, bg_images, "start", (20, 26, 38), (10, 12, 18))
            draw_box_label(screen, font_xl, "育成してラスボスを倒せ！", (WIDTH // 2, 105), SUPREME_RED)
            char.draw(screen, (WIDTH // 2, 315))
            btn_start.draw(screen, font_lg)

        elif state == "boss":
            draw_background(screen, bg_images, "boss", (66, 13, 25), (17, 7, 15))
            draw_box_label(screen, font_lg, f"{BOSS_NAME} 出現", (WIDTH // 2, 78), SUPREME_RED)
            char.draw(screen, (WIDTH // 2 - 190, 275))
            draw_text(screen, font_xl, "VS", (WIDTH // 2, 275), GOLD, center=True, outline_width=4)
            draw_boss_image(screen, boss_img, (WIDTH // 2 + 190, 275))
            draw_text(
                screen,
                font_md,
                f"MP {char.mp}  /  {BOSS_MP}",
                (WIDTH // 2, 435),
                WHITE,
                center=True,
                outline_width=3,
            )
            draw_gauge(screen, (260, 465, 440, 20), char.mp, BOSS_MP, GOLD)
            btn_fight.draw(screen, font_lg)

        elif state == "result":
            draw_background(screen, bg_images, "result", (20, 26, 38), (10, 12, 18))
            won = "勝利！" in result_text
            draw_box_label(
                screen,
                font_xl,
                "WIN!" if won else "LOSE...",
                (WIDTH // 2, 150),
                SUPREME_RED if won else BLACK,
                pad_x=40,
            )
            draw_text(
                screen,
                font_lg,
                f"{char.get_growth_name()}  /  {result_text}",
                (WIDTH // 2, 285),
                WHITE,
                center=True,
                outline_width=4,
            )
            draw_text(
                screen,
                font_md,
                f"イベント {char.event_count}回",
                (WIDTH // 2, 355),
                GOLD,
                center=True,
                outline_width=3,
            )
            btn_retry.draw(screen, font_lg)

        pg.display.update()
        clock.tick(60)


if __name__ == "__main__":
    pg.init()
    main()
    pg.quit()
    sys.exit()