"""Trading Cards Series 1 as a ~20 s vertical video with the game's Theme.mp3 (2026-12-02).

TikTok photo mode and Instagram carousels can't carry our own music, so the carousel is also posted as a video:
cover -> the 8 cards flip in one by one -> "which card would you pull first?" end slide. No "swipe" labels.

    python make_card_reel.py          ->  Video/Carousels/trading_cards/trading_cards_reel.mp4
    python make_card_reel.py robots   ->  Video/Carousels/robot_cards/robot_cards_reel.mp4  (2026-12-02)
    python make_card_reel.py robots2  ->  Video/Carousels/robot_cards_s2/robot_cards_s2_reel.mp4
"""

import math
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw

import make_carousels as mc

HERE = Path(__file__).resolve().parent
FFMPEG = next((HERE / "bin").glob("ffmpeg-*/bin/ffmpeg.exe"))
THEME = mc.REPO / "Assets/_Project/Audio/Music/Theme.mp3"
OUT = mc.OUT / "trading_cards" / "trading_cards_reel.mp4"
W, VH, FPS = mc.W, mc.VH, 30

COVER_S, CARD_S, END_S, FLIP_S, XFADE_S = 2.2, 2.0, 2.8, 0.35, 0.25


SETS = {   # name -> (cards, cover headline, cover line, fan order, end line, output)
    "animals": (lambda: [mc.trading_card(i, *c) for i, c in enumerate(mc.CARDS, 1)], "COLLECT ALL 8!",
                "Farm Fury trading cards, Series 1.", (1, 3, 0, 2), "WHICH CARD WOULD YOU PULL FIRST?", OUT),
    "robots": (lambda: [mc.robot_card(i, c) for i, c in enumerate(mc.ROBOT_CARDS, 1)], "COLLECT ALL 8 ROBOTS!",
               "The other side of the field. Robot cards, Series 1.", (1, 5, 0, 3),
               "ANIMALS OR ROBOTS: WHICH SIDE ARE YOU ON?", mc.OUT / "robot_cards" / "robot_cards_reel.mp4"),
    "robots2": (lambda: [mc.robot_card(i, c, 2) for i, c in enumerate(mc.ROBOT_CARDS_S2, 1)], "SERIES 2: THE BOSSES!",
                "The big ones from Farm Fury: Stampede.", (1, 5, 0, 7), "WHICH BOSS IS THE TOUGHEST?",
                mc.OUT / "robot_cards_s2" / "robot_cards_s2_reel.mp4"),
}


def cover_slide(cards, headline="COLLECT ALL 8!", line="Farm Fury trading cards, Series 1.", fan=(1, 3, 0, 2)):
    cov = mc.background()
    d = ImageDraw.Draw(cov)
    mc.paste_center(cov, mc.fit(mc.load(mc.ASSETS / "farmfury-games-logo.png"), 600, 300), 180)
    y = mc.text(d, 360, headline, 112, mc.YELLOW)
    mc.text(d, y, line, 44, body=True)
    for k, idx in enumerate(fan):
        small = cards[idx].resize((350, 490), Image.LANCZOS).rotate((k - 1.5) * -9, expand=True,
                                                                     resample=Image.BICUBIC)
        cov.alpha_composite(small, (int(W / 2 - small.width / 2 + (k - 1.5) * 200), 660 + int(abs(k - 1.5) * 30)))
    return mc.vertical(cov).convert("RGB")


def ease_out_back(t):
    c1 = 1.70158
    return 1 + (c1 + 1) * (t - 1) ** 3 + c1 * (t - 1) ** 2


def card_frames(bg, card, seconds):
    """A card flips in (horizontal squash 0 -> 1 with a small overshoot), then drifts up slowly."""
    big = card.resize((858, 1201), Image.LANCZOS)
    n = int(seconds * FPS)
    for i in range(n):
        t = i / FPS
        f = bg.copy()
        if t < FLIP_S:
            p = t / FLIP_S
            sx = max(0.02, abs(math.cos((1 - p) * math.pi / 2)) * ease_out_back(p))
            sy = 0.85 + 0.15 * ease_out_back(p)
        else:
            sx, sy = 1.0, 1.0
        zoom = 1 + 0.03 * (t / seconds)
        w, h = max(2, int(big.width * sx * zoom)), int(big.height * sy * zoom)
        img = big.resize((w, h), Image.BILINEAR)
        f.paste(img, ((W - w) // 2, int(VH / 2 - 20 - h / 2 - 12 * t / seconds)), img)
        yield f


def still_frames(img, seconds, zoom_to=1.04):
    n = int(seconds * FPS)
    for i in range(n):
        z = 1 + (zoom_to - 1) * i / max(1, n - 1)
        w, h = int(W * z), int(VH * z)
        f = img.resize((w, h), Image.BILINEAR)
        yield f.crop(((w - W) // 2, (h - VH) // 2, (w - W) // 2 + W, (h - VH) // 2 + VH))


def main():
    make, headline, line, fan, end_line, out = SETS[sys.argv[1] if len(sys.argv) > 1 else "animals"]
    cards = make()
    bg = mc.vertical(mc.background()).convert("RGB")
    end = mc.vertical(mc.end_slide(end_line)).convert("RGB")
    segments = [still_frames(cover_slide(cards, headline, line, fan), COVER_S)]
    segments += [card_frames(bg, c, CARD_S) for c in cards]
    segments.append(still_frames(end, END_S))
    total = COVER_S + CARD_S * len(cards) + END_S + XFADE_S * (len(segments) - 1)
    cmd = [str(FFMPEG), "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{VH}", "-r", str(FPS), "-i", "-",
           "-i", str(THEME), "-filter_complex",
           f"[1:a]atrim=0:{total:.2f},afade=t=in:d=0.3,afade=t=out:st={total - 1.5:.2f}:d=1.5,"
           f"loudnorm=I=-14:TP=-1.5[a]",
           "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-t", f"{total:.2f}", str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    prev = None
    for seg in segments:
        first = True
        for frame in seg:
            if first and prev is not None:  # short crossfade from the last frame of the previous segment
                for k in range(int(XFADE_S * FPS)):
                    proc.stdin.write(Image.blend(prev, frame, (k + 1) / (XFADE_S * FPS + 1)).tobytes())
            first = False
            proc.stdin.write(frame.tobytes())
            prev = frame
    proc.stdin.close()
    proc.wait()
    print(out, f"{total:.1f}s")


if __name__ == "__main__":
    main()
