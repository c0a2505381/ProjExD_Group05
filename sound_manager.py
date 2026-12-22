import os

import pygame as pg

# このファイルがあるフォルダを基準に音声ファイルを読み込む
os.chdir(os.path.dirname(os.path.abspath(__file__)))

# BGMのファイルパス（音源が届いたらここに追加する）
BGM_PATHS: dict[str, str] = {
    "main": "BGM/main_bgm.mp3",  # メイン（スタート・育成中）
    "event": "BGM/event_bgm.mp3",  # 追加イベント用
    "boss": "BGM/boss_bgm.mp3",  # ボス戦用
}

# SE（効果音）のファイルパス
SE_PATHS: dict[str, str] = {
    "sakibare": "SE/先バレ音.mp3",
    "impact_flash": "SE/インパクトフラッシュ音.mp3",
    "ochiburu": "SE/落ブル.mp3",
    "start": "SE/01_start.mp3",
    "lock": "SE/02_lock.mp3",
    "warp": "SE/03_warp.mp3",
    "tick": "SE/04_tick.mp3",
    "radar_near": "SE/05_radar_near.mp3",
    "radar_far": "SE/06_radar_far.mp3",
    "clear_high": "SE/07_clear_high.mp3",
    "clear_normal": "SE/08_clear_normal.mp3",
}

_se_sounds: dict[str, pg.mixer.Sound] = {}


def init_sounds(se_volume: float = 0.6) -> None:
    """
    mixerを初期化してSEフォルダ内の効果音を読み込む関数。
    引数：se_volume（効果音の音量0.0〜1.0）
    戻り値：なし
    """
    pg.mixer.init()
    for name, path in SE_PATHS.items():
        if os.path.exists(path):
            snd = pg.mixer.Sound(path)
            snd.set_volume(se_volume)
            _se_sounds[name] = snd


def play_se(name: str, maxtime: int = 0) -> None:
    """
    登録済みの効果音（SE）を1回再生する関数。
    引数：name（SE_PATHSに登録したキー名），
          maxtime（最大再生ミリ秒，0で最後まで）
    戻り値：なし
    """
    snd = _se_sounds.get(name)
    if snd is not None:
        if maxtime > 0:
            snd.play(maxtime=maxtime)
        else:
            snd.play()


def play_bgm(name: str, volume: float = 0.3, loops: int = -1) -> None:
    """
    登録済みのBGMを再生する関数。
    引数：name（"main" / "event" / "boss"），volume（音量），loops（-1で無限ループ）
    戻り値：なし
    """
    path = BGM_PATHS.get(name)
    if path is not None and os.path.exists(path):
        pg.mixer.music.load(path)
        pg.mixer.music.set_volume(volume)
        pg.mixer.music.play(loops=loops)


def stop_bgm() -> None:
    """
    再生中のBGMを止める関数。
    引数：なし
    戻り値：なし
    """
    pg.mixer.music.stop()
