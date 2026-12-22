"""
【プログラム全体の動作フロー】
1. 起動・初期化 (main):
   画面・フォント・効果音・キャラ画像・背景画像を読み込み、「スタート画面」を表示する。
2. 育成フェーズ (state == "playing"):
   制限時間（60秒）が0になるまで、1〜5番のイベントをランダムに抽選して繰り返す。
   - イベント1〜4、およびイベント5の不正解時:
     3択の結果に応じてキャラのMPが増減する。
   - イベント5（筋トレタイム）の正解時:
     「3秒的あてミニゲーム」が起動する。
     1秒ごとにワープする的の中心へ照準を近づけ、3回分の精度に応じて最高100ptのMPを獲得する。
   - MPが一定ライン（20 / 40 / 60）を超えると、キャラの姿が4段階に進化する。
3. ボス戦フェーズ (state == "boss"):
   制限時間が0になると強制的にラスボス戦へ移行し、「たたかう！」ボタンでMPを比べる。
4. リザルトフェーズ (state == "result"):
   キャラのMPがボスのMP（60）以上なら勝利（WIN!）、未満なら敗北（LOSE...）を表示する。
"""

import math
import os
import random
import sys

import pygame as pg

import sound_manager

# このファイルがあるフォルダを基準に画像や音を読み込む
os.chdir(os.path.dirname(os.path.abspath(__file__)))

# ==========================================
# ゲーム全体の基本設定定数
# ==========================================
WIDTH = 960
HEIGHT = 640
NUM_STAGES = 5       # メンバー5人分の成長イベント数
TIME_LIMIT_SEC = 60  # 育成の制限時間（秒）
BOSS_NAME = "ラスボス"
BOSS_MP = 60         # ボスのMP（最終バランス調整で変更）

# MPごとの進化ライン（あとで数字を変えるだけで調整できる）
MP_NORMAL = 20
MP_MUSCLE = 40
MP_COMPUTER = 60

# イベント5ミニゲーム用の定数
MINIGAME_SPEED = 450      # 照準の移動速度（1秒あたりのピクセル数）
MINIGAME_MAX_POINT = 100  # 獲得できる最高ポイント（MP）

# キャラクター画像（4種類のこうかとんは背景透過済みPNG）
CHAR_IMAGE_PATHS = {
    "赤ちゃんこうかとん": "picture/赤ちゃんこうかとん.png",
    "通常こうかとん": "picture/通常こうかとん.png",
    "ムキムキこうかとん": "picture/ムキムキこうかとん.png",
    "コンピュータこうかとん": "picture/コンピュータこうかとん.png",
}
BOSS_IMAGE_PATH = "picture/ボス１.jpg"

# イベント5ミニゲーム中の表情差分画像（用意できたらパスを指定、無ければ現在の進化画像を使用）
MINIGAME_FACE_PATHS = {
    "normal": "picture/通常こうかとん.png",
    "happy": "picture/喜びこうかとん.png",
    "sad": "picture/悲しみこうかとん.png",
}

# 背景画像のパス（拡張子の違いに注意：リザルト背景のみ .jpeg）
BG_IMAGE_PATHS = {
    "start": "picture/スタート背景.jpg",
    "event": None,  # イベント背景を追加する場合はここにパスを指定
    "boss": "picture/ボス戦背景.jpg",
    "result": "picture/リザルト背景.jpeg",
}

# ==========================================
# 3択イベント設定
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
        "correct": 0,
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
        "correct": 0,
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
        "title": "EVENT 5：集中トレーニング",
        "question": "どうやってこうかとんを鍛える？",
        "choices": [
            "オーラの中心を3秒間ねらい撃つ！",
            "耳たぶだけ引っ張って鍛える",
            "今日はサボって昼寝する",
        ],
        "correct": 0,
        "random_correct": False,
        "is_target_minigame": True,  # Trueの場合、正解すると3秒的あてミニゲームが起動する
        "mp_win": 15,
        "mp_lose": -5,
        "msg_win": "トレーニング成功！",
        "msg_lose": "全然効いてない… MP -5",
    },
}

# 画面描画用の配色定義
WHITE = (255, 255, 255)
BLACK = (12, 12, 14)
SUPREME_RED = (218, 41, 28)
DARK_RED = (165, 25, 18)
BLUE = (28, 130, 220)
CYAN = (80, 210, 255)
GREEN = (25, 175, 105)
GOLD = (255, 210, 40)
DARK_PANEL = (24, 24, 30)


def draw_gradient_background(
    screen: pg.Surface,
    top: tuple[int, int, int],
    bottom: tuple[int, int, int],
) -> None:
    """背景画像がない画面用に、上から下へ色が変化するグラデーション背景を描く。"""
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
    """シーン名に対応する背景画像があれば描画し、なければグラデーション背景を描画する。"""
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
    """背景と重なっても読みやすいよう、黒い縁取り付きの文字列を描画する。"""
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
    """影・枠線付きの目立つ見出しボックスを描画する。"""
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
    """現在値と最大値の割合に応じたゲージバーを描画する。"""
    r = pg.Rect(rect)
    pg.draw.rect(screen, BLACK, r)
    fill = r.copy()
    fill.width = int(r.width * max(0.0, min(1.0, value / max(0.001, maximum))))
    if fill.width:
        pg.draw.rect(screen, color, fill)
    pg.draw.rect(screen, WHITE, r, 2)


def load_font(size: int, bold: bool = True) -> pg.font.Font:
    """Windows標準の日本語フォント（メイリオ）を優先して読み込む。"""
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
    """画像を読み込み、縦横比を維持したまま指定の高さへリサイズする。"""
    if not os.path.exists(path):
        return None
    img = pg.image.load(path)
    img = img.convert_alpha() if use_alpha else img.convert()
    orig_w, orig_h = img.get_size()
    new_w = int(orig_w * target_height / orig_h)
    return pg.transform.smoothscale(img, (new_w, target_height))


def load_bg_image(path: str | None) -> pg.Surface | None:
    """背景画像をウィンドウ全体（960x640）にフィットさせて読み込む。"""
    if not path or not os.path.exists(path):
        return None
    img = pg.image.load(path).convert()
    return pg.transform.smoothscale(img, (WIDTH, HEIGHT))


class Character:
    """育成するキャラクターのMP・進化段階・描画を管理するクラス。"""

    def __init__(self, char_images: dict[str, pg.Surface | None]) -> None:
        self.mp: int = 10          # 初期MP
        self.event_count: int = 0  # クリアしたイベント回数
        self.images = char_images

    def add_mp(self, amount: int) -> None:
        """MPを増減させ、進化段階が上がった瞬間に進化SEを再生する。"""
        old_growth = self.get_growth_name()
        self.mp += amount
        if self.mp < 0:
            self.mp = 0
        if amount > 0 and self.get_growth_name() != old_growth:
            sound_manager.play_se("ochiburu")

    def get_growth_name(self) -> str:
        """現在のMP量に応じて4段階の進化形態名を返す。"""
        if self.mp >= MP_COMPUTER:
            return "コンピュータこうかとん"
        if self.mp >= MP_MUSCLE:
            return "ムキムキこうかとん"
        if self.mp >= MP_NORMAL:
            return "通常こうかとん"
        return "赤ちゃんこうかとん"

    def draw(self, screen: pg.Surface, center: tuple[int, int]) -> None:
        """現在の進化形態に対応する画像を中央座標に合わせて描画する。"""
        growth = self.get_growth_name()
        img = self.images.get(growth)
        if img is not None:
            img_rct = img.get_rect(center=center)
            screen.blit(img, img_rct)
        else:
            pg.draw.circle(screen, BLUE, center, 60)
            pg.draw.circle(screen, BLACK, center, 60, 3)


class Button:
    """マウスカーソルを重ねると明るくなるクリック用ボタン。"""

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
        """ホバー判定を行いながらボタン本体とテキストを描画する。"""
        hovered = self.rct.collidepoint(pg.mouse.get_pos())
        r = self.rct
        base = tuple(min(255, c + (30 if hovered else 0)) for c in self.color)
        pg.draw.rect(screen, BLACK, r.move(6, 6))
        pg.draw.rect(screen, base, r)
        pg.draw.rect(screen, WHITE, r, 3)
        draw_text(screen, font, self.text, r.center, WHITE, center=True, outline_width=2)

    def is_clicked(self, pos: tuple[int, int]) -> bool:
        """クリックされた座標がボタンの矩形内にあるか判定する。"""
        return self.rct.collidepoint(pos)


def get_remaining_sec(start_ticks: int) -> int:
    """育成開始時刻からの経過時間を計算し、残り秒数を返す。"""
    elapsed_sec = (pg.time.get_ticks() - start_ticks) // 1000
    return max(0, TIME_LIMIT_SEC - elapsed_sec)


def draw_status(
    screen: pg.Surface,
    font_md: pg.font.Font,
    font_sm: pg.font.Font,
    char: Character,
    remaining_sec: int,
) -> None:
    """画面上部に現在のキャラ名・MPゲージ・残り秒数を表示する。"""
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
    """ボス戦画面でラスボスの枠と画像を描画する。"""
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


# ==========================================
# イベント5担当：3秒的あてミニゲーム関連の処理
# ==========================================
def spawn_target_in_area(
    area: pg.Rect,
    prev_pos: tuple[float, float] | None = None,
) -> tuple[float, float]:
    """プレイエリア内のランダムな座標に的を出現させる（前回位置から離して配置）。"""
    margin = 75
    for _ in range(25):
        tx = random.randint(area.left + margin, area.right - margin)
        ty = random.randint(area.top + margin, area.bottom - margin)
        if prev_pos is None or math.hypot(tx - prev_pos[0], ty - prev_pos[1]) >= 200:
            return float(tx), float(ty)
    return float(tx), float(ty)


def draw_minigame_target(
    screen: pg.Surface,
    pos: tuple[float, float],
    locked: bool = False,
) -> None:
    """同心円の的を描画する（locked=True のときは確定済みの薄いマーカーを表示）。"""
    x, y = int(pos[0]), int(pos[1])
    if locked:
        pg.draw.circle(screen, (110, 130, 165), (x, y), 34, 2)
        pg.draw.circle(screen, (160, 190, 230), (x, y), 6)
        return

    # 外側から内側へ4重の円を描く
    rings = [
        (78, (35, 55, 85)),
        (52, (55, 95, 150)),
        (28, (85, 160, 235)),
        (11, SUPREME_RED),
    ]
    for radius, color in rings:
        pg.draw.circle(screen, color, (x, y), radius)
        pg.draw.circle(screen, WHITE, (x, y), radius, 2)

    # 中心の十字線
    pg.draw.line(screen, WHITE, (x - 15, y), (x + 15, y), 2)
    pg.draw.line(screen, WHITE, (x, y - 15), (x, y + 15), 2)


def draw_minigame_cursor(screen: pg.Surface, pos: tuple[float, float]) -> None:
    """プレイヤーが操作する照準カーソルを描画する。"""
    x, y = int(pos[0]), int(pos[1])
    pg.draw.circle(screen, GOLD, (x, y), 15, 3)
    pg.draw.circle(screen, WHITE, (x, y), 4)


def calc_minigame_mp(records: list[tuple[float, float, float, float, float]]) -> tuple[int, str]:
    """
    3回分の誤差(px)から獲得MP（最高100pt）と評価ランクを計算する。
    中心に近いほどポイントが高くなり、3回すべて誤差15px以内なら満点の100ptになる。
    """
    max_effective_dist = 220.0  # これ以上離れるとその回の得点は0pt
    raw_score = 0.0
    perfect_count = 0

    for _, _, _, _, dist in records:
        # 1回あたり最大33.33pt（距離0pxで満点、距離に比例して減少）
        ratio = max(0.0, 1.0 - min(dist, max_effective_dist) / max_effective_dist)
        raw_score += (MINIGAME_MAX_POINT / 3.0) * ratio
        if dist <= 15.0:
            perfect_count += 1

    # 3回とも誤差15px以内なら100pt満点にする
    if perfect_count == 3:
        earned_mp = MINIGAME_MAX_POINT
    else:
        earned_mp = min(MINIGAME_MAX_POINT, int(round(raw_score)))

    # 獲得ポイントに応じたランク判定
    if earned_mp >= 85:
        rank = "S"
    elif earned_mp >= 65:
        rank = "A"
    elif earned_mp >= 40:
        rank = "B"
    else:
        rank = "C"

    return earned_mp, rank


def run_target_minigame(
    screen: pg.Surface,
    clock: pg.time.Clock,
    char: Character,
    bg_images: dict[str, pg.Surface | None],
    start_ticks: int,
    font_lg: pg.font.Font,
    font_md: pg.font.Font,
    font_sm: pg.font.Font,
) -> int | None:
    """
    【イベント5用ミニゲーム】
    ・背景中央にこうかとんを大きく表示する。
    ・制限時間3秒の中で、1.0秒・2.0秒・3.0秒ごとに的がワープする。
    ・プレイヤーは矢印キーまたはWASDキーで照準を動かし、各1秒の瞬間に的の中心へ近づける。
    ・終了後に獲得MP（0〜100pt）を返す。ウィンドウが閉じられた場合はNoneを返す。
    """
    # ミニゲームのプレイ領域（上部HUDの下）
    play_area = pg.Rect(40, 155, WIDTH - 80, HEIGHT - 180)

    # 背景中央に大きく表示するキャラ画像を準備（表情差分があれば読み込み、無ければ現在の進化姿を使用）
    face_surfaces: dict[str, pg.Surface | None] = {}
    for mood, path in MINIGAME_FACE_PATHS.items():
        surf = load_image_scaled(path, 350, use_alpha=True)
        if surf is None:
            base = char.images.get(char.get_growth_name())
            if base is not None:
                orig_w, orig_h = base.get_size()
                surf = pg.transform.smoothscale(base, (int(orig_w * 350 / orig_h), 350))
        if surf is not None:
            surf = surf.copy()
            surf.set_alpha(185)  # 的や照準が見やすいように少し半透明にする
        face_surfaces[mood] = surf

    current_mood = "normal"  # 判定結果に応じて "normal" / "happy" / "sad" に切り替わる
    px, py = float(play_area.centerx), float(play_area.centery)
    tx, ty = spawn_target_in_area(play_area)

    elapsed = 0.0
    round_num = 1        # 現在のラウンド（1〜3）
    tick_step = 0        # 0.7s / 0.8s / 0.9s のカウント音再生済みフラグ
    radar_timer = 0.0    # 接近レーダー音の間隔タイマー
    records: list[tuple[float, float, float, float, float]] = []

    finished = False
    earned_mp = 0
    rank = "C"

    sound_manager.play_se("start")

    while True:
        dt = clock.tick(60) / 1000.0
        remaining_sec = get_remaining_sec(start_ticks)

        for event in pg.event.get():
            if event.type == pg.QUIT:
                return None
            # 結果表示中にクリックまたはSPACEキーを押すとイベント5を完了して戻る
            if finished and (
                event.type == pg.MOUSEBUTTONDOWN
                or (event.type == pg.KEYDOWN and event.key in (pg.K_SPACE, pg.K_RETURN))
            ):
                return earned_mp

        # --- ミニゲーム進行処理（3秒間） ---
        if not finished:
            # 矢印キーまたはWASDキーで照準を移動
            keys = pg.key.get_pressed()
            dx = (keys[pg.K_RIGHT] or keys[pg.K_d]) - (keys[pg.K_LEFT] or keys[pg.K_a])
            dy = (keys[pg.K_DOWN] or keys[pg.K_s]) - (keys[pg.K_UP] or keys[pg.K_w])
            if dx != 0 and dy != 0:
                dx *= 0.7071
                dy *= 0.7071

            px = max(play_area.left + 20, min(play_area.right - 20, px + dx * MINIGAME_SPEED * dt))
            py = max(play_area.top + 20, min(play_area.bottom - 20, py + dy * MINIGAME_SPEED * dt))

            elapsed += dt
            round_elapsed = elapsed - (round_num - 1) * 1.0
            dist = math.hypot(px - tx, py - ty)

            # 中心に近づくとレーダー音で知らせる
            radar_timer += dt
            if radar_timer >= 0.22:
                radar_timer = 0.0
                if dist < 55:
                    sound_manager.play_se("radar_near")
                elif dist < 140:
                    sound_manager.play_se("radar_far")

            # ワープ直前（0.7秒・0.8秒・0.9秒）にカウント音を鳴らす
            for idx, th in enumerate((0.7, 0.8, 0.9), start=1):
                if round_elapsed >= th and tick_step < idx:
                    tick_step = idx
                    sound_manager.play_se("tick")

            # 1.0秒・2.0秒・3.0秒のタイミングで位置を確定し、次の的へワープする
            if elapsed >= round_num * 1.0:
                records.append((px, py, tx, ty, dist))
                sound_manager.play_se("lock")

                # 誤差に応じて背景キャラの表情を変える
                if dist <= 35:
                    current_mood = "happy"
                elif dist >= 95:
                    current_mood = "sad"
                else:
                    current_mood = "normal"

                if round_num < 3:
                    round_num += 1
                    tick_step = 0
                    tx, ty = spawn_target_in_area(play_area, prev_pos=(tx, ty))
                    sound_manager.play_se("warp")
                else:
                    # 3回終了後に獲得MPを計算してリザルトへ
                    finished = True
                    earned_mp, rank = calc_minigame_mp(records)
                    current_mood = "happy" if earned_mp >= 65 else ("sad" if earned_mp < 40 else "normal")
                    if rank in ("S", "A"):
                        sound_manager.play_se("clear_high")
                    else:
                        sound_manager.play_se("clear_normal")

        # --- 描画処理 ---
        draw_background(screen, bg_images, "event", (20, 26, 38), (10, 12, 18))
        draw_status(screen, font_md, font_sm, char, remaining_sec)

        # プレイエリア枠と操作ガイド
        pg.draw.rect(screen, (16, 20, 30), play_area, border_radius=12)
        pg.draw.rect(screen, WHITE, play_area, 2, border_radius=12)
        draw_text(
            screen,
            font_sm,
            f"【{round_num}/3回目】矢印 / WASDキーで中心を狙え！（1秒ごとにワープ）",
            (WIDTH // 2, 126),
            GOLD,
            center=True,
        )

        # 背景中央にこうかとんをでかでかと描画
        big_char = face_surfaces.get(current_mood)
        if big_char is not None:
            screen.blit(big_char, big_char.get_rect(center=play_area.center))

        # すでに確定したラウンドの残像と誤差(px)を描画
        for i, (rpx, rpy, rtx, rty, rdist) in enumerate(records, start=1):
            draw_minigame_target(screen, (rtx, rty), locked=True)
            pg.draw.line(screen, SUPREME_RED, (int(rpx), int(rpy)), (int(rtx), int(rty)), 2)
            pg.draw.circle(screen, GOLD, (int(rpx), int(rpy)), 5)
            draw_text(screen, font_sm, f"#{i}: {rdist:.0f}px", (int(rpx) + 10, int(rpy) - 10), WHITE, outline_width=2)

        # 現在の的・補助線・照準を描画
        if not finished:
            draw_minigame_target(screen, (tx, ty), locked=False)
            pg.draw.line(screen, (120, 145, 185), (int(px), int(py)), (int(tx), int(ty)), 1)
        draw_minigame_cursor(screen, (px, py))

        # プレイエリア上部の3秒カウントダウンバー（1秒・2秒の区切り線付き）
        bar_rect = pg.Rect(play_area.left + 20, play_area.top + 12, play_area.width - 40, 14)
        remain_ratio = max(0.0, (3.0 - elapsed) / 3.0)
        draw_gauge(screen, bar_rect, remain_ratio, 1.0, CYAN)
        for sec in (1, 2):
            sx = bar_rect.left + int(bar_rect.width * (sec / 3.0))
            pg.draw.line(screen, WHITE, (sx, bar_rect.top), (sx, bar_rect.bottom), 2)

        # 3秒終了後のミニゲーム結果パネル
        if finished:
            panel = pg.Rect(0, 0, 540, 260)
            panel.center = play_area.center
            pg.draw.rect(screen, BLACK, panel.move(6, 6))
            pg.draw.rect(screen, DARK_PANEL, panel)
            pg.draw.rect(screen, GOLD, panel, 3)

            total_err = sum(r[4] for r in records)
            draw_text(
                screen,
                font_lg,
                f"RANK {rank}   獲得 MP +{earned_mp} pt！",
                (panel.centerx, panel.top + 55),
                GOLD,
                center=True,
            )
            detail = " / ".join([f"#{i+1}:{r[4]:.0f}px" for i, r in enumerate(records)])
            draw_text(
                screen,
                font_sm,
                f"合計誤差 {total_err:.0f}px （{detail}）",
                (panel.centerx, panel.top + 125),
                WHITE,
                center=True,
            )
            draw_text(
                screen,
                font_md,
                "クリック / SPACE で次へ",
                (panel.centerx, panel.top + 195),
                CYAN,
                center=True,
            )

        pg.display.update()
#   成長イベント5（担当：メンバー5）：`event5.py`（内容は相談して決定）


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
    イベント5（is_target_minigame=True）で正解を選んだ場合のみ、3秒的あてミニゲームへ移行する。
    """
    last_tick_sec = get_remaining_sec(start_ticks)
    sound_manager.play_bgm("event")

    # random_correctがTrueなら毎回正解位置をシャッフルし、Falseなら指定番号を正解にする
    correct_idx = (
        random.randint(0, 2)
        if event_data.get("random_correct", False)
        else event_data["correct"]
    )

    # 3択ボタンを生成
    buttons = [
        Button((180, 390 + i * 74, 600, 60), text, DARK_PANEL)
        for i, text in enumerate(event_data["choices"])
    ]

    result_msg = None
    result_color = WHITE

    while True:
        remaining_sec = get_remaining_sec(start_ticks)
        # 選択肢を選ぶ前に制限時間が0になったらイベントを終了してボス戦へ
        if remaining_sec <= 0 and result_msg is None:
            return True
        # 残り10秒以下になったら毎秒カウントダウンSEを鳴らす
        if remaining_sec <= 10 and remaining_sec != last_tick_sec:
            sound_manager.play_se("tick")
            last_tick_sec = remaining_sec

        for event in pg.event.get():
            if event.type == pg.QUIT:
                return False

            if result_msg is None:
                # 選択肢クリック判定
                if event.type == pg.MOUSEBUTTONDOWN:
                    for i, btn in enumerate(buttons):
                        if btn.is_clicked(event.pos):
                            if i == correct_idx:
                                # イベント5の正解時：3秒的あてミニゲームを起動してポイント獲得
                                if event_data.get("is_target_minigame", False):
                                    earned_mp = run_target_minigame(
                                        screen,
                                        clock,
                                        char,
                                        bg_images,
                                        start_ticks,
                                        font_lg,
                                        font_md,
                                        font_sm,
                                    )
                                    if earned_mp is None:
                                        return False
                                    char.add_mp(earned_mp)
                                    return True  # ミニゲーム内で結果表示済みのためそのまま次のイベントへ

                                # 通常の3択イベント正解時
                                char.add_mp(event_data["mp_win"])
                                sound_manager.play_se("radar_near")
                                result_msg = event_data["msg_win"]
                                result_color = GOLD
                            else:
                                # 不正解時の処理（イベント5で外れを選んだ場合もここを通る）
                                char.add_mp(event_data["mp_lose"])
                                sound_manager.play_se("radar_far")
                                result_msg = event_data["msg_lose"]
                                result_color = SUPREME_RED
                            break
            else:
                # 結果表示中にクリックまたはSPACEキーで次のイベントへ進む
                if event.type == pg.MOUSEBUTTONDOWN or (
                    event.type == pg.KEYDOWN and event.key == pg.K_SPACE
                ):
                    return True

        # イベント画面の描画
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
    """ゲーム全体の進行状態（スタート → イベントループ → ボス戦 → リザルト）を管理する。"""
    pg.display.set_caption("育成してラスボスを倒せ！")
    screen = pg.display.set_mode((WIDTH, HEIGHT))
    clock = pg.time.Clock()

    # 効果音・BGMの初期化
    sound_manager.init_sounds()

    # 各サイズのフォントを読み込む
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
    state = "start"  # 現在の画面状態: "start" / "playing" / "boss" / "result"
    result_text = ""

    # 各画面のメインボタン
    btn_start = Button((345, 505, 270, 72), "スタート", SUPREME_RED)
    btn_fight = Button((345, 520, 270, 72), "たたかう！", SUPREME_RED)
    btn_retry = Button((345, 455, 270, 72), "もういちど", GREEN)

    while True:
        # --- 育成フェーズ：制限時間内はランダムなイベントを連続実行 ---
        if state == "playing":
            if get_remaining_sec(start_ticks) <= 0:
                state = "boss"
                sound_manager.play_bgm("boss")
                sound_manager.play_se("sakibare")
                continue

            event_num = random.randint(1, NUM_STAGES)
            sound_manager.play_se("warp")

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

            # イベント終了後に時間切れになっていればボス戦へ移行
            if get_remaining_sec(start_ticks) <= 0:
                state = "boss"
                sound_manager.play_bgm("boss")
                sound_manager.play_se("sakibare")
            else:
                char.event_count += 1
            continue

        # --- イベント処理（スタート・ボス戦・リザルト画面のクリック判定） ---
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
                        # 育成したMPがボス以上なら勝利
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

        # --- 画面ごとの描画処理 ---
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