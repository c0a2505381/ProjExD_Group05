import os
import sys

import pygame as pg

# このファイルがあるフォルダを基準に画像や音を読み込む
os.chdir(os.path.dirname(os.path.abspath(__file__)))

WIDTH = 960
HEIGHT = 640
NUM_STAGES = 5  # メンバー5人分の成長イベント数
BOSS_NAME = "ラスボス"
BOSS_TARGET_POWER = 60  # 勝利に必要な総合力

WHITE = (255, 255, 255)
BLACK = (30, 30, 30)
BG_COLOR = (235, 245, 255)
TITLE_BG_COLOR = (220, 238, 255)
BOSS_BG_COLOR = (50, 35, 60)
BLUE = (80, 150, 230)
GREEN = (80, 180, 120)
RED = (210, 80, 80)


class Character:
    """
    育成するキャラクターのステータスと描画を管理するクラス。
    """

    def __init__(self) -> None:
        """
        初期ステータスを設定する。
        """
        self.hp: int = 30
        self.power: int = 10
        self.happiness: int = 20
        self.stage: int = 0  # 完了した成長イベントの数

    def add_stats(self, hp: int, power: int, happiness: int) -> None:
        """
        ステータスを増減させるメソッド。
        引数：hp（体力変化量），power（力変化量），happiness（機嫌変化量）
        戻り値：なし
        """
        self.hp += hp
        self.power += power
        self.happiness += happiness

        if self.hp < 1:
            self.hp = 1
        if self.power < 1:
            self.power = 1
        if self.happiness < 0:
            self.happiness = 0

    def get_growth_name(self) -> str:
        """
        進行度に応じた成長段階の名前を返すメソッド。
        引数：なし
        戻り値：成長段階の文字列
        """
        if self.stage <= 1:
            return "赤ちゃん"
        if self.stage <= 3:
            return "こども"
        return "おとな"

    def get_battle_score(self) -> int:
        """
        ラスボス戦の判定に使う総合力を返すメソッド。
        引数：なし
        戻り値：総合力の整数値
        """
        return self.power + self.hp // 3 + self.happiness // 4

    def draw(self, screen: pg.Surface, center: tuple[int, int]) -> None:
        """
        キャラクターを画面に描画するメソッド（後で画像に差し替える）。
        引数：screen（画面Surface），center（中心座標タプル）
        戻り値：なし
        """
        growth = self.get_growth_name()
        if growth == "赤ちゃん":
            radius = 45
            color = (255, 210, 220)
        elif growth == "こども":
            radius = 60
            color = (255, 190, 140)
        else:
            radius = 75
            color = (140, 200, 255)

        pg.draw.circle(screen, color, center, radius)
        pg.draw.circle(screen, BLACK, center, radius, 3)


class Button:
    """
    マウスでクリックできるボタンのクラス。
    """

    def __init__(
        self,
        rect: tuple[int, int, int, int],
        text: str,
        color: tuple[int, int, int],
    ) -> None:
        """
        ボタンの位置・大きさ・文字・色を設定する。
        引数：rect（x, y, 幅, 高さ），text（表示文字），color（背景色タプル）
        """
        self.rct = pg.Rect(rect)
        self.text = text
        self.color = color

    def draw(self, screen: pg.Surface, font: pg.font.Font) -> None:
        """
        四角形と文字を組み合わせてボタンを描画するメソッド。
        引数：screen（画面Surface），font（フォントオブジェクト）
        戻り値：なし
        """
        pg.draw.rect(screen, self.color, self.rct)
        pg.draw.rect(screen, BLACK, self.rct, 2)
        text_img = font.render(self.text, True, WHITE)
        text_rct = text_img.get_rect()
        text_rct.center = self.rct.center
        screen.blit(text_img, text_rct)

    def is_clicked(self, pos: tuple[int, int]) -> bool:
        """
        指定座標がボタンの四角形の中にあるか判定するメソッド。
        引数：pos（クリック座標のタプル）
        戻り値：ボタン内ならTrue，外ならFalse
        """
        x, y = pos
        if self.rct.left <= x <= self.rct.right:
            if self.rct.top <= y <= self.rct.bottom:
                return True
        return False


def draw_text(
    screen: pg.Surface,
    font: pg.font.Font,
    text: str,
    pos: tuple[int, int],
    color: tuple[int, int, int],
    center: bool = False,
) -> None:
    """
    文字列を画面に描画する関数。
    引数：screen（画面Surface），font（フォント），text（文字列），
          pos（座標），color（色タプル），center（中央揃えならTrue）
    戻り値：なし
    """
    text_img = font.render(text, True, color)
    if center:
        text_rct = text_img.get_rect()
        text_rct.center = pos
        screen.blit(text_img, text_rct)
    else:
        screen.blit(text_img, pos)


def draw_status(screen: pg.Surface, font: pg.font.Font, char: Character) -> None:
    """
    画面上部に成長段階と現在のステータスを表示する関数。
    引数：screen（画面Surface），font（フォント），char（Characterインスタンス）
    戻り値：なし
    """
    panel = pg.Rect(20, 20, WIDTH - 40, 80)
    pg.draw.rect(screen, WHITE, panel)
    pg.draw.rect(screen, BLACK, panel, 2)

    stage_text = f"成長イベント {char.stage + 1} / {NUM_STAGES}（{char.get_growth_name()}）"
    stats_text = f"たいりょく: {char.hp}   ちから: {char.power}   ごきげん: {char.happiness}"
    draw_text(screen, font, stage_text, (45, 32), BLACK)
    draw_text(screen, font, stats_text, (45, 62), BLACK)


def run_placeholder_event(
    screen: pg.Surface,
    clock: pg.time.Clock,
    char: Character,
    stage_num: int,
) -> bool:
    """
    仮の成長イベント画面を実行する関数。
    引数：screen（画面Surface），clock（Clock），char（Character），stage_num（番号）
    戻り値：通常終了ならTrue，ウィンドウの×が押されたらFalse
    """
    font_md = pg.font.SysFont("meiryo", 28)
    font_sm = pg.font.SysFont("meiryo", 22)
    btn_next = Button((355, 480, 250, 75), "成長してつぎへ", GREEN)

    while True:
        for event in pg.event.get():
            if event.type == pg.QUIT:
                return False
            if event.type == pg.MOUSEBUTTONDOWN:
                if btn_next.is_clicked(event.pos):
                    char.add_stats(5, 5, 5)
                    return True

        screen.fill(BG_COLOR)
        draw_status(screen, font_sm, char)
        char.draw(screen, (WIDTH // 2, 260))
        msg = f"イベント {stage_num}（ここにメンバーの追加機能が入ります）"
        draw_text(screen, font_md, msg, (WIDTH // 2, 415), BLACK, center=True)
        btn_next.draw(screen, font_md)

        pg.display.update()
        clock.tick(60)


def main() -> None:
    """
    ゲーム全体の進行を管理する関数（スタート → 5つの成長イベント → ラスボス）。
    引数：なし
    戻り値：なし
    """
    pg.display.set_caption("育成してラスボスを倒せ！")
    screen = pg.display.set_mode((WIDTH, HEIGHT))
    clock = pg.time.Clock()

    font_lg = pg.font.SysFont("meiryo", 40)
    font_md = pg.font.SysFont("meiryo", 26)

    char = Character()
    state = "start"  # 現在の画面（start / stage / boss / result）
    result_text = ""

    btn_start = Button((355, 450, 250, 80), "スタート", BLUE)
    btn_fight = Button((355, 480, 250, 80), "たたかう！", RED)
    btn_retry = Button((355, 480, 250, 80), "もういちど", GREEN)

    while True:
        if state == "stage":
            if char.stage < NUM_STAGES:
                keep_running = run_placeholder_event(
                    screen,
                    clock,
                    char,
                    char.stage + 1,
                )
                if not keep_running:
                    return
                char.stage += 1
            else:
                state = "boss"
            continue

        for event in pg.event.get():
            if event.type == pg.QUIT:
                return

            if event.type == pg.MOUSEBUTTONDOWN:
                if state == "start":
                    if btn_start.is_clicked(event.pos):
                        state = "stage"
                elif state == "boss":
                    if btn_fight.is_clicked(event.pos):
                        score = char.get_battle_score()
                        if score >= BOSS_TARGET_POWER:
                            result_text = f"勝利！ 総合力 {score} で{BOSS_NAME}を倒した！"
                        else:
                            result_text = f"敗北… 総合力 {score}（目標 {BOSS_TARGET_POWER}）"
                        state = "result"
                elif state == "result":
                    if btn_retry.is_clicked(event.pos):
                        char = Character()
                        state = "start"

        if state == "start":
            screen.fill(TITLE_BG_COLOR)
            draw_text(
                screen,
                font_lg,
                "育成してラスボスを倒せ！",
                (WIDTH // 2, 180),
                BLACK,
                center=True,
            )
            char.draw(screen, (WIDTH // 2, 320))
            btn_start.draw(screen, font_md)
        elif state == "boss":
            screen.fill(BOSS_BG_COLOR)
            draw_text(
                screen,
                font_lg,
                f"{BOSS_NAME}があらわれた！",
                (WIDTH // 2, 95),
                WHITE,
                center=True,
            )
            pg.draw.rect(screen, RED, (WIDTH // 2 - 90, 175, 180, 180))
            pg.draw.rect(screen, WHITE, (WIDTH // 2 - 90, 175, 180, 180), 4)
            score_text = f"現在の総合力：{char.get_battle_score()}"
            draw_text(
                screen,
                font_md,
                score_text,
                (WIDTH // 2, 415),
                WHITE,
                center=True,
            )
            btn_fight.draw(screen, font_md)
        elif state == "result":
            screen.fill(BOSS_BG_COLOR)
            draw_text(
                screen,
                font_lg,
                result_text,
                (WIDTH // 2, 270),
                WHITE,
                center=True,
            )
            btn_retry.draw(screen, font_md)

        pg.display.update()
        clock.tick(60)


if __name__ == "__main__":
    pg.init()
    main()
    pg.quit()
    sys.exit()
