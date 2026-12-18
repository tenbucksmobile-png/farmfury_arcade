"""Storyline episodes from Kling clips: each clip trimmed to its slot, joined in order, voice lines
dropped in at set times with burned-in captions, the clips' own Kling sound kept as quiet ambience, game
sound effects on the big moments, and a music bed that dips under the voices. 9:16, 1080x1920.

Each episode opens on a flash-forward with a big text hook, ends on a few seconds of real gameplay (from a
recorded content-pipeline session) and a card with the Farm Fury Arcade logo and the App Store / Google
Play badges. Each episode's shots, lines and music are one entry in EPISODES.

Clips: <Video>/EpNN_Clips/. Voices: <Video>/Eleven_Audio, robot lines from <Video>/Robot_Voices (run
robot_fx.py first). Gameplay: Tools/content-pipeline/sessions/<id>/video.mp4.
Output: <Video>/Episodes/<episode name>.mp4

Usage:
    python make_episode.py [--episode N]   # default episode 1
    python make_episode.py --play-only     # Google Play badge only (to post before the iOS app is live)
    python make_episode.py --episode N --opener-only   # re-add the opener without re-rendering the episode

Every episode starts with the same 1.6 s opener (the logo over all eight animals, "Farm Fury!" shout). The render
without it is kept in Episodes/no_opener/.
"""

import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "content-pipeline"))
from PIL import Image, ImageDraw, ImageFilter, ImageFont  # noqa: E402

from make_shorts import (ACCENT_FILL, AUDIO_OUT, CROP_ASPECT, FONT, FPS, H, PICTURE_CENTER_Y,  # noqa: E402
                         POSTER, REPO, STROKE_FILL, TEXT_FILL, VIDEO_OUT, W, check_wording, fit_font)
from make_animatic import ROBOT_VOICE_DIR, VIDEO_DIR, VOICE_DIR, build_caption, prepare_voice, probe_duration, run  # noqa: E402
from normalize_video import find_ffmpeg  # noqa: E402

MUSIC_DIR = REPO / "Assets/_Project/Audio/Music"
THEME = MUSIC_DIR / "Theme.mp3"
# The game's power-pellet music ("robots run"): the more urgent bed for each episode's action stretch.
CHASE_MUSIC = REPO / "Assets/_Project/Audio/SFX/EatRobot.mp3"
SFX = REPO / "Assets/_Project/Audio/SFX"
COSMETIC_SPRITES = REPO / "Assets/_Project/Sprites/Cosmetics"
COS_BANNER_Y, COS_BANNER_W = 330, 760   # cosmetics shorts: category banner in the hook area, above the character   # Shop category banners (absolute "banner" paths)
SESSION_VIDEO = HERE.parent / "content-pipeline/sessions/20261001-150832/video.mp4"

XFADE = 0.4               # crossfade between clips
AMBIENCE = 0.45           # Kling's own clip sound, under everything
MUSIC_GAIN = 0.16
FADE_OUT = 0.6
END_CARD_SECONDS = 4.5    # minimum; stretched to fit the end-card voices

# End card voices (every episode): all eight animals shout "Farm Fury!" together (<Character>_farmfury.mp3 in
# Eleven_Audio, any capitalisation; any missing file is skipped), each a few hundredths of a second apart so it reads as a crowd,
# then Bessie's E.1 with its two halves swapped: "Come help us out." (1.05-2.12s) then "Free to play." (0-0.80s).
CHORUS = ["cluck", "bessie", "percy", "woolly", "ducky", "horace", "gerald", "billy"]
CHORUS_STAGGER = 0.035
END_CHORUS_AT = 0.5
WRAP_CARD_FADE = 0.3     # wrapped shorts: the end card snaps in over this, at the end of the audio crossfade,
WRAP_SHOUT_DELAY = 0.97   # the shout starts this long after the card lands (user-tuned, 2026-11-05)
                         # and the shout starts as it lands (a slow dissolve made the shout read as early/late)
END_LINE = ("bessie_E.1", [(1.05, 2.12), (0.0, 0.80)])
END_LINE_GAP = 0.35       # after the chorus, and between the two swapped halves
END_TAIL = 1.0            # card stays up this long after the last word
END_CARD_XFADE = 0.8
APP_STORE_BADGE = HERE / "assets" / "app-store-badge.png"
PLAY_BADGE = HERE / "assets" / "google-play-badge.png"
HOOK_TOP = 200

# The franchise logos (2026-11-03): one marketing push for every Farm Fury game, so the opener and end card show
# the FARM FURY logo with Arcade and Stampede stacked beneath it.
FARMFURY_LOGO = HERE / "assets" / "farmfury-logo.png"
ARCADE_LOGO = HERE / "assets" / "arcade-logo.png"
STAMPEDE_LOGO = HERE / "assets" / "stampede-logo.png"

# Opener: the shout with FARM FURY punching in over the line-up, then Arcade (OPENER_ARCADE_AT) and Stampede
# (OPENER_STAMPEDE_AT) fade in stacked while the scene dims, and everything fades before the story.
OPENER_STILL = VIDEO_DIR / "Ep04_Clips/stills/4.1_meeting.png"
OPENER_SECONDS = 3.2
OPENER_SHOUT_AT = 0.08
OPENER_ARCADE_AT = 1.2
OPENER_STAMPEDE_AT = 2.0
# From the Stampede renders on (user, 2026-11-15) the opener also shows Farm Fury: Cannonfire as a third game
# logo under Stampede. use_cannonfire_opener() switches it on (an episode's "cannonfire": True, or a Stampede
# gameplay short); the opener then runs a little longer so the third logo is on screen long enough to read.
CANNONFIRE_LOGO = HERE / "assets" / "Logo_Cannonfire.png"
OPENER_CANNONFIRE = False
OPENER_CANNONFIRE_AT = 2.3


def use_cannonfire_opener():
    global OPENER_CANNONFIRE, OPENER_SECONDS, OPENER_ARCADE_AT, OPENER_STAMPEDE_AT
    OPENER_CANNONFIRE, OPENER_SECONDS, OPENER_ARCADE_AT, OPENER_STAMPEDE_AT = True, 3.8, 1.1, 1.7
OPENER_FADE = 0.35
OPENER_SPEED = {"bessie": 1.5}   # her take is about 2 s, the others about 1 s

# Each shot: clip file (in the episode's clip_dir), seconds cut off its start, seconds used after that, extra
# seconds to hold the last frame ("hold_zoom": True adds a slow push-in over the hold, for a comic freeze-frame),
# voice lines (file stem, caption, seconds after the shot starts, optionally (from, to) seconds to use only part of
# the recording), and sound effects (file in SFX, seconds after the shot starts, gain). "chase_music": True switches
# the music to CHASE_MUSIC (or the episode's own "chase_track") from that shot until the gameplay. A "gameplay" shot is (start, seconds) of the
# episode's gameplay video, framed 9:16 like the shorts, with its own game sound.
EPISODES = {
    1: {
        "name": "ep01_the_night_the_robots_came",
        "clip_dir": VIDEO_DIR / "Ep01_Clips",
        "music": THEME,
        "gameplay": SESSION_VIDEO,
        # Big text over the cold open, for viewers watching with the sound off.
        "hook": ["THEY CAME", "FOR THE CROPS"],
        "shots": [
            # Cold open (2026-10-19): a flash-forward to the Combine's eye and the end of its line, so the first two
            # seconds hook the viewer before the slow farm intro.
            {"file": "ep01_C_eye.mp4", "skip": 3.6, "use": 2.4, "hook": True,
             "sfx": [("Bessie-ability.mp3", 0.0, 0.9)],
             "lines": [("robot_combine_1.4", "Every. Single. One.", 0.05, (4.6, 6.9))]},
            {"file": "ep01_A_farm.mp4", "use": 14.0, "lines": [
                ("cluck_1.1", "It was harvest night. The corn was golden, the carrots were crunchy, "
                              "and everybody was fast asleep…", 0.6),
                ("bessie_1.1", "…except one chicken who'd had too much corn before bed.", 9.2)]},
            # The Combine touches down ~5.6s into the clip.
            {"file": "ep01_B_landing.mp4", "use": 10.0, "sfx": [("Bessie-ability.mp3", 5.5, 1.0)],
             "lines": [("robot_combine_1.4", "Target: farm. Instruction: collect every crop. Every. Single. One.", 7.0)]},
            {"file": "ep01_C_eye.mp4", "skip": 1.4, "use": 4.6, "sfx": [("RobotSpawn.mp3", 0.3, 0.7)], "lines": []},
            # The clip opens on the scarecrow shot again (it was started from B's last frame) and only cuts to the hatch at
            # ~1.9s; starting there avoids a jump back after the eye close-up. The last frame is held to fit Bessie's line.
            {"file": "ep01_D_robots.mp4", "skip": 1.9, "use": 3.1, "hold": 1.3, "chase_music": True,
             "sfx": [("RobotSpawn.mp3", 0.1, 0.8), ("RobotSpawn.mp3", 1.4, 0.6)],
             "lines": [("cluck_1.5_a", "And out came… them.", 0.6),
                       ("bessie_1.5", "The Harvest Robots.", 3.3)]},
            # Gameplay was taken out of the episodes on 2026-11-03 (it gets its own posts), so Cluck's closing line
            # now plays over the held maze shot.
            {"file": "ep01_E_maze.mp4", "use": 8.0, "hold": 5.0, "lines": [
                ("bessie_1.6", "In one night they turned our fields into mazes. Harvest corridors, they called them.", 1.2),
                ("cluck_1.6_a", "Rude, is what I called them.", 7.6),
                ("cluck_6.11", "Robots, meet the Farm Fury.", 10.0)]},
        ],
    },
    # Ep 2 (2026-10-19): one 5s Kling 3.0 Turbo clip per animal, each animated from a 1-credit still made from the
    # animal's game art (stills and job ids in Ep02_Clips/). All voice lines were already recorded.
    2: {
        "name": "ep02_chaos_on_the_farm",
        "clip_dir": VIDEO_DIR / "Ep02_Clips",
        "music": MUSIC_DIR / "CornField.mp3",
        "gameplay": SESSION_VIDEO,
        "hook": ["THE ROBOTS", "TOOK EVERYTHING"],
        "shots": [
            # Opens on the robots leaving the Combine (Ep 1's footage, reused) with the hook text, to tie the episodes
            # together, then straight into Gerald. (A flash-forward to Gerald's own line made it play twice.)
            {"path": VIDEO_DIR / "Ep01_Clips/ep01_D_robots.mp4", "skip": 1.9, "use": 3.1, "hook": True,
             "sfx": [("RobotSpawn.mp3", 0.1, 0.8), ("RobotSpawn.mp3", 1.4, 0.6)], "lines": []},
            {"file": "ep02_2.4_gerald.mp4", "use": 5.0, "lines": [
                ("gerald_2.4", "That. Was. My. FENCE.", 0.5)]},
            {"file": "ep02_2.1_percy.mp4", "use": 5.0, "hold": 0.8, "lines": [
                ("cluck_2.1", "Percy lost his midnight snack.", 0.2),
                ("percy_2.1", "…Hey! That was for later!", 3.0)]},
            {"file": "ep02_2.2_woolly.mp4", "use": 5.0, "hold": 1.6, "sfx": [("RobotSpawn.mp3", 0.2, 0.6)], "lines": [
                ("woolly_2.2", "Not the wool! It took me a YEAR to grow this!", 0.2),
                ("robot_drone_2.2", "Hee hee. Fluffy crop.", 4.8)]},
            {"file": "ep02_2.3_ducky.mp4", "use": 5.0, "lines": [
                ("ducky_2.3", "…Dude. Not cool.", 2.3)]},
            {"file": "ep02_2.5_horace.mp4", "use": 5.0, "hold": 0.3, "lines": [
                ("horace_2.5", "…Did that tin can just take my trophies?", 1.4)]},
            # Billy hits the robot ~2.5s in and lands on his back ~3.5s.
            {"file": "ep02_2.6_billy.mp4", "use": 5.0, "hold": 2.2, "sfx": [("Bessie-ability.mp3", 2.5, 0.9)], "lines": [
                ("billy_2.6", "Head first… questions… later…", 3.0)]},
            # Chaos, then the punchline over a freeze-frame of Cluck mid-scream (1.55s into the same clip, where she's
            # closest to camera) with a slow push-in.
            {"file": "ep02_2.7_chaos.mp4", "use": 5.0, "chase_music": True, "lines": [
                ("cluck_2.7a", "It was CHAOS. Feathers! Wool! Panic! Somebody screamed!", 0.1)]},
            {"file": "ep02_2.7_chaos.mp4", "skip": 1.55, "use": 0.1, "hold": 4.3, "hold_zoom": True,
             "caption_y": 560,   # Cluck fills the bottom of this frame; keep her face clear
             "lines": [
                ("bessie_2.7", "That was you, Clucky.", 0.6),
                ("cluck_2.7b", "…It was a brave scream.", 2.4)]},
        ],
    },
    # Ep 3 (2026-10-19): the Barnyard Breakdown talk show. Five Kling 3.0 Turbo clips animated from 1-credit stills;
    # 3.1's studio still is the set reference for the others, and 3.6 animates straight from it. 3.2 is not a Kling
    # job: make_tv_replay.py puts Ep 1's landing on the studio TV with chalk marks. No lip-sync, by choice.
    3: {
        "name": "ep03_the_debrief",
        "clip_dir": VIDEO_DIR / "Ep03_Clips",
        "music": THEME,
        "gameplay": SESSION_VIDEO,
        "hook": ["BARNYARD", "BREAKDOWN"],
        "shots": [
            {"file": "ep03_3.1_studio.mp4", "use": 6.0, "hold": 1.0, "hook": True, "hook_seconds": 2.6, "lines": [
                ("cluck_3.1", "Welcome back to Barnyard Breakdown, I'm Cluck—", 0.3),
                ("bessie_3.1", "—and I'm Bessie. Let's look at the replay.", 3.9)]},
            # Chalk marks in the replay appear at 0.9s (circle), 2.6s (arrow) and 5.6s (flattened rows).
            {"file": "ep03_3.2_tv.mp4", "use": 10.8, "hold": 0.3, "lines": [
                ("cluck_3.2", "Look at that landing! Right in the corn! Zero style points!", 0.6),
                ("bessie_3.2", "Flattened forty rows. Very efficient. Very rude.", 5.9)]},
            {"file": "ep03_3.3_cluck.mp4", "use": 6.0, "hold": 0.3, "lines": [
                ("cluck_3.3", "Bessie, they took the CORN. The corn, Bessie! What's next, the EGGS?", 0.1)]},
            {"file": "ep03_3.4_bessie.mp4", "use": 6.0, "hold": 2.8, "hold_zoom": True, "lines": [
                ("bessie_3.4", "Steady, Clucky. Robots are fast. Robots are strong. But robots can't think like a farm.", 0.2)]},
            {"file": "ep03_3.5_board.mp4", "use": 7.0, "hold": 4.1, "hold_zoom": True, "lines": [
                ("bessie_3.5a", "Eight of us. Eight ways of being stubborn.", 0.3),
                ("cluck_3.5", "Is this… a PLAN?", 4.3),
                ("bessie_3.5b", "It's the start of one. Ring the bell.", 8.2)]},
            {"file": "ep03_3.6_signoff.mp4", "use": 4.0, "hook": ["NEXT:", "THE BARN MEETING"], "lines": [
                ("cluck_3.6", "Stay tuned, farm fans!", 0.3)]},
        ],
    },
    # Ep 4 (2026-10-19): the barn meeting, the direct follow-on to Ep 3's "Ring the bell" (Meet the Metal moves later).
    # Cheaper version per the user: the animals are already gathered (no bell/arrival shots). Two Kling clips; the
    # Billy/Gerald reaction and the hayloft hook are 1-credit stills with a slow push. Every line was already recorded.
    4: {
        "name": "ep04_the_barn_meeting",
        "clip_dir": VIDEO_DIR / "Ep04_Clips",
        "music": THEME,
        "gameplay": SESSION_VIDEO,
        "hook": ["ONE FARM.", "EIGHT ANIMALS."],
        "shots": [
            {"file": "ep04_4.1_meeting.mp4", "use": 8.0, "hold": 3.6, "hold_zoom": True, "hook": True, "hook_seconds": 2.8,
             "lines": [
                ("cluck_5.5a", "They took our crops. They cut up our fields. They took WOOLLY'S WOOL!", 0.3),
                ("woolly_5.5", "It was a really good fleece.", 6.0),
                ("cluck_5.5b", "So who's with me?!", 9.2)]},
            {"image": "stills/4.2_billy_gerald.png", "use": 6.6, "lines": [
                ("billy_5.5", "Head first!", 0.3),
                ("gerald_5.5", "…Ugh. Fine.", 2.9)]},
            {"file": "ep04_4.3_bessie.mp4", "use": 5.0, "hold": 2.0, "hold_zoom": True, "lines": [
                ("bessie_7.5", "We swap in, we swap out, we work together. Nobody gets left in the maze.", 0.3)]},
            # The hook into the powers episode: a golden glow from the hayloft.
            {"image": "stills/4.4_hayloft.png", "use": 6.0, "push": 0.14, "hook": ["NEXT:", "THE GOLDEN GLOW"], "lines": [
                ("bessie_6.1a", "Every farm has a secret. Ours is up in the hayloft.", 0.5)]},
        ],
    },
    # Ep 5 (2026-11-03): The Golden Glow, the payoff to Ep 4's hayloft hook. Opens on Ep 4's hayloft still (reused,
    # no new job), then the sunflower, the golden circle and one 5s reveal per animal (each also works as a solo
    # short), ending on the eight in the barn doorway (a 1-credit still). Kling 3.0 Turbo 720p, no sound; jobs in
    # Ep05_Clips/jobs.txt. Woolly's line is three takes layered (only the first carries the caption).
    5: {
        "name": "ep05_the_golden_glow",
        "clip_dir": VIDEO_DIR / "Ep05_Clips",
        "music": THEME,
        "hook": ["THE GOLDEN", "GLOW"],
        "shots": [
            {"image": "stills/4.4_hayloft.png", "use": 5.0, "push": 0.12, "hook": True, "lines": [
                ("bessie_6.1a", "Every farm has a secret. Ours is up in the hayloft.", 0.5)]},
            {"file": "ep05_6.1_sunflower.mp4", "use": 7.0, "hold": 0.6, "lines": [
                ("cluck_6.1", "The Golden Sunflower. Older than the barn. Older than Bessie!", 0.3),
                ("bessie_6.1b", "Careful.", 6.5)]},
            {"file": "ep05_6.2_circle.mp4", "use": 5.0, "sfx": [("RarePellet_pickup.mp3", 0.6, 0.7)], "lines": [
                ("bessie_6.2", "When we stood together, the sunflower answered.", 0.8)]},
            {"file": "ep05_6.3_cluck.mp4", "use": 5.0, "chase_music": True,
             "sfx": [("Clucky_abiltiy.mp3", 0.4, 0.8), ("Robot_damage.mp3", 2.4, 0.7)], "lines": [
                ("bessie_6.3", "Clucky got Egg Drop.", 0.2),
                ("cluck_6.3", "And it's CLUCK!", 3.3)]},
            {"file": "ep05_6.4_bessie.mp4", "use": 5.0, "hold": 0.6, "sfx": [("Bessie-ability.mp3", 1.0, 0.9)], "lines": [
                ("cluck_6.4", "Bessie got Ground Slam.", 0.4),
                ("bessie_6.4", "Now that's what I call a ground rule.", 2.6)]},
            {"file": "ep05_6.5_percy.mp4", "use": 5.0, "sfx": [("Percy_ability.mp3", 0.3, 0.8)], "lines": [
                ("percy_6.5", "Roll with it!", 3.4)]},
            {"file": "ep05_6.6_woolly.mp4", "use": 5.0, "lines": [
                ("woolly_6.6", "Ewe can never have too many of me.", 2.2),
                ("woolly_6.6_b", "", 2.27),
                ("woolly_6.6_c", "", 2.15)]},
            {"file": "ep05_6.7_ducky.mp4", "use": 5.0, "sfx": [("DuckyTeleport.mp3", 0.3, 0.8)], "lines": [
                ("ducky_6.7", "Just go with the flow, dude.", 3.2)]},
            {"file": "ep05_6.8_horace.mp4", "use": 5.0, "sfx": [("Horace_ability.mp3", 0.8, 0.8)], "lines": [
                ("horace_6.8", "Ringer!", 3.8)]},
            {"file": "ep05_6.9_gerald.mp4", "use": 5.0, "hold": 0.3, "sfx": [("Gerald_ability.mp3", 1.6, 0.6)], "lines": [
                ("gerald_6.9", "You want feathers? I'll GIVE you feathers!", 0.4)]},
            {"file": "ep05_6.10_billy.mp4", "use": 5.0, "hold": 0.3, "sfx": [("billy_ability.mp3", 0.9, 0.7)], "lines": [
                ("billy_6.10", "Okay… maybe MUD first.", 0.6)]},
            {"image": "stills/6.11_doorway.png", "use": 5.0, "push": 0.1, "hook": ["NEXT:", "MEET THE METAL"], "lines": [
                ("cluck_6.11", "Robots, meet the Farm Fury.", 0.8)]},
        ],
    },
    # Ep 6 (2026-11-03): Meet the Metal. One "wanted poster" shot per robot (the per-shot hook is the stamp), then
    # the five lined up as the golden wheat sends them running. Each robot shot also works as a solo short. Cold
    # open reuses the first 2s of the line-up clip (no extra job). Robot lines come from robot_fx.py; the five-voice
    # error line has the Scout's take on top (no caption of its own) so the words stay clear.
    6: {
        "name": "ep06_meet_the_metal",
        "clip_dir": VIDEO_DIR / "Ep06_Clips",
        "music": THEME,
        "hook": ["MEET THE", "METAL"],
        "shots": [
            {"file": "ep06_4.6_lineup.mp4", "use": 2.2, "hook": True,
             "sfx": [("RobotSpawn.mp3", 0.2, 0.8)], "lines": []},
            {"file": "ep06_4.1_harvester.mp4", "use": 5.0, "hold": 4.6, "hold_zoom": True, "chase_music": True,
             "hook": ["THE HARVESTER", "DIRECT PURSUIT"], "sfx": [("RobotSpawn.mp3", 0.3, 0.6)], "lines": [
                ("bessie_4.1", "The Harvester. The boss. It sees you, it comes for you. No tricks.", 0.3),
                ("cluck_4.1", "Just like Gerald at dinner time.", 6.9)]},
            {"file": "ep06_4.2_scout.mp4", "use": 5.0, "hold": 3.0, "hook": ["THE SCOUT", "PREDICTS YOUR PATH"], "lines": [
                ("cluck_4.2", "The Scout. Thinks it knows where you're going.", 0.2),
                ("robot_scout_4.2", "Calculating your next move…", 3.5),
                ("bessie_4.2", "Usually it does.", 5.7)]},
            {"file": "ep06_4.3_patrol.mp4", "use": 4.0, "hold": 3.4, "hook": ["THE PATROL", "THE FLANKER"], "lines": [
                ("bessie_4.3", "The Patrol. Never works alone. Its partner comes from the front; it comes from behind.", 0.3)]},
            {"file": "ep06_4.4_drifter.mp4", "use": 5.0, "hold": 2.6, "hook": ["THE DRIFTER", "MOODY"], "lines": [
                ("robot_drifter_4.4", "I'm coming for y— …actually, never mind.", 0.2),
                ("cluck_4.4", "The Drifter. Big talk from far away.", 3.9)]},
            {"file": "ep06_4.5_drone.mp4", "use": 5.0, "hold": 3.0, "hook": ["THE DRONE", "IGNORES WALLS"], "lines": [
                ("robot_drone_4.5", "Walls? How quaint. Hee hee.", 0.3),
                ("bessie_4.5", "The Drone. Floats over walls. Watch the sky.", 3.4)]},
            {"file": "ep06_4.6_lineup.mp4", "use": 7.0, "hold": 3.4, "hook": ["NEXT:", "OPERATION HARVEST HOME"],
             "hook_at": 7.0, "hook_seconds": 2.8, "sfx": [("RarePellet_pickup.mp3", 2.6, 0.8)], "lines": [
                ("cluck_4.6", "But they've got one weakness…", 0.6),
                ("bessie_4.6", "…and it grows on our farm.", 3.0),
                ("robot_all_4.6", "ERROR. ERROR. GOLDEN PROTOCOL NOT FOUND.", 5.5),
                ("robot_scout_4.6", "", 5.5)]},
        ],
    },
    # Ep 7 (2026-11-03): Operation Harvest Home, the how-to-play briefing. Three new Kling clips (Bessie's beret
    # briefing, Cluck's salute, the huddle); the chalkboard objectives and map are 1-credit stills with a push, and
    # objective two reuses Ep 6's line-up clip (the robots turning blue at the golden wheat). Hook stamps name each
    # objective so it reads as a tutorial with the sound off. Ends on all eight shouting FARM FURY (the *_7.5 takes).
    7: {
        "name": "ep07_operation_harvest_home",
        "end_card": "arcade",   # about Arcade's mazes/combos, so the end card points at Arcade only
        "clip_dir": VIDEO_DIR / "Ep07_Clips",
        "music": THEME,
        "hook": ["OPERATION", "HARVEST HOME"],
        "shots": [
            {"file": "ep07_7.1_bessie.mp4", "use": 5.0, "hold": 0.2, "hook": True, "lines": [
                ("bessie_7.1", "Listen up, farm. This is Operation Harvest Home.", 0.4)]},
            {"file": "ep07_7.2_cluck.mp4", "use": 5.0, "hold": 0.4, "lines": [
                ("cluck_7.2", "Ma'am, yes ma'am!", 0.5),
                ("bessie_7.2", "Sit down, Clucky.", 3.4)]},
            {"image": "stills/7.3a_board.png", "use": 6.5, "push": 0.12, "hook": ["OBJECTIVE 1", "COLLECT EVERY CROP"],
             "sfx": [("CornPickup.mp3", 1.0, 0.6), ("CornPickup.mp3", 1.4, 0.6)], "lines": [
                ("bessie_7.3a", "Objective one: collect every crop in the maze. Every last kernel.", 0.4)]},
            {"path": VIDEO_DIR / "Ep06_Clips/ep06_4.6_lineup.mp4", "skip": 1.5, "use": 5.5, "hold": 1.9,
             "hook": ["OBJECTIVE 2", "GRAB THE GOLDEN CROP"], "chase_music": True,
             "sfx": [("RarePellet_pickup.mp3", 1.2, 0.8)], "lines": [
                ("bessie_7.3b", "Objective two: find the golden crop. Grab it, and the robots turn blue and run.", 0.3)]},
            {"image": "stills/7.3b_board.png", "use": 10.2, "push": 0.16, "hook": ["OBJECTIVE 3", "USE THE TUNNELS"],
             "lines": [
                ("bessie_7.3c", "Objective three: the tunnels on the edges take you to the other side. Use them.", 0.3),
                ("bessie_7.3d", "And watch the factory. That's where they come from.", 6.6)]},
            {"image": "stills/7.4_map.png", "use": 9.6, "push": 0.06, "hook": ["7 WORLDS"], "caption_y": 1690, "lines": [
                ("bessie_7.4", "Four fields to start. Three farms beyond the hills.", 0.3),
                ("cluck_7.4", "Frostbite Garden. Golden Sunset. Harvest Moon!", 4.9)]},
            {"file": "ep07_7.5_huddle.mp4", "use": 5.0, "hold": 0.6, "hook": ["NEXT:", "INTO THE MAZES"],
             "hook_at": 3.0, "lines": [
                ("cluck_7.5", "FARM FURY!", 1.4),
                ("bessie_7.5solo", "", 1.435),
                ("percy_7.5", "", 1.47),
                ("woolly_7.5", "", 1.505),
                ("ducky_7.5", "", 1.54),
                ("horace_7.5", "", 1.575),
                ("gerald_7.5", "", 1.61),
                ("billy_7.5", "", 1.645)]},
        ],
    },
    # Ep 8 (2026-11-03): Into the Mazes, one world per shot, each world stamped by name. Corn Field reuses Ep 5's
    # Cluck clip and the golden-crop beat reuses Ep 6's line-up; the six other worlds are new clips started from
    # stills that used the game's own world backdrops as references. Ends on the eight at dawn (a still).
    8: {
        "name": "ep08_into_the_mazes",
        "end_card": "arcade",   # about Arcade's mazes/combos, so the end card points at Arcade only
        "clip_dir": VIDEO_DIR / "Ep08_Clips",
        "music": THEME,
        "hook": ["INTO THE MAZES"],
        "shots": [
            {"path": VIDEO_DIR / "Ep05_Clips/ep05_6.3_cluck.mp4", "use": 5.0, "hook": ["INTO THE MAZES", "CORN FIELD"],
             "sfx": [("Clucky_abiltiy.mp3", 0.4, 0.8)], "lines": [
                ("cluck_8.1", "Corn Field. MY turf.", 2.6)]},
            {"file": "ep08_8.2_percy.mp4", "use": 5.0, "hook": ["VEGETABLE PATCH"], "chase_music": True,
             "sfx": [("Percy_ability.mp3", 0.3, 0.8)], "lines": [
                ("percy_6.5", "Roll with it!", 3.3)]},
            {"file": "ep08_8.3_horace.mp4", "use": 5.0, "hook": ["ORCHARD"],
             "sfx": [("Horace_ability.mp3", 0.6, 0.8)], "lines": [
                ("horace_6.8", "Ringer!", 3.6)]},
            {"file": "ep08_8.4_woolly.mp4", "use": 5.0, "hold": 0.3, "hook": ["WHEAT FIELD"], "lines": [
                ("woolly_8.4", "Which one's the real me? …Me neither.", 1.0)]},
            {"file": "ep08_8.5_ducky.mp4", "use": 5.0, "hold": 0.2, "hook": ["FROSTBITE GARDEN"],
             "sfx": [("DuckyTeleport.mp3", 0.3, 0.8)], "lines": [
                ("ducky_8.5", "Ice, ice, ducky.", 2.6)]},
            {"file": "ep08_8.6_billy.mp4", "use": 5.0, "hook": ["GOLDEN SUNSET"],
             "sfx": [("billy_ability.mp3", 0.6, 0.7)], "lines": [
                ("billy_8.6", "Incoming! MUD!", 0.4)]},
            {"file": "ep08_8.7_gerald_bessie.mp4", "use": 5.0, "hold": 0.4, "hook": ["HARVEST MOON"],
             "sfx": [("Bessie-ability.mp3", 0.8, 0.8), ("Gerald_ability.mp3", 1.0, 0.5)], "lines": [
                ("bessie_8.7", "Harvest Moon.", 0.3),
                ("gerald_8.7", "And I'm STILL mad.", 2.9)]},
            {"path": VIDEO_DIR / "Ep06_Clips/ep06_4.6_lineup.mp4", "skip": 2.0, "use": 5.0, "hold": 0.4,
             "sfx": [("RarePellet_pickup.mp3", 0.5, 0.8)], "lines": [
                ("cluck_8.8", "Golden crop! RUN, robots, RUN!", 0.6)]},
            {"image": "stills/8.9_dawn.png", "use": 7.2, "push": 0.1, "hook": ["NEXT:", "COMBO CHAOS"], "hook_at": 5.2,
             "lines": [
                ("bessie_8.9a", "We took back the corn that night.", 0.4),
                ("cluck_8.9", "But the Combine's still out there…", 2.7),
                ("bessie_8.9b", "Then so are we.", 5.4)]},
        ],
    },
    # Ep 9 (2026-11-03): Combo Chaos. No new Kling jobs: each combo is two of Ep 5's reveal clips cut back to back
    # (the tag-out, then the tag-in), the pair named in the hook text, then the game's own combo banner popping on
    # with its combo sound. Iron Stampede uses Ep 8's Gerald and Bessie clip; Full Fury the Ep 7 huddle.
    9: {
        "name": "ep09_combo_chaos",
        "end_card": "arcade",   # about Arcade's mazes/combos, so the end card points at Arcade only
        "clip_dir": VIDEO_DIR / "Ep05_Clips",
        "music": THEME,
        "hook": ["COMBO", "CHAOS"],
        "shots": [
            {"file": "ep05_6.2_circle.mp4", "use": 3.0, "hook": True, "lines": []},
            {"file": "ep05_6.3_cluck.mp4", "skip": 0.2, "use": 2.0, "hook": ["CLUCK + WOOLLY"], "chase_music": True,
             "sfx": [("Clucky_abiltiy.mp3", 0.2, 0.7)], "lines": []},
            {"file": "ep05_6.6_woolly.mp4", "skip": 1.0, "use": 4.0, "banner": ("Combo_Featherstorm.png", 1.0, 2.6),
             "lines": []},
            {"file": "ep05_6.4_bessie.mp4", "skip": 0.6, "use": 2.2, "hook": ["BESSIE + PERCY"],
             "sfx": [("Bessie-ability.mp3", 0.4, 0.8)], "lines": []},
            {"file": "ep05_6.5_percy.mp4", "skip": 1.0, "use": 4.0, "banner": ("Combo_EarthquakeRoll.png", 1.0, 2.6),
             "sfx": [("Percy_ability.mp3", 0.1, 0.7)], "lines": []},
            {"path": VIDEO_DIR / "Ep08_Clips/ep08_8.7_gerald_bessie.mp4", "use": 5.0, "hook": ["BESSIE + GERALD"],
             "banner": ("Combo_IronStampede.png", 2.2, 2.4),
             "sfx": [("Bessie-ability.mp3", 0.8, 0.8), ("Gerald_ability.mp3", 1.0, 0.5)], "lines": []},
            {"file": "ep05_6.10_billy.mp4", "skip": 0.6, "use": 2.2, "hook": ["BILLY + HORACE"],
             "sfx": [("billy_ability.mp3", 0.3, 0.7)], "lines": []},
            {"file": "ep05_6.8_horace.mp4", "skip": 0.6, "use": 4.0, "banner": ("Combo_CrossFire.png", 1.2, 2.6),
             "sfx": [("Horace_ability.mp3", 0.2, 0.7)], "lines": []},
            {"path": VIDEO_DIR / "Ep07_Clips/ep07_7.5_huddle.mp4", "use": 5.0, "hold": 1.4,
             "hook": ["5 ANIMALS, 1 MAZE"], "banner": ("Combo_FullFury.png", 2.6, 3.6), "lines": [
                ("cluck_9.5", "Swap. Combo. FURY!", 0.4)]},
        ],
    },
    # Ep 10 (2026-11-15): The March, the bridge from Arcade to Stampede and Chapter 2's opener. Continues straight
    # from Ep 8's last still (the eight on the barn roof at dawn): the ship leaves, the Combine reports to the
    # Overlord (a silhouette, never a full design), Bessie lays out the six lands on a map built from Stampede's
    # own world badges (make_stampede_map.py), then the side-on daylight "how to play": run and jump, pick your
    # animal, every level hides a secret only one animal can reach. Music goes from the Arcade theme to Stampede's
    # Meadow Ruins track as the march begins. End card: the default two-game card (it bridges both games).
    # Robot lines: ElevenLabs takes through robot_fx.py (the Combine's 10.2 uses a lighter per-line effect).
    10: {
        "name": "ep10_the_march",
        "cannonfire": True,   # Stampede era: the opener shows Cannonfire too
        "clip_dir": VIDEO_DIR / "Ep10_Clips",
        "music": THEME,
        "chase_track": Path(r"C:\Users\Personel\Desktop\FarmFury_Stampede\Assets\_Project\Audio\Music\MeadowRuins.mp3"),
        "hook": ["CHAPTER 2", "STAMPEDE"],
        "shots": [
            {"file": "ep10_10.1_liftoff.mp4", "skip": 0.6, "use": 4.4, "hold": 1.5, "hook": True, "hook_seconds": 2.6,
             "sfx": [("RobotSpawn.mp3", 0.3, 0.6)], "lines": [
                ("cluck_10.1", "They're running away!", 0.4),
                ("bessie_10.1", "No, Clucky. They're going home.", 2.6)]},
            {"image": "stills/10.2_overlord.png", "use": 7.6, "push": 0.14, "hook": ["THE ROBOT", "OVERLORD"],
             "hook_at": 4.4, "sfx": [("RobotSpawn.mp3", 0.2, 0.5)], "lines": [
                ("robot_combine_10.2", "Overlord. The farm… fought back.", 0.3),
                ("robot_overlord_10.2", "Then bring me the farm.", 4.6)]},
            {"image": "stills/10.3_map.png", "use": 10.4, "push": 0.06, "hook": ["6 LANDS"], "caption_y": 1690, "lines": [
                ("bessie_10.3", "Six lands between us and their Mothership.", 0.3),
                ("cluck_10.3", "Meadow, Tundra, Watermill, Sky, Sunken City… Mothership!", 3.7)]},
            {"file": "ep10_10.4_run.mp4", "skip": 0.4, "use": 4.6, "hold": 0.6, "chase_music": True,
             "hook": ["THIS TIME,", "WE MARCH"], "hook_at": 2.6,
             "sfx": [("CornPickup.mp3", 2.2, 0.5)], "lines": [
                ("bessie_10.4", "No more sneaking around at night. This time, we march.", 0.4)]},
            {"image": "stills/10.5_signpost.png", "use": 6.4, "push": 0.1, "hook": ["PICK YOUR ANIMAL"], "caption_y": 640, "lines": [
                ("bessie_10.5", "Before every run, you pick who goes.", 0.3),
                ("cluck_10.5", "Pick me! Pick ME!", 3.9)]},
            {"file": "ep10_10.6a_bessie.mp4", "skip": 0.4, "use": 4.6, "hold": 0.4,
             "hook": ["EVERY LEVEL", "HAS A SECRET"], "sfx": [("Bessie-ability.mp3", 1.2, 0.9)], "lines": [
                ("bessie_10.6", "Every land hides a secret only one of us can reach.", 0.3)]},
            {"file": "ep10_10.6b_woolly.mp4", "skip": 0.4, "use": 4.6, "hold": 0.4,
             "sfx": [("RarePellet_pickup.mp3", 2.4, 0.7)], "lines": [
                ("woolly_10.6", "Ooh, up here!", 0.4),
                ("cluck_10.6", "So bring the right animal!", 2.7)]},
            {"file": "ep10_10.7_stampede.mp4", "skip": 0.4, "use": 4.6, "hold": 0.8, "hook": ["STAMPEDE!"],
             "hook_seconds": 2.4, "lines": [
                ("cluck_10.7", "STAMPEDE!", 0.5), ("bessie_10.7", "", 0.535), ("percy_10.7", "", 0.57),
                ("woolly_10.7", "", 0.605), ("ducky_10.7", "", 0.64), ("horace_10.7", "", 0.675),
                ("gerald_10.7", "", 0.71), ("billy_10.7", "", 0.745)]},
            {"image": "stills/10.7_horizon.png", "use": 3.0, "push": 0.08, "hook": ["NEXT:", "NEW MOVES"], "lines": []},
        ],
    },
    # Ep 11 (2026-11-22): New Moves, one power per animal, each stamped like Ep 6's wanted posters. Three new Kling clips
    # (Ep11_Clips/jobs.txt: Cluck's Egg Launch, Woolly's Cloud Step, the crystal apple); Bessie reuses Ep 10's floor
    # crack, Percy/Ducky/Horace/Gerald/Billy their Ep 5 reveal clips (Stampede's powers look the same). 11.0 reuses
    # Ep 10's signpost still.
    11: {
        "name": "ep11_new_moves",
        "cannonfire": True,
        "website_only": True,   # end card: website only, no store badges (2026-11-26)
        "clip_dir": VIDEO_DIR / "Ep11_Clips",
        "music": THEME,
        "chase_track": Path(r"C:\Users\Personel\Desktop\FarmFury_Stampede\Assets\_Project\Audio\Music\MeadowRuins.mp3"),
        "hook": ["NEW", "MOVES"],
        "shots": [
            {"image": str(VIDEO_DIR / "Ep10_Clips/stills/10.5_signpost.png"),
             "use": 5.0, "push": 0.1, "hook": True, "hook_seconds": 2.6, "lines": [
                ("bessie_11.0", "Out here, you don't stand still. Your power works on the run.", 0.3)]},
            {"file": "ep11_11.1_cluck.mp4", "use": 5.0, "chase_music": True, "hook": ["CLUCK", "EGG LAUNCH"],
             "sfx": [("Clucky_abiltiy.mp3", 1.0, 0.8), ("Robot_damage.mp3", 1.6, 0.6)], "lines": [
                ("cluck_11.1", "Egg Launch! High, low, in the air!", 0.4)]},
            {"path": VIDEO_DIR / "Ep10_Clips/ep10_10.6a_bessie.mp4", "skip": 0.4, "use": 4.6, "hold": 0.4,
             "hook": ["BESSIE", "GROUND POUND"], "sfx": [("Bessie-ability.mp3", 1.2, 0.9)], "lines": [
                ("bessie_11.2", "Ground Pound. Floors crack. Robots wobble.", 0.3)]},
            {"path": VIDEO_DIR / "Ep05_Clips/ep05_6.5_percy.mp4", "use": 4.0, "hook": ["PERCY", "ROLL DASH"],
             "sfx": [("Percy_ability.mp3", 0.3, 0.8)], "lines": [("percy_11.3", "Roll Dash! Mind your toes!", 0.8)]},
            {"file": "ep11_11.4_woolly.mp4", "use": 5.0, "hook": ["WOOLLY", "CLOUD STEP"], "lines": [
                ("woolly_11.4", "Cloud Step. One step more than you've got.", 0.5)]},
            {"path": VIDEO_DIR / "Ep05_Clips/ep05_6.7_ducky.mp4", "use": 4.0, "hook": ["DUCKY", "WATER SPOUT"],
             "sfx": [("DuckyTeleport.mp3", 0.3, 0.8)], "lines": [("ducky_11.5", "Water Spout. Surf's up, dude.", 0.8)]},
            {"path": VIDEO_DIR / "Ep05_Clips/ep05_6.8_horace.mp4", "use": 4.0, "hook": ["HORACE", "HORSESHOE THROW"],
             "sfx": [("Horace_ability.mp3", 0.8, 0.8)], "lines": [("horace_11.6", "Horseshoe, coming in high!", 0.7)]},
            {"path": VIDEO_DIR / "Ep05_Clips/ep05_6.9_gerald.mp4", "use": 4.5, "hook": ["GERALD", "FEATHER BLOW"],
             "sfx": [("Gerald_ability.mp3", 1.6, 0.6)], "lines": [("gerald_11.7", "Feather Blow. And I'm STILL mad.", 0.5)]},
            {"path": VIDEO_DIR / "Ep05_Clips/ep05_6.10_billy.mp4", "use": 5.0, "hook": ["BILLY", "MUD SLING"],
             "sfx": [("billy_ability.mp3", 0.9, 0.7)], "lines": [("billy_11.8", "Mud Sling! …Watch your step.", 0.4)]},
            {"file": "ep11_11.9_apple.mp4", "use": 5.0, "hold": 1.0, "hook": ["NEXT:", "SIX LANDS"], "hook_at": 3.4,
             "hook_seconds": 2.4, "sfx": [("RarePellet_pickup.mp3", 1.0, 0.8)], "lines": [
                ("cluck_11.9", "Find a crystal apple…", 0.3),
                ("bessie_11.9", "…and another friend joins the stampede.", 2.4)]},
        ],
    },
    # Ep 12 (2026-12-13): Six Lands, the side-on montage. One Kling clip per territory (still from the world's own
    # Stampede backdrop + the animal's approved Ep 5 / Ep 11 still, then 5 s video; Ep12_Clips/jobs.txt), each stamped
    # with its land like Ep 8's mazes. 12.7 (the eight at the Mothership door) is a still with a slow push.
    12: {
        "name": "ep12_six_lands",
        "cannonfire": True,
        "website_only": True,   # same end card as Ep 11
        "clip_dir": VIDEO_DIR / "Ep12_Clips",
        "music": THEME,
        "chase_track": Path(r"C:\Users\Personel\Desktop\FarmFury_Stampede\Assets\_Project\Audio\Music\MeadowRuins.mp3"),
        "hook": ["SIX", "LANDS"],
        "shots": [
            {"file": "ep12_12.1_meadow.mp4", "use": 5.0, "chase_music": True, "hook": ["1", "MEADOW RUINS"],
             "hook_seconds": 2.6, "sfx": [("Clucky_abiltiy.mp3", 1.6, 0.8), ("Robot_damage.mp3", 2.4, 0.6)], "lines": [
                ("cluck_12.1", "Meadow Ruins. Easy! …Mostly.", 0.4)]},
            {"file": "ep12_12.2_tundra.mp4", "use": 5.0, "hook": ["2", "FROZEN TUNDRA"],
             "sfx": [("Percy_ability.mp3", 0.6, 0.8)], "lines": [("percy_12.2", "Ice. Is. SLIPPERY!", 0.6)]},
            {"file": "ep12_12.3_watermill.mp4", "use": 5.0, "hook": ["3", "WATERMILL VILLAGE"],
             "sfx": [("billy_ability.mp3", 2.2, 0.7)], "lines": [
                ("billy_12.3", "Fish robots. Of course there are fish robots.", 0.4)]},
            {"file": "ep12_12.4_sky.mp4", "use": 5.0, "hook": ["4", "SKY ISLANDS"], "lines": [
                ("woolly_12.4", "Don't look down. Okay, I looked.", 0.5)]},
            {"file": "ep12_12.5_sunken.mp4", "use": 5.0, "hook": ["5", "SUNKEN CITY"],
             "sfx": [("DuckyTeleport.mp3", 2.0, 0.8)], "lines": [("ducky_12.5", "Finally. A level for ducks.", 0.6)]},
            {"file": "ep12_12.6_mothership.mp4", "use": 5.0, "hold": 0.4, "hook": ["6", "ROBOT MOTHERSHIP"],
             "sfx": [("Horace_ability.mp3", 0.8, 0.7)], "lines": [
                ("gerald_12.6", "Nobody said there'd be FLOATING.", 1.4)]},
            {"image": "stills/12.7_door.png", "use": 7.4, "push": 0.12, "hook": ["NEXT:", "THE BOSSES"], "hook_at": 4.4,
             "hook_seconds": 2.6, "sfx": [("RobotSpawn.mp3", 0.2, 0.5)], "lines": [
                ("bessie_12.7", "Six lands. One door left.", 0.3),
                ("cluck_12.7", "And something big behind it…", 3.7)]},
        ],
    },
    # Ep 13 "The Bosses" (2026-12-13): wanted posters for the bosses (Kling stills + Kling 3.0 Turbo clips in
    # Ep13_Clips, see jobs.txt), Bessie's one rule, the Overlord waking, the three paid worlds, and the 13.10 bridge to
    # Chapter 3. 13.1 / 13.2 open on their still (a slow push) for Bessie's line, then the clip from that same frame.
    # Boss lines through robot_fx.py (commander / stormbaron / deepdredger / overlord). robot_overlord_13.10 is a
    # Windows TTS placeholder until an ElevenLabs take exists.
    13: {
        "name": "ep13_the_bosses",
        "cannonfire": True,
        "website_only": True,   # same end card as Eps 11-12
        "clip_dir": VIDEO_DIR / "Ep13_Clips",
        "music": THEME,
        "chase_track": Path(r"C:\Users\Personel\Desktop\FarmFury_Stampede\Assets\_Project\Audio\Music\Mothership.mp3"),
        "hook": ["THE", "BOSSES"],
        "shots": [
            {"image": "stills/13.1_posters.png", "use": 5.2, "push": 0.05, "hook": True, "hook_seconds": 2.6, "lines": [
                ("bessie_13.1", "Every land has a boss. Each one takes three good bonks.", 0.2)]},
            {"file": "ep13_13.1_posters.mp4", "use": 4.8, "lines": [
                ("cluck_13.1", "Stomp it, roll it, pound it, horseshoe it!", 0.3)]},
            {"image": "stills/13.2_commander.png", "use": 4.4, "push": 0.06, "chase_music": True,
             "hook": ["COMMANDER", "MEADOW RUINS"], "sfx": [("RobotSpawn.mp3", 0.1, 0.5)], "lines": [
                ("bessie_13.2", "The Commander. Calls for backup. Every time.", 0.2)]},
            {"file": "ep13_13.2_commander.mp4", "use": 5.0, "lines": [
                ("robot_commander_13.2", "Reinforcements! RE-IN-FORCE-MENTS!", 0.4)]},
            {"file": "ep13_13.3_stormbaron.mp4", "use": 5.0, "hold": 0.2, "hook": ["STORM BARON", "SKY ISLANDS"], "lines": [
                ("robot_stormbaron_13.3", "Feeling… a little breezy?", 0.3),
                ("woolly_13.3", "My HAIR!", 3.1)]},
            {"file": "ep13_13.4_dredger.mp4", "use": 5.0, "hold": 0.8, "hook": ["DEEP DREDGER", "SUNKEN CITY"], "lines": [
                ("robot_deepdredger_13.4", "Everything down here… is MINE.", 0.2),
                ("ducky_13.4", "Dude. Rude.", 3.6)]},
            {"file": "ep13_13.5_bonk.mp4", "use": 5.0, "hold": 0.3, "hook": ["3 HITS.", "YOU'VE GOT THIS."], "hook_at": 1.6,
             "sfx": [("Bessie-ability.mp3", 0.3, 0.8), ("Percy_ability.mp3", 1.6, 0.7), ("Robot_damage.mp3", 3.4, 0.6)],
             "lines": [("bessie_13.5", "Hit it. Let it wobble. Hit it again.", 0.5)]},
            {"file": "ep13_13.6_overlord.mp4", "use": 5.0, "hold": 0.4, "hook": ["THE ROBOT", "OVERLORD"], "hook_at": 2.4,
             "lines": [("robot_overlord_13.6", "Little farm animals. Come… and try.", 0.5)]},
            {"image": "stills/13.7_paidworlds.png", "use": 6.8, "push": 0.1,
             "hook": ["DUSTBOWL CANYON", "HARVEST FAIRGROUND", "CROP FACTORY"], "hook_at": 2.6, "hook_seconds": 4.0,
             "lines": [("cluck_13.7", "And after the Mothership?", 0.3),
                       ("bessie_13.7", "Three more. The Overlord's last hideouts.", 2.6)]},
            {"file": "ep13_13.10_walls.mp4", "use": 5.0, "hold": 2.8, "hook": ["NEXT:", "CHAPTER 3"], "hook_at": 5.4,
             "hook_seconds": 2.4, "sfx": [("RobotSpawn.mp3", 0.2, 0.4)], "lines": [
                ("robot_overlord_13.10", "They run through everything. Then we will build... WALLS.", 0.3)]},
        ],
    },
    # Singles (2026-11-03): the standalone Kling character clips, now with the franchise opener, captions and the
    # two-game end card like the episodes. Render with --episode <key> (gs, rc, cc). The square/landscape
    # clips are "fit" (whole picture on a blurred copy); "skip" cuts the ~1s reference sprite each square clip opens
    # on. Line times = the voice script's "At" minus skip. Lines not recorded yet are skipped until they are.
    # (Victory Dance, Bell Boogie and Egg Drop already exist as narrated videos in Video/Narrated; those are
    # wrapped with --wrap instead, see wrap_video.)
    "gs": {
        "name": "single_bessie_ground_slam",
        "clip_dir": VIDEO_DIR,
        "music": THEME,
        "hook": ["BESSIE'S", "GROUND SLAM!"],
        "shots": [
            {"file": "GroundSlam.mp4", "skip": 1.45, "use": 8.55, "hold": 0.8, "fit": True, "hook": True,
             "hook_seconds": 2.6, "sfx": [("Bessie-ability.mp3", 1.0, 0.9)], "lines": [
                ("bessie_gs1", "GROUND... SLAM!", 0.5),
                # cluck_gs2 ("Whoa! Did the whole farm just jump?") goes at 3.0 once re-recorded: the first take
                # (2026-11-03) was the ground-rule line instead.
                ("bessie_gs1_6.4", "Now that's what I call a ground rule.", 5.2)]},
        ],
    },
    "rc": {
        "name": "single_robot_celebration",
        "clip_dir": VIDEO_DIR / "Singles",
        "music": THEME,
        "hook": ["THE ROBOTS ARE", "CELEBRATING..."],
        "shots": [
            # Robot_Celebration.mp4 is on green screen; make_singles_prep.py keys it onto the Corn Field backdrop.
            {"file": "robot_celebration_keyed.mp4", "use": 4.0, "hold": 2.6, "fit": True, "hook": True,
             "hook_seconds": 3.0, "sfx": [("RobotSpawn.mp3", 0.3, 0.7)], "lines": [
                ("robot_harvester_rc1", "Crops collected. Celebration mode... ON.", 0.6),
                ("cluck_rc2", "Not for long.", 4.7)]},
        ],
    },
    "cc": {
        "name": "single_cluck_celebration",
        "clip_dir": VIDEO_DIR,
        "music": THEME,
        "hook": ["CLUCK'S", "BIG DAY!"],
        "shots": [
            # July clip: an older Cluck design, with a Kling watermark bottom-right (cropped off).
            {"file": "Cluck_Celebration.mp4", "use": 4.0, "hold": 1.6, "fit": True, "crop": (0.04, 0.0, 0.9, 0.9),
             "hook": True, "hook_seconds": 2.6, "lines": [
                ("cluck_cc1", "We did it! Every crop's home safe!", 0.5)]},
        ],
    },
    # Cosmetics shorts (2026-11-06): the Shop's hats/trails and machine skins. One 4 s Kling clip per item
    # (Cosmetics_Clips/jobs.txt, 198 credits), music only, the Shop's own category banners popped on like the combo
    # banners. Arcade-only end card (these items are in Arcade). The real in-game footage of each item (recorded in
    # the Editor) is still to be added as a "gameplay" shot before the end card.
    # Three cosmetics shorts (split 2026-11-15): Hats & Caps, Trails, Machines. Order per the user: opener > the
    # Shop's category banner on its own scene (make_banner_cards.py, popped on with the combo sound) > the videos,
    # each named by a hook stamp > end card. Narration lines <character>_c1..c4 / _m1..m3 (skipped until recorded).
    "hats": {
        "name": "single_cosmetics_hats",
        "end_card": "arcade",
        "clip_dir": VIDEO_DIR / "Cosmetics_Clips",
        "music": THEME,
        "hook": ["HATS & CAPS"],
        "shots": [
            {"image": "stills/card_hats.png", "use": 3.2, "push": 0.06, "sfx": [("Combo.mp3", 0.1, 0.8)], "lines": [
                ("cluck_c1", "Ooh! Who wants a makeover?", 0.3)]},
            {"file": "c1_bessie_cowboy.mp4", "use": 4.0, "hold": 0.3, "hook": ["COWBOY HAT"], "hook_at": 0.2, "lines": [
                ("bessie_c1", "Howdy, partner.", 0.6)]},
            {"file": "c2_cluck_crown.mp4", "use": 4.0, "hold": 0.6, "hook": ["THE CROWN"], "hook_at": 0.2,
             "sfx": [("RarePellet_pickup.mp3", 0.4, 0.6)], "lines": [
                ("cluck_c2", "Bow down. Queen Clucky is here!", 0.6)]},
        ],
    },
    "trails": {
        "name": "single_cosmetics_trails",
        "end_card": "arcade",
        "clip_dir": VIDEO_DIR / "Cosmetics_Clips",
        "music": THEME,
        "hook": ["TRAILS"],
        "shots": [
            {"image": "stills/card_trails.png", "use": 2.0, "push": 0.06, "sfx": [("Combo.mp3", 0.1, 0.8)], "lines": []},
            {"file": "c3_percy_ribbon.mp4", "use": 4.0, "hold": 0.4, "hook": ["RAINBOW RIBBON"], "hook_at": 0.2,
             "lines": [("percy_c3", "Rainbow Ribbon! Wheee!", 0.5)]},
            {"file": "c4_ducky_bubbles.mp4", "use": 4.0, "hold": 0.6, "hook": ["BUBBLES TRAIL"], "hook_at": 0.2,
             "lines": [("ducky_c4", "Bubbles, dude. Totally chill.", 0.6)]},
        ],
    },
    "machines": {
        "name": "single_cosmetics_machines",
        "end_card": "arcade",
        "clip_dir": VIDEO_DIR / "Cosmetics_Clips",
        "music": THEME,
        "hook": ["MACHINES"],
        "shots": [
            {"image": "stills/card_machines.png", "use": 2.0, "push": 0.06, "sfx": [("Combo.mp3", 0.1, 0.8)], "lines": []},
            {"file": "m1_cluck_tractor.mp4", "use": 4.0, "hold": 0.4, "hook": ["TRACTOR"], "hook_at": 0.2, "lines": [
                ("cluck_m1", "Beep beep! Clucky's driving!", 0.4)]},
            {"file": "m2_bessie_tanker.mp4", "use": 4.0, "hold": 0.4, "hook": ["MILK TANKER"], "hook_at": 0.2, "lines": [
                ("bessie_m2", "Milk delivery! Coming through!", 0.5)]},
            {"file": "m3_horace_baler.mp4", "use": 4.0, "hold": 0.4, "hook": ["HAY BALER"], "hook_at": 0.2, "lines": [
                ("horace_m3", "Hay there! Need a lift?", 0.5)]},
        ],
    },
}


# The Scout Reviews (Arcade, 2026-11-15): the Scout "reviews" Farm Fury: Arcade and hates it, Bessie corrects him.
# Script: Video/FarmFury_Arcade/Robot_Reviews/Robot_Reviews_Arcade_Script.md. Render with --episode rv1..rv5.
# Picture: 5 Kling "reviewer desk" stills + 2 clips (freeze, glitch) in RV_DIR, the Scout's Ep 6 clip, story clips,
# and clean gameplay cut straight from the recording sessions (no short overlays). Graphics (title card, rating
# stamps, facts card, Daily Challenge and combo cards) from make_review_cards.py. Scout lines through robot_fx.py
# (light SCOUT_REVIEW_FX). Music runs under everything (music_through); the end card has the chorus but not
# Bessie's E.1, since each review already ends on Bessie.
RV_DIR = VIDEO_DIR / "FarmFury_Arcade" / "Robot_Reviews" / "clips"
RV_CARDS = RV_DIR / "cards"
_SESS = HERE.parent / "content-pipeline" / "sessions"
S1, S2 = _SESS / "20260924-170129" / "video.mp4", _SESS / "20261001-150832" / "video.mp4"
VP, OR = _SESS / "20261105-204640" / "video.mp4", _SESS / "20261106-192320" / "video.mp4"
SCOUT_CLIP = VIDEO_DIR / "Ep06_Clips" / "ep06_4.2_scout.mp4"
BESSIE_A = VIDEO_DIR / "Ep05_Clips" / "ep05_6.4_bessie.mp4"
BESSIE_B = VIDEO_DIR / "Ep07_Clips" / "ep07_7.1_bessie.mp4"
BESSIE_C = VIDEO_DIR / "Ep04_Clips" / "ep04_4.3_bessie.mp4"


def _sc(n, text, at=0.3):
    return (f"robot_scout_rv{n}", text, at)


def _be(n, text, at=0.3):
    return (f"bessie_rv{n}", text, at)


def _title(n):
    return (RV_CARDS / f"title_rv{n}.png", 0.15, 3.2, 330, 900)


def _stamp(name, at, secs):
    return (RV_CARDS / f"{name}.png", at, secs, 880, 780)


def _gp(src, start, use, hook=None, lines=()):
    shot = {"gameplay": (start, use), "src": src, "lines": list(lines)}
    if hook:
        shot.update({"hook": [hook], "hook_at": 0.1, "hook_seconds": use - 0.5})
    return shot


def _review(n, title, shots):
    # Ends on the three-game card (Arcade, Stampede, Cannonfire) since 2026-11-22, like the Stampede season.
    return {"name": f"scout_review_{n:02d}", "cannonfire": True, "end_line": False, "clip_dir": RV_DIR,
            "music": THEME, "music_through": True, "hook": ["THE SCOUT", "REVIEWS"], "shots": shots}


EPISODES.update({
    "rv1": _review(1, "A Robot Reviews Farm Fury: Arcade", [
        {"image": "stills/rv1_smug.png", "use": 9.6, "push": 0.08, "banner": _title(1), "lines": [
            _sc("1.1", "Greetings, organics. I am the Scout. Today I review Farm Fury: Arcade. Spoiler... I hate it.")]},
        _gp(S2, 157.5, 6.6, lines=[_sc("1.2", "You are a farm animal. You are in a maze. At night. You collect every crop.", 0.2)]),
        _gp(S2, 113.0, 5.9, lines=[_sc("1.3", "We robots try to catch you. That is the whole point. That is OUR point.", 0.2)]),
        _gp(S2, 163.5, 4.4, lines=[_sc("1.4", "Two minutes on the clock. Clear the maze and you earn up to three stars.", 0.2)]),
        {"path": VIDEO_DIR / "Ep06_Clips/ep06_4.6_lineup.mp4", "skip": 1.5, "use": 5.0, "hold": 1.9,
         "sfx": [("RarePellet_pickup.mp3", 1.2, 0.7)], "lines": [
            _sc("1.5", "Then an animal grabs a glowing power crop... and suddenly WE are the ones running. Unacceptable.")]},
        {"path": SCOUT_CLIP, "use": 5.0, "hold": 2.0, "banner": _stamp("stamp_1bolt", 2.4, 4.4),
         "sfx": [("Bessie-ability.mp3", 2.4, 0.6)], "lines": [
            _sc("1.6", "Rating: one bolt out of five. Too fast. Too fun. Too many chickens.", 0.2)]},
        {"path": BESSIE_A, "use": 4.0, "hold": 0.8, "lines": [
            _be("1.7", "Don't listen to him. It's free. Come help us out.")]},
    ]),
    "rv2": _review(2, "A Robot Rates the Farm Fury Animals", [
        {"image": "stills/rv2_weary.png", "use": 8.9, "push": 0.08, "banner": _title(2), "lines": [
            _sc("2.1", "Review two. The animals. There are EIGHT of them. I counted. Twice.")]},
        _gp(S1, 205.0, 5.9, "CLUCK", [_sc("2.2", "Cluck drops eggs. We walk into them. Every. Single. Time.", 0.2)]),
        _gp(S2, 266.5, 4.3, "BESSIE", [_sc("2.3", "Bessie stamps the ground, and the whole maze shakes.", 0.2)]),
        _gp(OR, 238.0, 6.0, "PERCY", [_sc("2.4", "Percy rolls into a ball. Rolling is not a strategy... apparently it is.", 0.2)]),
        _gp(S2, 211.5, 5.9, "WOOLLY", [_sc("2.5", "Woolly makes copies of herself. Now there are three. Do you see my problem?", 0.2)]),
        _gp(S2, 352.0, 5.3, "DUCKY", [_sc("2.6", "Ducky skips straight across the water. Robots do not swim.", 0.2)]),
        _gp(VP, 278.6, 2.4, "HORACE", [_sc("2.7", "Horace throws horseshoes. Gerald fires feathers. And Billy flings MUD. Mud! On a robot!", 0.2)]),
        _gp(OR, 527.0, 2.2, "GERALD"),
        _gp(OR, 644.5, 2.9, "BILLY"),
        {"path": VIDEO_DIR / "Ep04_Clips/ep04_4.1_meeting.mp4", "use": 8.0, "hold": 1.6,
         "banner": _stamp("stamp_1half", 6.2, 3.2), "sfx": [("Bessie-ability.mp3", 6.2, 0.6)], "lines": [
            _sc("2.8", "You start with Cluck and Bessie, and unlock the rest as you play. Rating: one bolt. Fine. One and a half.")]},
        {"path": BESSIE_A, "skip": 1.0, "use": 3.4, "lines": [_be("2.9", "Which one's your favourite? Tell us.")]},
    ]),
    "rv3": _review(3, "A Robot Explores Every Farm Fury World", [
        {"image": "stills/rv3_proud.png", "use": 5.0, "push": 0.08, "banner": _title(3), "lines": [
            _sc("3.1", "Review three. The worlds. I scanned all seven.")]},
        _gp(S2, 157.5, 2.5, "CORN FIELD", [_sc("3.2", "Corn Field. Vegetable Patch. Orchard. Wheat Field. One hundred levels... all free. Who approved this?", 0.2)]),
        _gp(VP, 205.0, 2.5, "VEGETABLE PATCH"),
        _gp(OR, 53.0, 2.5, "ORCHARD"),
        {"path": VIDEO_DIR / "Ep08_Clips/ep08_8.4_woolly.mp4", "skip": 1.2, "use": 3.2, "hook": ["WHEAT FIELD"], "hook_at": 0.1,
         "hook_seconds": 2.6, "lines": []},
        {"image": VIDEO_DIR / "Ep07_Clips/stills/7.4_map.png", "use": 8.4, "push": 0.06, "hook": ["+3 EXTRA WORLDS"],
         "hook_at": 0.2, "caption_y": 1690, "lines": [
            _sc("3.3", "Then Frozen Garden, Golden Sunset and Harvest Moon. Seventy-five more levels, as extra worlds.")]},
        {"image": VIDEO_DIR / "Ep07_Clips/stills/7.3b_board.png", "use": 6.6, "push": 0.08, "hook": ["WARP TUNNELS"],
         "hook_at": 0.2, "lines": [
            _sc("3.4", "Every maze has warp tunnels. In one side, out the other. I find this deeply rude.")]},
        {"image": RV_CARDS / "card_daily.png", "use": 8.9, "push": 0.06, "sfx": [("Combo.mp3", 0.1, 0.6)], "lines": [
            _sc("3.5", "And there is a Daily Challenge. A new one. Every. Day. Do they never rest?")]},
        {"path": SCOUT_CLIP, "use": 5.0, "hold": 0.9, "banner": _stamp("stamp_1bolt", 1.8, 4.0),
         "sfx": [("Bessie-ability.mp3", 1.8, 0.6)], "lines": [
            _sc("3.6", "Rating: one bolt. I got lost in the Orchard. Twice.", 0.2)]},
        {"path": BESSIE_B, "use": 4.4, "lines": [_be("3.7", "A hundred free levels. Start with the Corn Field.")]},
    ]),
    "rv4": _review(4, "A Robot Discovers Combos", [
        {"image": "stills/rv4_panic.png", "use": 5.1, "push": 0.08, "banner": _title(4), "lines": [
            _sc("4.1", "Review four. Combos. My least favourite word.")]},
        _gp(S2, 55.5, 5.4, "SWAP!", [_sc("4.2", "In the middle of a maze, you can swap to a different animal. Whenever you like.", 0.2)]),
        {"gameplay": (63.7, 5.8), "src": VP, "hold": 2.6, "banner": ("Combo_EarthquakeRoll.png", 4.6, 3.6), "lines": [
            _sc("4.3", "Swap in the right order and you get a COMBO. Bessie, then Percy: the Earthquake Roll. He rolls three times as far.", 0.2)]},
        {"path": VIDEO_DIR / "Ep05_Clips/ep05_6.6_woolly.mp4", "skip": 1.0, "use": 4.0, "hold": 3.0,
         "banner": ("Combo_Featherstorm.png", 2.2, 4.4), "lines": [
            _sc("4.4", "Cluck, then Woolly: the Feather Storm. Now the copies drop eggs too. Who designed this?!")]},
        {"path": VIDEO_DIR / "Ep07_Clips/ep07_7.5_huddle.mp4", "use": 4.6, "banner": ("Combo_FullFury.png", 0.5, 3.8),
         "lines": [_sc("4.5", "Use five different animals in one maze, and it's Full Fury. Every robot freezes... including me.")]},
        {"file": "rv4_freeze.mp4", "use": 5.0, "hold": 0.4, "lines": []},
        {"image": RV_CARDS / "card_combos.png", "use": 5.9, "push": 0.05, "lines": [
            _sc("4.6", "There are eight combos. I have found all eight. Against my will.")]},
        {"path": SCOUT_CLIP, "use": 3.8, "hold": 0.4, "banner": _stamp("stamp_1bolt", 1.4, 2.2),
         "sfx": [("Bessie-ability.mp3", 1.4, 0.6)], "lines": [_sc("4.7", "Rating: one bolt. And a headache.", 0.2)]},
        {"path": BESSIE_C, "use": 3.4, "lines": [_be("4.8", "Can you find all eight? Go on.")]},
    ]),
    "rv5": _review(5, "The Verdict: Is Farm Fury: Arcade Worth It?", [
        {"image": "stills/rv5_anchor.png", "use": 6.2, "push": 0.06, "banner": _title(5), "lines": [
            _sc("5.1", "Final review. The verdict. Grown-ups... this one is for you.")]},
        {"gameplay": (445.8, 8.3), "src": S2, "banner": (RV_CARDS / "facts.png", 0.4, 7.6, 900, 920), "lines": [
            _sc("5.2", "Farm Fury: Arcade is free to download. There are ads, and things you can buy. You do not have to buy anything.", 0.2)]},
        {"path": VIDEO_DIR / "Cosmetics_Clips/c2_cluck_crown.mp4", "use": 4.0, "lines": [
            _sc("5.3", "One purchase switches off the ads between levels. Others add extra worlds, hats, trails... and a tractor.")]},
        {"path": VIDEO_DIR / "Cosmetics_Clips/m1_cluck_tractor.mp4", "use": 4.0, "hold": 0.7, "lines": []},
        _gp(OR, 482.0, 3.0, lines=[_sc("5.4", "Each maze takes about two minutes. Easy to learn. Bright. Silly. And... annoyingly fun.", 0.2)]),
        _gp(VP, 335.0, 3.0),
        _gp(S2, 392.0, 3.4),
        {"image": "stills/rv5_anchor.png", "use": 3.9, "push": 0.12, "banner": _stamp("stamp_1bolt", 2.7, 1.2),
         "lines": [_sc("5.5", "My final rating is... one bo—", 0.2)]},
        {"path": BESSIE_A, "skip": 0.5, "use": 2.7, "banner": _stamp("stamp_5stars", 0.6, 2.1),
         "sfx": [("Bessie-ability.mp3", 0.6, 0.9)], "lines": [_be("5.6", "Five stars.", 0.4)]},
        {"file": "rv5_glitch.mp4", "use": 5.0, "lines": [_sc("5.7", "Rating... has been changed... by a cow.", 0.4)]},
        {"path": BESSIE_B, "skip": 0.6, "use": 4.4, "hold": 0.2, "lines": [
            _be("5.8", "Free on the App Store and Google Play. Come help us out.")]},
    ]),
})

# The Scout Reviews, season 2: Farm Fury: Stampede (2026-11-22), with Cluck and Bessie talking back. Script:
# Video/FarmFury_Stampede/Robot_Reviews/Robot_Reviews_Stampede_Script.md; render with --episode srv1..srv5. Voices from
# ElevenLabs (Scout / Clucky Chicken / Bessie Cow, eleven_v4), Scout lines through robot_fx.py (SCOUT_REVIEW_FX). Picture:
# the Arcade season's Scout desk stills, Stampede gameplay from the Meadow Ruins and Frozen Tundra recordings (log
# times minus 1.8 s for Frozen Tundra), Ep 10/11 Stampede clips, cards from make_review_cards.py --stampede. No new
# Kling jobs. Stampede-era opener and three-game end card ("cannonfire").
ST_CARDS = VIDEO_DIR / "FarmFury_Stampede" / "Robot_Reviews" / "cards"
FT = _SESS / "20261122-172342" / "video.mp4"   # Meadow Ruins boss + Frozen Tundra 01-09
MR = _SESS / "20261115-064849" / "video.mp4"   # Meadow Ruins
DESK = RV_DIR / "stills"
E10, E11 = VIDEO_DIR / "Ep10_Clips", VIDEO_DIR / "Ep11_Clips"
BESSIE_DAY = E10 / "ep10_10.6a_bessie.mp4"


def _ssc(n, text, at=0.3):
    return (f"robot_scout_srv{n}", text, at)


def _scl(n, text, at=0.3):
    return (f"cluck_srv{n}", text, at)


def _sbe(n, text, at=0.3):
    return (f"bessie_srv{n}", text, at)


def _st_title(n):
    return (ST_CARDS / f"title_srv{n}.png", 0.15, 3.2, 340, 900)


def _st_stamp(name, at, secs):
    return (ST_CARDS / f"{name}.png", at, secs, 880, 780)


def _sgp(src, start, use, hook=None, lines=(), **extra):
    shot = {"gameplay": (start, use), "src": src, "stampede": True, "lines": list(lines), **extra}
    if hook:
        shot.update({"hook": [hook], "hook_at": 0.1, "hook_seconds": use - 0.5})
    return shot


def _st_review(n, shots):
    return {"name": f"scout_review_stampede_{n:02d}", "cannonfire": True, "end_line": False, "clip_dir": RV_DIR,
            "music": Path(r"C:\Users\Personel\Desktop\FarmFury_Stampede\Assets\_Project\Audio\Music\MeadowRuins.mp3"),
            "music_through": True, "hook": ["THE SCOUT", "REVIEWS"], "shots": shots}


EPISODES.update({
    "srv1": _st_review(1, [
        {"image": str(DESK / "rv1_smug.png"), "use": 9.4, "push": 0.08, "banner": _st_title(1), "lines": [
            _ssc("1.1", "Greetings again, organics. The Scout is back. Today: Farm Fury: Stampede. I have... notes.")]},
        _sgp(MR, 106.5, 6.4, lines=[_ssc("1.2", "Last time they stayed in their maze. Now they run. Sideways. Through OUR lands.", 0.2)]),
        _sgp(FT, 236.9, 5.4, lines=[_ssc("1.3", "They jump. They bounce on our heads. They grab every crop along the way.", 0.2)]),
        _sgp(FT, 228.4, 5.6, lines=[_scl("1.4", "And you can swap animals any time you like! Mid-level! Whoosh!", 0.2)]),
        _sgp(FT, 281.4, 6.8, lines=[_ssc("1.5", "Three lives. Checkpoints. Three stars at the end. It is far too fair.", 0.2)]),
        {"path": SCOUT_CLIP, "use": 5.0, "hold": 1.0, "banner": _st_stamp("stamp_1bolt", 2.2, 3.6),
         "sfx": [("Bessie-ability.mp3", 2.2, 0.6)], "lines": [
            _ssc("1.6", "Rating: one bolt out of five. Too much running. Not enough losing.", 0.2)]},
        {"path": BESSIE_DAY, "skip": 0.4, "use": 4.4, "lines": [
            _sbe("1.7", "Free on the App Store and Google Play. Come help us out.")]},
    ]),
    "srv2": _st_review(2, [
        {"image": str(DESK / "rv2_weary.png"), "use": 6.8, "push": 0.08, "banner": _st_title(2), "lines": [
            _ssc("2.1", "Review two. The powers. They have learned new tricks. Nobody asked me.")]},
        _sgp(FT, 236.9, 5.0, "EGG LAUNCH", [_ssc("2.2", "The chicken launches eggs. In an arc. At my head.", 0.2)]),
        {"path": E11 / "ep11_11.1_cluck.mp4", "skip": 1.2, "use": 3.4, "sfx": [("Robot_damage.mp3", 0.6, 0.6)],
         "lines": [_scl("2.3", "Bonk! Right on the noggin!", 0.3)]},
        _sgp(FT, 316.6, 5.0, "GROUND POUND", [_ssc("2.4", "The cow pounds the floor... and then there is no floor.", 0.2)]),
        _sgp(FT, 444.8, 7.4, "CLOUD STEP", [_ssc("2.5", "The sheep makes a cloud. Out of wool. And stands on it. Physics has left the building.", 0.2)]),
        _sgp(FT, 424.6, 2.2, "ROLL DASH", [_ssc("2.6", "The pig rolls. The duck sprays. The horse throws horseshoes at my flying friends. The turkey blows feathers. And the goat... flings MUD.", 0.2)]),
        _sgp(FT, 138.0, 2.2, "WATER SPOUT"),
        _sgp(FT, 489.2, 2.2, "HORSESHOE THROW"),
        _sgp(FT, 572.6, 2.2, "FEATHER BLOW"),
        _sgp(FT, 676.4, 2.4, "MUD SLING"),
        _sgp(MR, 64.5, 5.0, "SECRET ROOM", [_sbe("2.7", "Every level hides a secret only one of us can reach.", 0.2)]),
        _sgp(FT, 230.0, 2.8, lines=[_scl("2.8", "So pick the right animal!", 0.2)]),
        {"path": E11 / "ep11_11.4_woolly.mp4", "use": 5.0, "hold": 1.2, "banner": _st_stamp("stamp_1half", 3.0, 3.2),
         "sfx": [("Bessie-ability.mp3", 3.0, 0.6)], "lines": [
            _ssc("2.9", "Rating: one bolt. ...One and a half. The cloud was clever.", 0.2)]},
    ]),
    "srv3": _st_review(3, [
        {"image": str(DESK / "rv3_proud.png"), "use": 5.8, "push": 0.08, "banner": _st_title(3), "lines": [
            _ssc("3.1", "Review three. Six lands. We took them fair and square. They want them back.")]},
        _sgp(MR, 344.0, 6.6, "MEADOW RUINS", [_ssc("3.2", "Meadow Ruins. Grass. Old stones. A very proud Commander.", 0.2)]),
        _sgp(FT, 290.0, 7.4, "FROZEN TUNDRA", [_ssc("3.3", "Frozen Tundra. Ice. Everything slides. Including chickens.", 0.2),
                                               _scl("3.4", "Wheeeee!", 5.4)]),
        {"image": str(ST_CARDS / "card_lands.png"), "use": 7.4, "push": 0.06, "lines": [
            _ssc("3.5", "Watermill Village. Sky Islands. Sunken City. And at the end... our Mothership.")]},
        _sgp(FT, 286.9, 4.4, lines=[_sbe("3.6", "Eleven levels in every land. And a boss at the end.", 0.2)]),
        {"path": SCOUT_CLIP, "use": 5.0, "hold": 0.4, "banner": _st_stamp("stamp_1bolt", 1.8, 3.4),
         "sfx": [("Bessie-ability.mp3", 1.8, 0.6)], "lines": [
            _ssc("3.7", "Rating: one bolt. And stay OUT of my Mothership.", 0.2)]},
    ]),
    "srv4": _st_review(4, [
        {"image": str(DESK / "rv4_panic.png"), "use": 8.0, "push": 0.08, "banner": _st_title(4), "lines": [
            _ssc("4.1", "Review four. Our bosses. Very big. Very important. Very... wobbly.")]},
        _sgp(FT, 197.0, 7.6, "BOSS FIGHT", [_ssc("4.2", "Each boss takes three hits. After every hit, it wobbles. That is our one weakness. Do not tell anyone.", 0.2)]),
        _sgp(FT, 207.6, 6.2, lines=[_sbe("4.3", "Hit it. Let it wobble. Hit it again.", 0.2),
                                    _scl("4.4", "Three bonks and it sits right down!", 3.4)]),
        {"image": str(ST_CARDS / "card_bosses.png"), "use": 8.6, "push": 0.05, "lines": [
            _ssc("4.5", "The Commander. The Storm Baron. The Deep Dredger. And waiting at the very end... the Overlord.")]},
        {"path": SCOUT_CLIP, "use": 5.0, "hold": 1.2, "banner": _st_stamp("stamp_1bolt", 2.0, 4.0),
         "sfx": [("Bessie-ability.mp3", 2.0, 0.6)], "lines": [
            _ssc("4.6", "Rating: one bolt. Bosses deserve respect. And a fourth hit.", 0.2)]},
    ]),
    "srv5": _st_review(5, [
        {"image": str(DESK / "rv5_anchor.png"), "use": 6.4, "push": 0.06, "banner": _st_title(5), "lines": [
            _ssc("5.1", "Final review. For the grown-ups. Robots cannot lie. ...Annoyingly.")]},
        _sgp(FT, 352.0, 6.0, banner=(ST_CARDS / "facts.png", 0.3, 5.6, 900, 920), lines=[
            _ssc("5.2", "Farm Fury: Stampede is free to download. Six whole lands are free to play.", 0.2)]),
        {"path": VIDEO_DIR / "Cosmetics_Clips/c2_cluck_crown.mp4", "use": 4.0, "lines": [
            _ssc("5.3", "Three bonus lands cost extra. Hats, trails and machines are extras too. Nobody needs them to finish.")]},
        {"path": VIDEO_DIR / "Cosmetics_Clips/m1_cluck_tractor.mp4", "use": 4.0, "lines": []},
        _sgp(MR, 296.5, 4.8, lines=[_ssc("5.4", "There are ads. A short one every few levels, and optional ones to get back up or double your coins. Remove Ads is a one-time purchase.", 0.2)]),
        _sgp(FT, 214.6, 5.2),
        {"path": E10 / "ep10_10.7_stampede.mp4", "skip": 0.4, "use": 4.6, "hold": 1.0, "lines": [
            _sbe("5.5", "No sign-up. No chat. Just farm animals and a lot of jumping.")]},
        {"image": str(DESK / "rv5_anchor.png"), "use": 3.8, "push": 0.12, "banner": _st_stamp("stamp_1bolt", 2.6, 1.2),
         "lines": [_ssc("5.6", "My final rating is... one bo—", 0.2)]},
        {"path": E11 / "ep11_11.9_apple.mp4", "skip": 2.4, "use": 2.6, "hold": 0.6,
         "banner": _st_stamp("stamp_5stars", 0.3, 2.8), "sfx": [("Bessie-ability.mp3", 0.3, 0.9)],
         "lines": [_scl("5.7", "FIVE STARS!", 0.2)]},
        {"path": BESSIE_DAY, "skip": 0.4, "use": 4.4, "lines": [
            _sbe("5.8", "Free on the App Store and Google Play. Come help us out.")]},
    ]),
})

# The Drifter Reviews: Stampede (2026-12-02), replacing the Scout's Stampede season (the Scout keeps Arcade).
# Script: Video/FarmFury_Stampede/Robot_Reviews/Drifter_Reviews_Stampede_Script.md. Drifter = ElevenLabs "Drifter Robot"
# (Rpj4s6nQSuuyLjhxWey8) through robot_fx.py DRIFTER_REVIEW_FX; Cluck/Bessie takes reused from srv. Desk stills: 3 Kling
# images (drifter_desk/jobs.txt). Gameplay windows, cards and clips as in srv1-5.
ST_MUSIC = Path(r"C:\Users\Personel\Desktop\FarmFury_Stampede\Assets\_Project\Audio\Music\MeadowRuins.mp3")   # also the C&B Review
DRV_DESK = VIDEO_DIR / "FarmFury_Stampede" / "Robot_Reviews" / "drifter_desk"
DRIFTER_CLIP = VIDEO_DIR / "Ep06_Clips" / "ep06_4.4_drifter.mp4"


def _dr(n, text, at=0.2):
    return (f"robot_drifter_drv{n}", text, at)


def _drv_title(n):
    return (ST_CARDS / f"title_drv{n}.png", 0.0, 3.4, 340, 900)   # on screen from frame 1 (no opener)


def _drv(n, shots):
    return {"name": f"drifter_review_stampede_{n:02d}", "cannonfire": True, "end_line": False, "clip_dir": RV_DIR,
            "banner_jingle": False, "opener": False, "fade_in": 0,   # 2026-12-02 short-form format: no opener
            "music": ST_MUSIC, "music_through": True, "hook": ["THE DRIFTER", "REVIEWS"], "shots": shots}


def _drv_desk(img, n, line, text, use, push=0.08):
    return {"image": str(DRV_DESK / img), "use": use, "push": push, "banner": _drv_title(n), "lines": [_dr(line, text)]}


EPISODES.update({
    "drv1": _drv(1, [
        _drv_desk("drv_nervous.png", 1, "1.1", "I'm reviewing Farm Fury: Stampede. From over here. This is close enough.", 6.6),
        _sgp(MR, 106.5, 4.4, lines=[_dr("1.2", "They run. They jump. They bounce on our heads. I'm coming over there to stop th— ...no. No, I'm fine here.", 0.2)]),
        _sgp(FT, 236.9, 5.0),
        _sgp(FT, 228.4, 5.6, lines=[_scl("1.4", "And you can swap animals any time you like! Mid-level! Whoosh!", 0.2)]),
        _sgp(FT, 281.4, 6.6, lines=[_dr("1.5", "Three lives. Checkpoints. Three stars. Too fair.", 0.2)]),
        {"path": DRIFTER_CLIP, "use": 5.0, "hold": 2.8, "banner": _st_stamp("stamp_maybe", 2.4, 5.2),
         "sfx": [("Bessie-ability.mp3", 2.4, 0.6)], "lines": [
            _dr("1.6", "Rating: two bolts. No. One. Maybe. I'll... come back to it.", 0.2)]},
        {"path": BESSIE_DAY, "skip": 0.4, "use": 4.4, "lines": [
            _sbe("1.7", "Free on the App Store and Google Play. Come help us out.")]},
    ]),
    "drv2": _drv(2, [
        _drv_desk("drv_brave.png", 2, "2.1", "Review two. Their powers. I studied them. From a very safe distance.", 7.2),
        _sgp(FT, 236.9, 2.0, "EGG LAUNCH", [_dr("2.2", "Eggs. In an arc. The cow breaks the floor. The sheep stands on a cloud. I left.", 0.2)]),
        _sgp(FT, 316.6, 2.2, "GROUND POUND"),
        _sgp(FT, 444.8, 2.6, "CLOUD STEP"),
        {"path": E11 / "ep11_11.1_cluck.mp4", "skip": 1.2, "use": 3.4, "sfx": [("Robot_damage.mp3", 0.6, 0.6)],
         "lines": [_scl("2.3", "Bonk! Right on the noggin!", 0.3)]},
        _sgp(FT, 424.6, 1.8, "ROLL DASH", [_dr("2.4", "The pig, the duck, the horse, the turkey, the goat... too many. I'm going back.", 0.2)]),
        _sgp(FT, 138.0, 1.8, "WATER SPOUT"),
        _sgp(FT, 489.2, 1.8, "HORSESHOE THROW"),
        _sgp(FT, 572.6, 1.8, "FEATHER BLOW"),
        _sgp(FT, 676.4, 1.8, "MUD SLING"),
        _sgp(MR, 64.5, 5.0, "SECRET ROOM", [_sbe("2.7", "Every level hides a secret only one of us can reach.", 0.2)]),
        {"path": E11 / "ep11_11.4_woolly.mp4", "use": 5.0, "hold": 2.6, "banner": _st_stamp("stamp_1half", 3.0, 4.4),
         "sfx": [("Bessie-ability.mp3", 3.0, 0.6)], "lines": [
            _dr("2.9", "Rating: one bolt. One and a half. The cloud was... fine. Whatever.", 0.2)]},
    ]),
    "drv3": _drv(3, [
        _drv_desk("drv_brave.png", 3, "3.1", "Six lands. We took them. They want them back. Tell them to... not.", 6.4),
        _sgp(MR, 344.0, 3.4, "MEADOW RUINS", [_dr("3.2", "Meadow Ruins. Frozen Tundra. Everything slides. Including chickens.", 0.2)]),
        _sgp(FT, 290.0, 6.8, "FROZEN TUNDRA", [_scl("3.4", "Wheeeee!", 4.0)]),
        {"image": str(ST_CARDS / "card_lands.png"), "use": 7.4, "push": 0.06, "lines": [
            _dr("3.5", "Watermill Village. Sky Islands. Sunken City. And our Mothership. Do NOT come to the Mothership.")]},
        _sgp(FT, 286.9, 4.4, lines=[_sbe("3.6", "Eleven levels in every land. And a boss at the end.", 0.2)]),
        {"path": DRIFTER_CLIP, "use": 5.0, "hold": 1.2, "banner": _st_stamp("stamp_1bolt", 1.8, 4.2),
         "sfx": [("Bessie-ability.mp3", 1.8, 0.6)], "lines": [
            _dr("3.7", "Rating: one bolt. I'd give more, but I'd have to go look again.", 0.2)]},
    ]),
    "drv4": _drv(4, [
        _drv_desk("drv_brave.png", 4, "4.1", "Our bosses. Big. Brave. Braver than me. Low bar.", 6.4),
        _sgp(FT, 197.0, 6.6, "BOSS FIGHT", [_dr("4.2", "Three hits each. After every hit... it wobbles. Don't tell anyone I told you.", 0.2)]),
        _sgp(FT, 207.6, 6.2, lines=[_sbe("4.3", "Hit it. Let it wobble. Hit it again.", 0.2),
                                    _scl("4.4", "Three bonks and it sits right down!", 3.4)]),
        {"image": str(ST_CARDS / "card_bosses.png"), "use": 7.0, "push": 0.05, "lines": [
            _dr("4.5", "And at the very end... the Overlord. I've never been that close. On purpose.")]},
        {"path": DRIFTER_CLIP, "use": 5.0, "hold": 0.4, "banner": _st_stamp("stamp_1bolt", 1.6, 3.6),
         "sfx": [("Bessie-ability.mp3", 1.6, 0.6)], "lines": [
            _dr("4.6", "Rating: one bolt. Bosses deserve a fourth hit.", 0.2)]},
    ]),
    "drv5": _drv(5, [
        _drv_desk("drv_anchor.png", 5, "5.1", "Final review. For the grown-ups. Robots cannot lie. ...Annoying.", 7.0, 0.06),
        _sgp(FT, 352.0, 4.6, banner=(ST_CARDS / "facts.png", 0.3, 8.2, 900, 920), lines=[
            _dr("5.2", "Free to download. Six whole lands free to play. Three bonus lands and dress-up extras cost money. Nobody needs them to finish.", 0.2)]),
        {"path": VIDEO_DIR / "Cosmetics_Clips/c2_cluck_crown.mp4", "use": 4.8, "lines": []},
        _sgp(MR, 296.5, 4.4, lines=[_dr("5.4", "A short ad every few levels, and optional ones to get back up or double coins. Remove Ads is a one-time purchase.", 0.2)]),
        _sgp(FT, 214.6, 4.4),
        {"path": E10 / "ep10_10.7_stampede.mp4", "skip": 0.4, "use": 4.6, "hold": 0.4, "lines": [
            _sbe("5.5", "No sign-up. No chat. Just farm animals and a lot of jumping.")]},
        {"image": str(DRV_DESK / "drv_nervous.png"), "use": 5.6, "push": 0.12, "banner": _st_stamp("stamp_maybe", 2.2, 2.6),
         "lines": [_dr("5.6", "My final rating is... one bo— no, two— hang on—", 0.2)]},
        {"path": E11 / "ep11_11.9_apple.mp4", "skip": 2.4, "use": 2.6, "hold": 0.6,
         "banner": _st_stamp("stamp_5stars", 0.3, 2.8), "sfx": [("Bessie-ability.mp3", 0.3, 0.9)],
         "lines": [_scl("5.7", "FIVE STARS!", 0.2)]},
        {"path": BESSIE_DAY, "skip": 0.4, "use": 4.4, "lines": [
            _sbe("5.8", "Free on the App Store and Google Play. Come help us out.")]},
    ]),
})

# Cluck & Bessie Review (2026-12-02): the heroes review their own games, Arcade then Stampede (Cannonfire after a
# recording). Script: Video/FarmFury_Saga/Cluck_Bessie_Reviews_Script.md; voices cluck_cb*/bessie_cb* (eleven_v4,
# flow aXsXmybdqZutl1419BNg). Built for the 17 Nov analytics: ~25 s, no opener, no fade-in, hook text on frame 1.
# Hosts = Ep 3 "Barnyard Breakdown" clips; gameplay windows reused from the Scout Reviews. No new Kling.
CB_CARDS = VIDEO_DIR / "FarmFury_Saga" / "cb_cards"
E03 = VIDEO_DIR / "Ep03_Clips"


def _ccl(n, text, at=0.2):
    return (f"cluck_cb{n}", text, at)


def _cbe(n, text, at=0.2):
    return (f"bessie_cb{n}", text, at)


def _cb_title(key):
    return (CB_CARDS / f"title_cb{key}.png", 0.0, 2.8, 760, 700)


def _cb_stamp(name, at, secs):
    return (CB_CARDS / f"{name}.png", at, secs, 1170, 700)


def _cb(key, hook, music, shots):
    return {"name": f"cb_review_{key}", "cannonfire": True, "end_line": False, "opener": False, "fade_in": 0,
            "banner_jingle": False,
            "clip_dir": E03, "music": music, "music_through": True, "hook": hook, "shots": shots}


EPISODES.update({
    "cbA1": _cb("A1", ["WE'RE IN THIS GAME.", "WE'RE REVIEWING IT."], THEME, [
        {"file": "ep03_3.1_studio.mp4", "skip": 0.6, "use": 4.9, "hook": True, "hook_seconds": 4.6,
         "banner": _cb_title("A1"), "lines": [_ccl("A1.1", "Hi! We're Cluck and Bessie, and we're reviewing our own game!", 0.1)]},
        _gp(S2, 157.5, 5.8, lines=[_cbe("A1.2", "Robots took our crops. So we went into the maze to get every one back.", 0.1)]),
        _gp(S2, 113.0, 4.0, "DODGE!", [_ccl("A1.3", "Dodge the robots! Grab the crops! Clear the maze!", 0.1)]),
        {"path": VIDEO_DIR / "Ep06_Clips/ep06_4.6_lineup.mp4", "skip": 1.5, "use": 4.4, "hold": 0.2,
         "sfx": [("RarePellet_pickup.mp3", 0.3, 0.7)], "lines": [
            _cbe("A1.4", "Grab a power crop... and the robots run from YOU.", 0.3)]},
        {"file": "ep03_3.3_cluck.mp4", "skip": 0.6, "use": 2.6, "banner": _cb_stamp("stamp_11", 0.5, 2.0),
         "sfx": [("Bessie-ability.mp3", 0.5, 0.6)], "lines": [_ccl("A1.5", "Eleven out of ten!", 0.2)]},
        {"file": "ep03_3.4_bessie.mp4", "skip": 0.6, "use": 5.2, "banner": _cb_stamp("stamp_5stars", 1.6, 3.4),
         "sfx": [("Bessie-ability.mp3", 1.6, 0.8)], "lines": [
            _cbe("A1.6", "That's not a number. Free on the App Store and Google Play.", 0.1)]},
    ]),
    "cbA2": _cb("A2", ["WHICH ONE", "ARE YOU?"], THEME, [
        {"path": VIDEO_DIR / "Ep04_Clips/ep04_4.1_meeting.mp4", "skip": 0.6, "use": 4.2, "hook": True, "hook_seconds": 4.0,
         "banner": _cb_title("A2"), "lines": [_ccl("A2.1", "Eight of us. Eight powers. Swap any time!", 0.1)]},
        _gp(S1, 205.0, 3.9, "CLUCK", [_ccl("A2.2", "My egg? The robots walk right into it.", 0.1)]),
        _gp(S2, 266.5, 5.2, "BESSIE", [_cbe("A2.3", "One stomp. Every robot nearby... powered down.", 0.1)]),
        _gp(OR, 238.0, 1.8, "PERCY", [_ccl("A2.4", "Percy rolls, Woolly clones, Ducky skips, Horace throws horseshoes, Gerald fires feathers, Billy flings mud!", 0.1)]),
        _gp(S2, 211.5, 1.6, "WOOLLY"),
        _gp(S2, 352.0, 1.6, "DUCKY"),
        _gp(VP, 278.6, 1.8, "HORACE"),
        _gp(OR, 527.0, 1.6, "GERALD"),
        _gp(OR, 644.5, 1.8, "BILLY"),
        {"gameplay": (63.7, 4.2), "src": VP, "banner": ("Combo_EarthquakeRoll.png", 0.6, 3.4), "lines": [
            _cbe("A2.5", "Swap in the right order and you get a combo.", 0.4)]},
        {"file": "ep03_3.6_signoff.mp4", "use": 2.8, "hook": ["TELL US", "IN THE COMMENTS"], "hook_seconds": 2.6,
         "lines": [_ccl("A2.6", "Which one are you? Tell us!", 0.2)]},
    ]),
    "cbA3": _cb("A3", ["PARENTS:", "THE HONEST FACTS"], THEME, [
        {"file": "ep03_3.4_bessie.mp4", "skip": 0.6, "use": 2.8, "hook": True, "hook_seconds": 2.6,
         "banner": _cb_title("A3"), "lines": [_cbe("A3.1", "Grown-ups, the honest bit.", 0.1)]},
        {"image": VIDEO_DIR / "Ep07_Clips/stills/7.4_map.png", "use": 7.0, "push": 0.06, "hook": ["100 FREE MAZES"],
         "hook_at": 0.1, "caption_y": 1690, "lines": [
            _cbe("A3.2", "Farm Fury: Arcade is free. Four worlds, a hundred mazes, all free to play.", 0.1)]},
        {"path": VIDEO_DIR / "Cosmetics_Clips/c2_cluck_crown.mp4", "use": 2.8, "lines": [
            _cbe("A3.3", "Extra worlds, hats and machines cost money. Nobody needs them.", 0.1)]},
        {"path": VIDEO_DIR / "Cosmetics_Clips/m1_cluck_tractor.mp4", "use": 2.7, "lines": []},
        {"gameplay": (445.8, 5.3), "src": S2, "banner": (RV_CARDS / "facts.png", 0.2, 5.0, 900, 920), "lines": [
            _cbe("A3.4", "There are ads between some levels, and one purchase switches those off.", 0.1)]},
        _gp(OR, 482.0, 4.2, lines=[_ccl("A3.5", "No sign-up! No chat! Just mazes!", 0.2)]),
        {"file": "ep03_3.6_signoff.mp4", "use": 3.4, "lines": [_cbe("A3.6", "Free on the App Store and Google Play.", 0.2)]},
    ]),
    "cbS1": _cb("S1", ["THE ROBOTS RAN.", "WE CHASED THEM."], ST_MUSIC, [
        {"path": E10 / "ep10_10.4_run.mp4", "skip": 0.6, "use": 4.2, "hook": True, "hook_seconds": 4.0,
         "banner": _cb_title("S1"), "lines": [_cbe("S1.1", "The robots ran home. So we went after them.", 0.1)]},
        _sgp(MR, 106.5, 4.8, lines=[_ccl("S1.2", "Now we run! And jump! And bounce right on their heads!", 0.1)]),
        _sgp(FT, 228.4, 4.2, "SWAP ANY TIME", [_cbe("S1.3", "Swap animals any time. Even in the middle of a jump.", 0.1)]),
        _sgp(FT, 281.4, 3.2, lines=[_ccl("S1.4", "Three lives, checkpoints, three stars!", 0.1)]),
        {"file": "ep03_3.3_cluck.mp4", "skip": 0.6, "use": 2.6, "banner": _cb_stamp("stamp_12", 0.5, 2.0),
         "sfx": [("Bessie-ability.mp3", 0.5, 0.6)], "lines": [_ccl("S1.5", "Twelve out of ten!", 0.2)]},
        {"path": BESSIE_DAY, "skip": 0.2, "use": 5.0, "banner": _cb_stamp("stamp_5stars", 1.6, 3.2),
         "sfx": [("Bessie-ability.mp3", 1.6, 0.8)], "lines": [
            _cbe("S1.6", "Still not a number. Free on the App Store and Google Play.", 0.1)]},
    ]),
    "cbS2": _cb("S2", ["EVERY LEVEL", "HIDES A SECRET"], ST_MUSIC, [
        {"gameplay": (64.5, 4.1), "src": MR, "stampede": True, "hook": True, "hook_seconds": 3.9,
         "banner": _cb_title("S2"), "lines": [_ccl("S2.1", "Every level hides a secret only one of us can reach!", 0.1)]},
        _sgp(FT, 316.6, 4.0, "GROUND POUND", [_cbe("S2.2", "I pound the floor. Then there's no floor.", 0.1)]),
        {"path": E11 / "ep11_11.9_apple.mp4", "skip": 0.4, "use": 4.6, "hook": ["CRYSTAL APPLE"], "hook_at": 0.1,
         "hook_seconds": 4.2, "sfx": [("RarePellet_pickup.mp3", 0.6, 0.7)], "lines": [
            _ccl("S2.3", "Find a crystal apple and a new friend joins the stampede!", 0.1)]},
        _sgp(FT, 197.0, 5.5, "BOSS FIGHT", [_cbe("S2.4", "Every land ends with a boss. Three bonks. It wobbles in between.", 0.1)]),
        _sgp(FT, 207.6, 3.4, lines=[_ccl("S2.5", "Bonk, bonk, BONK!", 0.3)]),
    ]),
    "cbS3": _cb("S3", ["PARENTS:", "THE HONEST FACTS"], ST_MUSIC, [
        {"path": BESSIE_DAY, "skip": 0.2, "use": 3.6, "hook": True, "hook_seconds": 3.4,
         "banner": _cb_title("S3"), "lines": [_cbe("S3.1", "Grown-ups, the honest bit, part two.", 0.1)]},
        {"image": str(ST_CARDS / "card_lands.png"), "use": 6.8, "push": 0.05, "lines": [
            _cbe("S3.2", "Farm Fury: Stampede is free. Six lands, eleven levels and a boss in each.", 0.1)]},
        {"path": VIDEO_DIR / "Cosmetics_Clips/c2_cluck_crown.mp4", "use": 3.0, "lines": [
            _cbe("S3.3", "Three bonus lands and dress-up extras cost money. You can finish without them.", 0.1)]},
        {"path": VIDEO_DIR / "Cosmetics_Clips/m1_cluck_tractor.mp4", "use": 2.8, "lines": []},
        _sgp(FT, 352.0, 5.2, banner=(ST_CARDS / "facts.png", 0.2, 4.9, 900, 920), lines=[
            _cbe("S3.4", "A short ad every few levels. Remove Ads is a one-time purchase.", 0.1)]),
        _sgp(FT, 214.6, 4.6, lines=[_ccl("S3.5", "No sign-up! No chat! Just running and jumping!", 0.2)]),
        {"path": E10 / "ep10_10.7_stampede.mp4", "skip": 0.4, "use": 3.4, "lines": [
            _cbe("S3.6", "Free on the App Store and Google Play.", 0.2)]},
    ]),
})

GAMEPLAY_GAIN = 1.8
FIT_CENTER_Y = 860        # "fit" shots: centre of the picture, between the hook text and the captions       # game sound sits in the ambience track (x AMBIENCE); louder than Kling's


def _centered(draw, text, font, y, fill, stroke):
    draw.text(((W - draw.textlength(text, font=font)) / 2, y), text, font=font, fill=fill,
              stroke_width=stroke, stroke_fill=STROKE_FILL)


def _badge(path, width):
    """Badge scaled to a width, with Google's built-in clear-space padding trimmed so both badges
    line up by their visible edges."""
    im = Image.open(path).convert("RGBA")
    im = im.crop(im.getchannel("A").getbbox())
    return im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)


def has_audio(ffmpeg, clip):
    probe = Path(ffmpeg).with_name("ffprobe.exe" if ffmpeg.lower().endswith(".exe") else "ffprobe")
    out = subprocess.run([str(probe), "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
                          "-of", "csv=p=0", str(clip)], capture_output=True, text=True).stdout
    return bool(out.strip())


def build_hook(path, hook_lines):
    """Big yellow headline across the top, like the gameplay shorts' hook text."""
    check_wording(" ".join(hook_lines))
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    longest = max(hook_lines, key=len)
    font, _, line_h = fit_font(draw, longest, (60, 0, W - 60, 200), max_size=170)
    y = HOOK_TOP
    for line in hook_lines:
        _centered(draw, line, font, y, ACCENT_FILL, 10)
        y += line_h
    img.save(path)


COMBO_BANNERS = REPO / "Assets/_Project/Sprites/UI"
BANNER_W = 920
BANNER_CENTER_Y = 880


def build_banner(path, banner_png, center_y=BANNER_CENTER_Y, width=BANNER_W):
    """One of the game's own combo banners (Combo_*.png), enlarged and centred between the hook text and the
    captions, as a full-frame overlay. center_y/width move it (the cosmetics shorts put it in the hook area, so it
    doesn't cover the character)."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    _paste(img, _logo(banner_png, width, True), W / 2, center_y)
    img.save(path)


def _logo(path, width, shadow=False):
    """A logo trimmed to its artwork and scaled to width; shadow adds a soft dark glow so it reads over a busy
    background."""
    im = Image.open(path).convert("RGBA")
    im = im.crop(im.getbbox())
    im = im.resize((width, round(width * im.height / im.width)), Image.LANCZOS)
    if not shadow:
        return im
    pad = 60
    out = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    alpha = Image.new("L", out.size, 0)
    alpha.paste(im.getchannel("A"), (pad, pad))
    glow = Image.new("RGBA", out.size, (0, 0, 0, 0))
    glow.putalpha(alpha.filter(ImageFilter.GaussianBlur(22)).point(lambda p: min(255, int(p * 1.4))))
    out.alpha_composite(glow)
    out.alpha_composite(im, (pad, pad))
    return out


def _paste(frame, logo, cx, cy, alpha=1.0, scale=1.0):
    """logo centred on (cx, cy) at the given opacity and scale."""
    if alpha <= 0:
        return
    if scale != 1:
        logo = logo.resize((max(1, round(logo.width * scale)), max(1, round(logo.height * scale))), Image.BILINEAR)
    if alpha < 1:
        logo = logo.copy()
        logo.putalpha(logo.getchannel("A").point(lambda p: int(p * alpha)))
    frame.alpha_composite(logo, (round(cx - logo.width / 2), round(cy - logo.height / 2)))


def _recorded(stem):
    """True if a voice line has been recorded; a missing one is skipped with a note, so a video can be rendered
    before every line exists and re-rendered once it does."""
    path = (ROBOT_VOICE_DIR / f"{stem}.wav") if stem.startswith("robot_") else VOICE_DIR / f"{stem}.mp3"
    if not path.exists():
        print(f"  (not recorded yet, skipped: {stem})")
    return path.exists()


def build_end_card(path, play_only=False, arcade_only=False, stampede_only=False, cannonfire=False,
                   website_only=False):
    """Blurred, darkened game poster; FARM FURY with the Arcade and Stampede logos stacked beneath, 'play both
    free', the store badges side by side, the website. website_only (three-game card, Ep 11 on): no badges. Everything sits above the bottom of the frame, which TikTok
    and Shorts cover with the caption. arcade_only (Eps 7-9, which are about Arcade's mazes, tunnels and combos):
    the Arcade logo alone and 'play free now', so a maze tutorial doesn't point viewers at Stampede."""
    card = Image.open(POSTER).convert("RGBA")
    scale = max(W / card.width, H / card.height)
    card = card.resize((round(card.width * scale), round(card.height * scale)), Image.LANCZOS)
    left, top = (card.width - W) // 2, (card.height - H) // 2
    card = card.crop((left, top, left + W, top + H)).filter(ImageFilter.GaussianBlur(40))
    card = Image.alpha_composite(card, Image.new("RGBA", (W, H), (0, 0, 0, 155)))
    draw = ImageDraw.Draw(card)

    if cannonfire and not (arcade_only or stampede_only):
        # Stampede era (Ep 10 on, the true shorts): FARM FURY over the three games side by side, then the badges and
        # website higher up than the two-game card, since the logos take one row instead of two.
        _paste(card, _logo(FARMFURY_LOGO, 640, True), W / 2, 330)
        row_h, gap = 215, 22
        logos = []
        for p_ in (ARCADE_LOGO, STAMPEDE_LOGO, CANNONFIRE_LOGO):
            im = Image.open(p_).convert("RGBA")
            im = im.crop(im.getbbox())
            logos.append(im.resize((round(im.width * row_h / im.height), row_h), Image.LANCZOS))
        x = (W - sum(lg.width for lg in logos) - gap * 2) / 2
        for lg in logos:
            _paste(card, lg, x + lg.width / 2, 620)
            x += lg.width + gap
        _centered(draw, "PLAY FREE!", ImageFont.truetype(str(FONT), 112), 770, TEXT_FILL, 8)
        if website_only:
            # No store badges (2026-11-26, Ep 11 on): with three games, two badges can't say which game they mean,
            # so the card sends viewers to the website, which links every game to both stores.
            _centered(draw, "FARMFURYGAMES.COM", ImageFont.truetype(str(FONT), 118), 960, ACCENT_FILL, 8)
            card.convert("RGB").save(path)
            return
        badge_y = 930
    elif stampede_only:   # Stampede gameplay shorts: the Stampede logo alone
        _paste(card, _logo(STAMPEDE_LOGO, 760), W / 2, 560)
        _centered(draw, "PLAY FREE NOW!", ImageFont.truetype(str(FONT), 112), 1050, TEXT_FILL, 8)
    elif arcade_only:
        _paste(card, _logo(ARCADE_LOGO, 640), W / 2, 560)
        _centered(draw, "PLAY FREE NOW!", ImageFont.truetype(str(FONT), 112), 1050, TEXT_FILL, 8)
    else:
        _paste(card, _logo(FARMFURY_LOGO, 640), W / 2, 230)
        _paste(card, _logo(ARCADE_LOGO, 380), W / 2, 560)
        _paste(card, _logo(STAMPEDE_LOGO, 500), W / 2, 935)
        _centered(draw, "PLAY BOTH FREE!", ImageFont.truetype(str(FONT), 104), 1110, TEXT_FILL, 8)

    badge_w, gap, y = 455, 30, (badge_y if cannonfire and not (arcade_only or stampede_only) else 1260)
    badges = [_badge(p, badge_w) for p in ((PLAY_BADGE,) if play_only else (APP_STORE_BADGE, PLAY_BADGE))]
    x = (W - len(badges) * badge_w - (len(badges) - 1) * gap) // 2
    for k, badge in enumerate(badges):
        card.alpha_composite(badge, (x + k * (badge_w + gap), y))
    y += max(b.height for b in badges)
    _centered(draw, "FARMFURYGAMES.COM", ImageFont.truetype(str(FONT), 80), y + 20, ACCENT_FILL, 6)
    card.convert("RGB").save(path)


def build_end_voices(ffmpeg, work, chorus_at=END_CHORUS_AT, end_line=True):
    """The end card's audio: the 'Farm Fury!' chorus and Bessie's reordered line, as (wav, seconds into the card,
    duration). Voice only, no captions: a caption would cover the store badges."""
    items, at = [], chorus_at
    voices = [prepare_voice(ffmpeg, f"{c}_farmfury", work)[0] for c in CHORUS
              if (VOICE_DIR / f"{c}_farmfury.mp3").exists()]
    if voices:
        chorus = work / "chorus.wav"
        ins = [x for v in voices for x in ("-i", str(v))]
        delays = ";".join(f"[{k}:a]adelay={int(k * CHORUS_STAGGER * 1000)}|{int(k * CHORUS_STAGGER * 1000)}[c{k}]"
                          for k in range(len(voices)))
        mix = "".join(f"[c{k}]" for k in range(len(voices)))
        run([ffmpeg, "-v", "error", "-y", *ins, "-filter_complex",
             f"{delays};{mix}amix=inputs={len(voices)}:normalize=0,volume={1.6 / len(voices) ** 0.5:.3f}",
             str(chorus)])
        d = probe_duration(ffmpeg, chorus)
        items.append((chorus, at, d))
        at += d + END_LINE_GAP
        print(f"  chorus: {len(voices)} of {len(CHORUS)} 'Farm Fury' takes found")
    else:
        print("  chorus: no <character>_farmfury.mp3 takes found, skipped")

    if not end_line:   # the episode already ends on its own sign-off line (the Scout Reviews)
        return items, max(END_CARD_SECONDS, at + END_TAIL)
    stem, parts = END_LINE
    src, _ = prepare_voice(ffmpeg, stem, work)
    line = work / "end_line.wav"
    pieces = ";".join(f"[0:a]atrim={lo}:{hi},asetpts=PTS-STARTPTS,afade=t=in:d=0.02,"
                      f"afade=t=out:st={hi - lo - 0.06:.2f}:d=0.06[p{k}]" for k, (lo, hi) in enumerate(parts))
    gap = f"anullsrc=r=48000:cl=stereo,atrim=0:{END_LINE_GAP}[gap]"
    order = "[gap]".join(f"[p{k}]" for k in range(len(parts)))
    run([ffmpeg, "-v", "error", "-y", "-i", str(src), "-filter_complex",
         f"{pieces};{gap};{order}concat=n={2 * len(parts) - 1}:v=0:a=1", str(line)])
    d = probe_duration(ffmpeg, line)
    items.append((line, at, d))
    return items, max(END_CARD_SECONDS, at + d + END_TAIL)


def build_opener(ffmpeg, work):
    """The opener: the 'Farm Fury!' shout over Bessie's slam thud, with a fast punch-in and fading shake on the
    Ep 4 line-up still and the FARM FURY logo popping in; then the scene dims while the Arcade and Stampede logos
    fade in stacked, and everything fades out before the story."""
    frames_dir = work / "opener_frames"
    frames_dir.mkdir()
    still = Image.open(OPENER_STILL).convert("RGB")
    base = still.resize((W, int(W * still.height / still.width) + 2), Image.LANCZOS)
    ff, arcade, stampede = _logo(FARMFURY_LOGO, 900), _logo(ARCADE_LOGO, 470, True), _logo(STAMPEDE_LOGO, 600, True)
    arcade_y, stampede_y = 810, 1250
    if OPENER_CANNONFIRE:   # three game logos: smaller and tighter, Cannonfire last
        arcade, stampede = _logo(ARCADE_LOGO, 400, True), _logo(STAMPEDE_LOGO, 500, True)
        cannonfire = _logo(CANNONFIRE_LOGO, 500, True)
        arcade_y, stampede_y, cannonfire_y = 720, 1040, 1390

    def ease(x):
        x = max(0.0, min(1.0, x))
        return 1 - (1 - x) ** 3

    def shown(t, a, fin):
        """Opacity of something fading in at a and out with everything else at the end."""
        if t < a:
            return 0.0
        return max(0.0, min(1.0, (t - a) / fin, (OPENER_SECONDS - t) / 0.4))

    random.seed(4)
    cx, cy = base.width / 2, base.height * 0.60
    for i in range(int(OPENER_SECONDS * FPS)):
        t = i / FPS
        zoom = 1.06 + 0.14 * ease(t / 0.22) + 0.03 * t / OPENER_SECONDS
        shake = max(0, 1 - t / 0.45) * 14
        cw, ch = W / zoom, H / zoom
        x = min(max(0, cx - cw / 2 + random.uniform(-shake, shake)), base.width - cw)
        y = min(max(0, cy - ch / 2 + random.uniform(-shake, shake)), base.height - ch)
        frame = base.crop((int(x), int(y), int(x + cw), int(y + ch))).resize((W, H), Image.BILINEAR).convert("RGBA")
        pop = 0.85 + 0.15 * ease(t / 0.25)
        _paste(frame, ff, W / 2, 330, shown(t, 0, 0.08), pop)
        games = shown(t, OPENER_ARCADE_AT, OPENER_FADE)
        if games > 0:   # dim the busy scene so the game logos read; redraw FARM FURY on top of the dim
            frame.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(150 * games))))
            _paste(frame, ff, W / 2, 330, games * shown(t, 0, 0.08), pop)
        _paste(frame, arcade, W / 2, arcade_y, games, 0.9 + 0.1 * ease((t - OPENER_ARCADE_AT) / OPENER_FADE))
        _paste(frame, stampede, W / 2, stampede_y, shown(t, OPENER_STAMPEDE_AT, OPENER_FADE),
               0.9 + 0.1 * ease((t - OPENER_STAMPEDE_AT) / OPENER_FADE))
        if OPENER_CANNONFIRE:
            _paste(frame, cannonfire, W / 2, cannonfire_y, shown(t, OPENER_CANNONFIRE_AT, OPENER_FADE),
                   0.9 + 0.1 * ease((t - OPENER_CANNONFIRE_AT) / OPENER_FADE))
        frame.convert("RGB").save(frames_dir / f"{i:04d}.png")

    voices = []
    for c in CHORUS:
        if (VOICE_DIR / f"{c}_farmfury.mp3").exists():
            path = prepare_voice(ffmpeg, f"{c}_farmfury", work)[0]
            if c in OPENER_SPEED:   # a take too long for the opener
                fast = work / f"{c}_farmfury_fast.wav"
                run([ffmpeg, "-v", "error", "-y", "-i", str(path), "-af", f"atempo={OPENER_SPEED[c]}", str(fast)])
                path = fast
            voices.append(path)
    ins = [x for v in voices for x in ("-i", str(v))]
    delays = ";".join(f"[{k + 1}:a]adelay={int((OPENER_SHOUT_AT + k * CHORUS_STAGGER) * 1000)}|"
                      f"{int((OPENER_SHOUT_AT + k * CHORUS_STAGGER) * 1000)}[c{k}]" for k in range(len(voices)))
    mix = "".join(f"[c{k}]" for k in range(len(voices)))
    thud = len(voices) + 1      # input index, after the frames
    opener = work / "opener.mp4"
    music = thud + 1
    run([ffmpeg, "-v", "error", "-y", "-framerate", str(FPS), "-i", str(frames_dir / "%04d.png"), *ins,
         "-i", str(SFX / "Bessie-ability.mp3"), "-t", str(OPENER_SECONDS), "-i", str(THEME), "-filter_complex",
         f"{delays};{mix}amix=inputs={len(voices)}:normalize=0,volume={1.6 / len(voices) ** 0.5:.3f}[shout];"
         f"[{thud}:a]aformat=sample_rates=48000:channel_layouts=stereo,atrim=0:{OPENER_SECONDS},volume=0.5[thud];"
         f"[{music}:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=0.25,afade=t=in:st=0.9:d=0.6,"
         f"afade=t=out:st={OPENER_SECONDS - 0.5}:d=0.5[mus];"
         f"[shout][thud][mus]amix=inputs=3:normalize=0,alimiter=limit=0.85:level=0,apad=whole_dur={OPENER_SECONDS},atrim=0:{OPENER_SECONDS}[a]",
         "-map", "0:v", "-map", "[a]", "-t", str(OPENER_SECONDS), *VIDEO_OUT, *AUDIO_OUT, str(opener)])
    return opener


def add_opener(ffmpeg, body, out_path):
    """body (the rendered episode) with the opener in front, written to out_path."""
    with tempfile.TemporaryDirectory() as tmp:
        opener = build_opener(ffmpeg, Path(tmp))
        run([ffmpeg, "-v", "error", "-y", "-i", str(opener), "-i", str(body), "-filter_complex",
             "[0:v]setsar=1[v0];[1:v]setsar=1[v1];"
             "[v0][0:a][v1][1:a]concat=n=2:v=1:a=1[v][a]",
             "-map", "[v]", "-map", "[a]", *VIDEO_OUT, *AUDIO_OUT, "-movflags", "+faststart", str(out_path)])


WRAP_DIR = VIDEO_DIR / "Episodes" / "singles"


def wrap_video(ffmpeg, src, out_dir=None, arcade_only=False, end_music=None, end_music_start=0.0, stampede_only=False,
               opener=True, single_game_card=False):
    """single_game_card (2026-12-02, gameplay shorts): the end card shows only that game's logo (arcade_only /
    stampede_only) instead of the three-game card.
    end_music/end_music_start: the end card's music track and where in it to start (looped), e.g. to carry
    a gameplay short's world music on under the end card instead of switching to the theme."""
    """An already-finished video (e.g. Video/Narrated/*.mp4, with its own voices and music) given the episodes'
    framing: centred on a blurred copy of itself (if not already 9:16), the end card crossfaded on after it with
    the end-card voices and theme, and the opener in front. Its own sound is kept as it is."""
    out = (out_dir or WRAP_DIR) / src.name
    out.parent.mkdir(parents=True, exist_ok=True)
    body_s = probe_duration(ffmpeg, src)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        end_voices, card_s = build_end_voices(ffmpeg, work, chorus_at=END_CARD_XFADE + WRAP_SHOUT_DELAY)
        end_png = work / "end_card.png"
        # Every video ends on the three-game card (user, 2026-11-22: "all must end with this card for consistency");
        # arcade_only/stampede_only only still choose the music/opener elsewhere, not the card.
        if single_game_card:
            build_end_card(end_png, arcade_only=arcade_only, stampede_only=stampede_only)
        else:
            build_end_card(end_png, cannonfire=True)
        end_start = body_s - END_CARD_XFADE
        total = end_start + card_s
        frames = int(card_s * FPS)
        inputs = ["-i", str(src), "-loop", "1", "-framerate", str(FPS), "-t", f"{card_s:.2f}", "-i", str(end_png)]
        vg = [f"[0:v]fps={FPS},setsar=1,split[a][b];"
              f"[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=24:2,eq=brightness=-0.2[bg];"
              f"[b]scale={W}:-2:flags=lanczos[fg];"
              f"[bg][fg]overlay=0:'if(gte(h,{H}),({H}-h)/2,{FIT_CENTER_Y}-h/2)',setsar=1[body]",
              f"[1:v]scale={W * 2}:{H * 2},zoompan=z='1+0.04*on/{frames}':x='iw/2-(iw/zoom/2)':"
              f"y='ih/2-(ih/zoom/2)':d=1:s={W}x{H}:fps={FPS},setsar=1[vend]",
              f"[body][vend]xfade=transition=fade:duration={WRAP_CARD_FADE}:offset={body_s - WRAP_CARD_FADE:.2f},"
              f"fade=t=out:st={total - FADE_OUT:.2f}:d={FADE_OUT},format=yuv420p[v]"]
        labels = []
        for k, (path, at, _d) in enumerate(end_voices):
            idx = inputs.count("-i")
            inputs += ["-i", str(path)]
            ms = int((end_start + at) * 1000)
            vg.append(f"[{idx}:a]adelay={ms}|{ms}[ev{k}]")
            labels.append(f"[ev{k}]")
        mi = inputs.count("-i")
        if end_music:
            inputs += ["-stream_loop", "-1", "-ss", f"{end_music_start:.2f}", "-t", f"{card_s + 2:.2f}",
                       "-i", str(end_music)]
        else:
            inputs += ["-t", f"{card_s + 2:.2f}", "-i", str(THEME)]
        ms = int(end_start * 1000)
        vg.append(f"[{mi}:a]loudnorm=I=-14:TP=-1.5:LRA=11,aformat=sample_rates=48000:channel_layouts=stereo,"
                  f"atrim=0:{card_s + 1:.2f},afade=t=in:d=0.8,volume={MUSIC_GAIN},adelay={ms}|{ms}[mus]")
        vg.append(f"[0:a]aformat=sample_rates=48000:channel_layouts=stereo,"
                  f"afade=t=out:st={end_start:.2f}:d={END_CARD_XFADE}[orig]")
        vg.append("[orig][mus]" + "".join(labels) + f"amix=inputs={2 + len(labels)}:normalize=0:duration=longest,"
                  f"apad=whole_dur={total:.2f},atrim=0:{total:.2f},afade=t=out:st={total - FADE_OUT:.2f}:d={FADE_OUT}[aout]")
        body = work / "wrapped.mp4"
        run([ffmpeg, "-v", "error", "-y", *inputs, "-filter_complex", ";".join(vg), "-map", "[v]", "-map", "[aout]",
             "-t", f"{total:.2f}", *VIDEO_OUT, *AUDIO_OUT, str(body)])
        if opener:
            add_opener(ffmpeg, body, out)
        else:   # fast-start shorts (Nov 2026 analytics: viewers swiped away during the opener)
            run([ffmpeg, "-v", "error", "-y", "-i", str(body), "-c", "copy", "-movflags", "+faststart", str(out)])
    print(f"{out}  {total + (OPENER_SECONDS if opener else 0):.1f}s")


LOSSLESS = ["-c:v", "libx264", "-qp", "0", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-r", str(FPS), "-an"]


def _input_groups(inputs):
    """Split a flat ffmpeg input list into one argument group per input (each group ends with '-i <path>')."""
    groups, cur = [], []
    it = iter(inputs)
    for tok in it:
        cur.append(tok)
        if tok == "-i":
            cur.append(next(it))
            groups.append(cur)
            cur = []
    return groups


def prerender_base(ffmpeg, work, inputs, vgraph, durs, card_s):
    """The episode's picture (every shot, crossfaded, then the end card) as one lossless file, built without ever
    decoding more than two clips at once: each shot and the card are rendered to their own file from their own chain
    in vgraph (shots first, card last; each chain reads one input), each crossfade is rendered from just the two
    overlapping tails, and the pieces are joined in order. Same timeline as the old single xfade chain."""
    groups = _input_groups(inputs)
    segs = []
    for k, chain in enumerate(vgraph):   # len(durs) shot chains, then the card chain
        idx = int(chain[1:chain.index(":v]")])
        out_label = chain[chain.rindex("["):]
        g = groups[idx]
        chain = chain.replace(f"[{idx}:v]", "[0:v]").replace(out_label, "[out]")
        seg = work / f"seg_{k:02d}.mkv"
        dur = durs[k] if k < len(durs) else card_s
        run([ffmpeg, "-v", "error", "-y", *g, "-filter_complex", chain, "-map", "[out]", "-t", f"{dur:.3f}",
             *LOSSLESS, str(seg)])
        segs.append((seg, dur))
    overlaps = [XFADE] * (len(segs) - 2) + [END_CARD_XFADE]   # between consecutive pieces
    pieces = []

    def cut(src, a, b, name):
        out = work / name
        run([ffmpeg, "-v", "error", "-y", "-i", str(src), "-vf", f"trim=start={a:.3f}:end={b:.3f},setpts=PTS-STARTPTS",
             *LOSSLESS, str(out)])
        pieces.append(out)

    for k, (seg, dur) in enumerate(segs):
        head = overlaps[k - 1] if k > 0 else 0.0
        tail = overlaps[k] if k < len(overlaps) else 0.0
        cut(seg, head, dur - tail, f"piece_{k:02d}a.mkv")
        if k < len(overlaps):   # the crossfade into the next piece, from the two overlapping ends only
            nxt, x = segs[k + 1][0], overlaps[k]
            out = work / f"piece_{k:02d}b.mkv"
            run([ffmpeg, "-v", "error", "-y", "-i", str(seg), "-i", str(nxt), "-filter_complex",
                 f"[0:v]trim=start={dur - x:.3f},setpts=PTS-STARTPTS[a];[1:v]trim=end={x:.3f},setpts=PTS-STARTPTS[b];"
                 f"[a][b]xfade=transition=fade:duration={x}:offset=0[out]", "-map", "[out]", "-t", f"{x:.3f}",
                 *LOSSLESS, str(out)])
            pieces.append(out)
    listing = work / "pieces.txt"
    listing.write_text("".join(f"file '{p.as_posix()}'\n" for p in pieces), encoding="utf-8")
    base = work / "base.mkv"
    run([ffmpeg, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy", str(base)])
    return base


# Chapter 3, "The Siege" (Eps 14-17, Cannonfire), 2026-12-18. Outline: FarmFury_Saga_Story_Arc.md > Chapter 3.
# Art: Ep14-17_Clips/stills (Kling Image 3.0, 1 credit each), C15_Clips (two Kling 3.0 Turbo clips) and reused
# Ep05 / Ep10 / Ep12 / Ep13 clips; the how-to-play shots are real Cannonfire gameplay (scrcpy, 16 Dec), "gx" = where
# the crop sits across the landscape frame (0 = the cannon side). Voices: the *_a takes generated 2026-12-15; the
# Overlord is the stock "Brian" voice through robot_fx.py. Cluck's closing line is "Pull! Aim! TOPPLE!" (cluck_pat).
CF_SESSION = Path(r"C:\Users\Personel\Desktop\FarmFury\tools\review\sessions\ff-20261216-180845\video.mp4")
CF_SFX = Path(r"C:\Users\Personel\Desktop\FarmFury\unity\Assets\Audio")
C15 = VIDEO_DIR / "C15_Clips"


def _cf(start, use, where, lines=(), **kw):
    """where: gx (a float, full-height crop) or a gbox tuple (centre x, top, height, aspect) for a close crop."""
    pos = {"gbox": where} if isinstance(where, tuple) else {"gx": where}
    return {"gameplay": (start, use), "src": CF_SESSION, **pos, "lines": list(lines), **kw}


EPISODES.update({
    14: {
        "name": "ep14_they_built_walls",
        "cannonfire": True,
        "website_only": True,
        "clip_dir": VIDEO_DIR / "Ep14_Clips",
        "music": THEME,
        "chase_track": Path(r"C:\Users\Personel\Desktop\FarmFury_Stampede\Assets\_Project\Audio\Music\Mothership.mp3"),
        "hook": ["THEY BUILT", "WALLS"],
        "shots": [
            {"path": VIDEO_DIR / "Ep10_Clips" / "ep10_10.7_stampede.mp4", "use": 2.6, "hook": True, "hook_seconds": 2.4,
             "lines": []},
            {"image": "stills/c15a_cluck_wall.png", "use": 4.6, "push": 0.08, "lines": [
                ("cluck_14.1-14.2_a", "Okay, team, full speed, straight thro- ...oh.", 0.2)]},
            {"path": C15 / "c15a_bounce.mp4", "skip": 1.2, "use": 3.8, "sfx": [("Robot_damage.mp3", 1.3, 0.5)],
             "lines": []},
            {"image": "stills/c15a_percy.png", "use": 3.0, "push": 0.08, "lines": [
                ("percy_14.3_a", "Nope. Can't roll with THAT.", 0.3)]},
            {"path": VIDEO_DIR / "Ep13_Clips" / "ep13_13.10_walls.mp4", "use": 3.1, "chase_music": True,
             "sfx": [("RobotSpawn.mp3", 0.2, 0.4)], "lines": [
                ("bessie_14.4_a", "While we marched... they built.", 0.2)]},
            {"path": VIDEO_DIR / "Ep12_Clips" / "ep12_12.2_tundra.mp4", "use": 1.6, "hook": ["FROZEN TUNDRA"],
             "hook_at": 0.0, "hook_seconds": 1.1, "lines": []},
            {"path": VIDEO_DIR / "Ep12_Clips" / "ep12_12.3_watermill.mp4", "use": 1.6, "hook": ["WATERMILL VILLAGE"],
             "hook_at": 0.0, "hook_seconds": 1.1, "lines": []},
            {"path": VIDEO_DIR / "Ep12_Clips" / "ep12_12.4_sky.mp4", "use": 1.6, "hook": ["SKY ISLANDS"],
             "hook_at": 0.0, "hook_seconds": 1.1, "lines": []},
            {"path": VIDEO_DIR / "Ep13_Clips" / "ep13_13.6_overlord.mp4", "use": 4.0, "lines": [
                ("robot_overlord_14.5", "No more running. Let them knock.", 0.5)]},
            {"image": "stills/c15a_bessie.png", "use": 6.2, "push": 0.12, "hook": ["NEXT:", "THE FARM CANNON"],
             "hook_at": 4.0, "hook_seconds": 2.2, "lines": [
                ("bessie_14.6_a", "If we can't go through it...", 0.3),
                ("cluck_14.6_a", "...we go OVER it!", 2.3)]},
        ],
    },
    15: {
        "name": "ep15_the_farm_cannon",
        "cannonfire": True,
        "website_only": True,
        "clip_dir": VIDEO_DIR / "Ep15_Clips",
        "music": THEME,
        "hook": ["THE FARM", "CANNON"],
        "shots": [
            {"image": "stills/c15b_workshop.png", "use": 4.4, "push": 0.06, "hook": True, "hook_seconds": 2.4, "lines": [
                ("gerald_15.1_a", "Left. LEFT. My other left.", 0.3)]},
            {"image": "stills/15.2_billy.png", "use": 2.8, "push": 0.08, "lines": [
                ("billy_15.2_a", "Head first. Questions later.", 0.3)]},
            {"path": C15 / "c15c_fire.mp4", "skip": 1.0, "use": 4.0, "sfx": [(CF_SFX / "CannonShot.mp3", 1.6, 0.7)],
             "lines": []},
            {"path": VIDEO_DIR / "Ep05_Clips" / "ep05_6.2_circle.mp4", "use": 5.0, "hold": 2.4,
             "sfx": [("PowerReady.mp3", 0.3, 0.6)], "lines": [
                ("bessie_15.3_a", "The bigger the walls, the bigger our powers.", 0.2),
                ("woolly_15.3_a", "Ooh. I feel... extra fluffy.", 3.6)]},
            _cf(361.5, 4.3, (0.30, 0.30, 0.68, 1.1), [("bessie_15.4_a", "Pull back to aim. Further back, further it flies.", 0.3)],
                hook=["PULL BACK", "TO AIM"], hook_at=0.1, hook_seconds=2.0),
            _cf(262.0, 4.5, (0.62, 0.30, 0.68, 1.1), [("cluck_15.5_a", "Tap in the air... and CHAOS!", 0.3)],
                hook=["TAP!"], hook_at=1.6, hook_seconds=1.4),
            _cf(366.5, 3.4, (0.68, 0.30, 0.68, 1.1), [("bessie_cf_gravity_a", "One good hit. Gravity does the rest.", 0.3)],
                hold=2.6, hook=["NEXT:", "THREE ON THE CANNON"], hook_at=3.5, hook_seconds=2.4),
        ],
    },
    16: {
        "name": "ep16_three_on_the_cannon",
        "cannonfire": True,
        "website_only": True,
        "clip_dir": VIDEO_DIR / "Ep16_Clips",
        "music": THEME,
        "hook": ["THREE ON", "THE CANNON"],
        "shots": [
            {"image": "stills/16.1_trio.png", "use": 4.0, "push": 0.07, "hook": True, "hook_seconds": 2.4, "lines": [
                ("bessie_16.1_a", "Three of us per fortress. Choose well.", 0.9)]},
            _cf(304.5, 2.6, 0.42, hook=["PICK", "YOUR THREE"], hook_at=0.1, hook_seconds=2.3),
            _cf(426.0, 4.0, (0.60, 0.30, 0.68, 1.1), [("bessie_cf_stone_a", "Stone? That's mine.", 0.2)]),
            _cf(127.5, 3.0, (0.66, 0.30, 0.68, 1.1), [("percy_16.3_a", "Boing, boing, BOING!", 0.2)]),
            {"image": "stills/16.4_ducky.png", "use": 3.0, "push": 0.1, "lines": [
                ("ducky_16.4_a", "Just go with the flow, dude.", 0.4)]},
            _cf(370.5, 3.0, 0.5, [("cluck_16.5_a", "There's MORE?!", 1.3)]),
            _cf(435.5, 4.8, (0.62, 0.30, 0.68, 1.1), [("bessie_16.6_a", "One launch, one fortress... and a friend joins in.", 0.3)],
                hold=2.2, hook=["NEXT:", "THE KEEPS"], hook_at=5.0, hook_seconds=2.0),
        ],
    },
    17: {
        "name": "ep17_the_keeps",
        "cannonfire": True,
        "website_only": True,
        "clip_dir": VIDEO_DIR / "Ep17_Clips",
        "music": THEME,
        "chase_track": Path(r"C:\Users\Personel\Desktop\FarmFury_Stampede\Assets\_Project\Audio\Music\Mothership.mp3"),
        "hook": ["THE", "KEEPS"],
        "shots": [
            {"path": VIDEO_DIR / "Ep13_Clips" / "ep13_13.2_commander.mp4", "use": 2.4, "hook": True, "hook_seconds": 1.9,
             "lines": [("bessie_17.1_a", "Every land has a keep. Every keep has a boss.", 0.3)]},
            {"path": VIDEO_DIR / "Ep13_Clips" / "ep13_13.3_stormbaron.mp4", "use": 1.6, "hook": ["STORM BARON"],
             "hook_at": 0.0, "hook_seconds": 1.1, "lines": []},
            {"path": VIDEO_DIR / "Ep13_Clips" / "ep13_13.4_dredger.mp4", "use": 1.6, "hook": ["DEEP DREDGER"],
             "hook_at": 0.0, "hook_seconds": 1.1, "lines": []},
            {"path": VIDEO_DIR / "Ep13_Clips" / "ep13_13.5_bonk.mp4", "use": 5.0, "sfx": [("Robot_damage.mp3", 1.0, 0.5)],
             "lines": [("bessie_17.2_a", "Bosses don't fall easy. Bring the tower down under them.", 0.4)]},
            {"image": "stills/17.3_horace.png", "use": 3.6, "push": 0.1, "sfx": [("Horace_ability.mp3", 0.1, 0.8)],
             "lines": [("horace_17.3_a", "Two horseshoes. Two ringers.", 0.4)]},
            {"image": "stills/17.4_mothership.png", "use": 2.6, "push": 0.08, "chase_music": True,
             "hook": ["THE", "MOTHERSHIP"], "hook_at": 0.2, "hook_seconds": 2.2, "lines": []},
            {"path": VIDEO_DIR / "Ep13_Clips" / "ep13_13.6_overlord.mp4", "use": 3.2, "lines": [
                ("robot_overlord_17.4", "Build HIGHER.", 0.5)]},
            {"image": "stills/13.7_paidworlds.png", "use": 4.2, "push": 0.1,
             "hook": ["DUSTBOWL CANYON", "HARVEST FAIRGROUND", "CROP FACTORY"], "hook_at": 0.3, "hook_seconds": 3.8,
             "lines": [("cluck_17.5_a", "Canyons, fairgrounds, FACTORIES?", 0.3)]},
            {"path": C15 / "c15c_fire.mp4", "use": 5.0, "hold": 1.2, "sfx": [(CF_SFX / "CannonShot.mp3", 2.9, 0.7)],
             "lines": [("bessie_17.6_a", "Load her up.", 0.2),
                       ("cluck_pat_a", "Pull! Aim! TOPPLE!", 2.9)]},
        ],
    },
})


def main():
    args = sys.argv[1:]
    if "--wrap" in args:   # python make_episode.py --wrap <video> [<video> ...]
        ffmpeg = find_ffmpeg()
        for name in args[args.index("--wrap") + 1:]:
            wrap_video(ffmpeg, Path(name))
        return
    play_only = "--play-only" in args
    key = args[args.index("--episode") + 1] if "--episode" in args else "1"
    ep = EPISODES[int(key) if key.isdigit() else key]   # numbered episodes, or a single's name (e.g. "vd")
    if ep.get("cannonfire"):
        use_cannonfire_opener()
    shots = ep["shots"]
    final_path = VIDEO_DIR / "Episodes" / (ep["name"] + ("_play_only" if play_only else "") + ".mp4")
    if ep["name"].startswith(("scout_review", "drifter_review")):   # robot review seasons: Episodes/scout_reviews
        final_path = VIDEO_DIR / "Episodes" / "scout_reviews" / final_path.name
    elif ep["name"].startswith("cb_review"):   # Cluck & Bessie Review (2026-12-02)
        final_path = VIDEO_DIR / "Episodes" / "cluck_bessie_reviews" / final_path.name
    elif not key.isdigit():   # singles live in Episodes/singles, named without the "single_" prefix
        final_path = WRAP_DIR / final_path.name.removeprefix("single_")
    out_path = final_path.parent / "no_opener" / final_path.name
    ffmpeg = find_ffmpeg()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if "--opener-only" in args:
        if not out_path.exists():   # first run on an episode rendered before the opener existed
            shutil.move(str(final_path), str(out_path))
        add_opener(ffmpeg, out_path, final_path)
        print(f"{final_path}  {probe_duration(ffmpeg, final_path):.1f}s")
        return
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        end_voices, card_s = build_end_voices(ffmpeg, work, end_line=ep.get("end_line", True))
        inputs, vgraph, agraph = [], [], []
        starts, t = [], 0.0
        for i, shot in enumerate(shots):
            hold = shot.get("hold", 0.0)
            if "image" in shot:
                # A still with a slow push-in (Ken Burns), for shots where a 1-credit still is enough.
                use = shot["use"]
                dur = use + hold
                frames = int(dur * FPS)
                inputs += ["-loop", "1", "-framerate", str(FPS), "-t", f"{dur:.2f}", "-i", str(ep["clip_dir"] / shot["image"])]
                vgraph.append(f"[{i}:v]scale={W * 2}:{H * 2}:force_original_aspect_ratio=increase,crop={W * 2}:{H * 2},"
                              f"zoompan=z='1+{shot.get('push', 0.08)}*on/{frames}':x='iw/2-(iw/zoom/2)':"
                              f"y='ih/2-(ih/zoom/2)':d=1:s={W}x{H}:fps={FPS},setsar=1[v{i}]")
                agraph.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{dur}[k{i}]")
            elif "gameplay" in shot:
                g_start, use = shot["gameplay"]
                dur = use + hold
                inputs += ["-ss", f"{g_start:.2f}", "-t", f"{use:.2f}", "-i", str(shot.get("src", ep.get("gameplay")))]
                # Stampede footage ("stampede": True) needs its own crop: its controls span the whole bottom edge and the
                # coin counter sits at the top (same crop as make_gameplay_short.py --game stampede).
                gb = shot.get("gbox")   # (centre x 0-1, top 0-1, height 0-1, aspect w/h): a close crop for landscape Cannonfire
                gcrop = (f"crop=ih*{gb[2]}*{gb[3]}:ih*{gb[2]}:max(0\\,min(iw-ih*{gb[2]}*{gb[3]}\\,iw*{gb[0]}-ih*{gb[2]}*{gb[3]}/2)):ih*{gb[1]}"
                         if gb else
                         "crop=ih*0.757*1.45:ih*0.757:(iw-ih*0.757*1.45)/2:ih*0.035" if shot.get("stampede")
                         else f"crop=ih*{CROP_ASPECT}:ih:(iw-ih*{CROP_ASPECT})*{shot.get('gx', 0.5):.3f}:0")   # "gx": 0 = left edge (the cannon), 1 = right edge (Chapter 3, 2026-12-18)
                vgraph.append(f"[{i}:v]trim=0:{use},setpts=PTS-STARTPTS,"
                              f"{gcrop},setsar=1,split[gb{i}][gf{i}];"
                              f"[gb{i}]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
                              f"boxblur=24:2,eq=brightness=-0.18[gbb{i}];[gf{i}]scale={W}:-2[gff{i}];"
                              f"[gbb{i}][gff{i}]overlay=0:{PICTURE_CENTER_Y}-h/2,fps={FPS},setsar=1,"
                              f"tpad=stop_mode=clone:stop_duration={hold}[v{i}]")
                agraph.append(f"[{i}:a]atrim=0:{use},asetpts=PTS-STARTPTS,volume={GAMEPLAY_GAIN},"
                              "aformat=sample_rates=48000:channel_layouts=stereo,"
                              f"apad=whole_dur={dur}[k{i}]")
            else:
                clip = Path(shot["path"]) if "path" in shot else ep["clip_dir"] / shot["file"]
                if not clip.exists():
                    raise FileNotFoundError(clip)
                inputs += ["-i", str(clip)]
                skip = shot.get("skip", 0.0)
                dur = shot["use"] + hold
                zoom = ""
                if shot.get("hold_zoom") and hold:
                    # Slow push-in that starts when the clip freezes: zoompan with d=1 keeps one output frame per
                    # input frame, so it only changes the framing.
                    n0 = int(shot["use"] * FPS)
                    zoom = (f",zoompan=z='if(lt(on,{n0}),1,1+0.12*(on-{n0})/{max(1, int(hold * FPS))})':"
                            f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={W}x{H}:fps={FPS}")
                if shot.get("fit"):
                    # A square or landscape clip (the singles): the whole picture, full width, centred at
                    # FIT_CENTER_Y on a blurred, darkened copy of itself. "crop" (fractions x, y, w, h) trims
                    # first, e.g. to cut off a Kling watermark.
                    cx, cy, cw, ch = shot.get("crop", (0, 0, 1, 1))
                    vgraph.append(f"[{i}:v]trim={skip}:{skip + shot['use']},setpts=PTS-STARTPTS,fps={FPS},"
                                  f"crop=iw*{cw}:ih*{ch}:iw*{cx}:ih*{cy},setsar=1,split[fa{i}][fb{i}];"
                                  f"[fa{i}]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
                                  f"boxblur=24:2,eq=brightness=-0.2[fbg{i}];[fb{i}]scale={W}:-2:flags=lanczos[ffg{i}];"
                                  f"[fbg{i}][ffg{i}]overlay=0:{FIT_CENTER_Y}-h/2,setsar=1,"
                                  f"tpad=stop_mode=clone:stop_duration={hold}{zoom},setsar=1[v{i}]")
                else:
                    vgraph.append(f"[{i}:v]trim={skip}:{skip + shot['use']},setpts=PTS-STARTPTS,fps={FPS},"
                                  f"scale={W}:{H}:flags=lanczos,setsar=1,"
                                  f"tpad=stop_mode=clone:stop_duration={hold}{zoom},setsar=1[v{i}]")
                if has_audio(ffmpeg, clip):
                    agraph.append(f"[{i}:a]atrim={skip}:{skip + shot['use']},asetpts=PTS-STARTPTS,"
                                  "aformat=sample_rates=48000:channel_layouts=stereo,"
                                  f"apad=whole_dur={dur}[k{i}]")
                else:
                    agraph.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{dur}[k{i}]")
            shot["_dur"] = dur
            starts.append(t)
            t += dur - XFADE
        clips_end = t + XFADE

        # End card: a still with a slow push-in, crossfaded in after the last clip.
        end_png = work / "end_card.png"
        build_end_card(end_png, play_only, cannonfire=True,   # the three-game card on every episode (2026-11-22)
                       website_only=ep.get("website_only", False))
        ei = inputs.count("-i")
        inputs += ["-loop", "1", "-framerate", str(FPS), "-t", f"{card_s:.2f}", "-i", str(end_png)]
        frames = int(card_s * FPS)
        vgraph.append(f"[{ei}:v]scale={W * 2}:{H * 2},zoompan=z='1+0.04*on/{frames}':x='iw/2-(iw/zoom/2)':"
                      f"y='ih/2-(ih/zoom/2)':d=1:s={W}x{H}:fps={FPS},setsar=1[vend]")
        end_start = clips_end - END_CARD_XFADE
        total = end_start + card_s

        # Join with crossfades. The picture is built first as its own file (prerender_base): one xfade chain over every
        # clip at once made ffmpeg decode all of them in parallel and hold each later clip's frames until its
        # crossfade, which ran out of memory on Ep 11 (10 shots, 7.7 GB PC). The audio still crossfades here.
        acur = "k0"
        for i in range(1, len(shots)):
            agraph.append(f"[{acur}][k{i}]acrossfade=d={XFADE}[ka{i}]")
            acur = f"ka{i}"
        base = prerender_base(ffmpeg, work, inputs, vgraph, [s["_dur"] for s in shots], card_s)
        vgraph = []   # the per-shot picture chains now live in the base file; their inputs stay for the audio
        bi = inputs.count("-i")
        inputs += ["-i", str(base)]
        vgraph.append(f"[{bi}:v]setsar=1[base]")
        cur = "base"

        # Hook text over the cold open ("hook": True uses the episode's hook; a list gives a shot its own, e.g. a
        # "Next episode" tag on the sign-off).
        for si, shot in enumerate(shots):
            if shot.get("hook"):
                hook_png = work / f"hook_{si}.png"
                build_hook(hook_png, ep["hook"] if shot["hook"] is True else shot["hook"])
                hi = inputs.count("-i")
                inputs += ["-i", str(hook_png)]
                a = starts[si] + shot.get("hook_at", 0.0)   # hook_at: seconds into the shot (e.g. a "NEXT:" tag at the end)
                b = a + shot.get("hook_seconds", shot["_dur"] - XFADE - 0.05 - shot.get("hook_at", 0.0))
                vgraph.append(f"[{cur}][{hi}:v]overlay=0:0:enable='between(t,{a:.2f},{b:.2f})'[h{hi}]")
                cur = f"h{hi}"

        # Combo banners ("banner": (file in Sprites/UI, seconds into the shot, seconds shown[, centre y[, width]])),
        # popped on with the game's combo sound.
        for si, shot in enumerate(shots):
            if shot.get("banner"):
                name, at, secs, *where = shot["banner"]
                banner_png = work / f"banner_{si}.png"
                build_banner(banner_png, COMBO_BANNERS / name, *where)
                bi = inputs.count("-i")
                inputs += ["-i", str(banner_png)]
                a = starts[si] + at
                vgraph.append(f"[{cur}][{bi}:v]overlay=0:0:enable='between(t,{a:.2f},{a + secs:.2f})'[bn{bi}]")
                cur = f"bn{bi}"
                if ep.get("banner_jingle", True):   # off for the Cluck & Bessie Review (user, 2026-12-02)
                    shot.setdefault("sfx", []).append(("Combo.mp3", at, 0.8))

        # Voices and captions at absolute times.
        voice_labels = []
        timed_lines = [(si, starts[si], line) for si, shot in enumerate(shots) for line in shot["lines"]
                       if _recorded(line[0])]
        for li, (si, base, (stem, text, at, *part)) in enumerate(timed_lines):
            path, d = prepare_voice(ffmpeg, stem, work)
            if part:
                lo, hi = part[0]
                cut = work / f"{stem}_{li}_part.wav"
                run([ffmpeg, "-v", "error", "-y", "-i", str(path), "-af",
                     f"atrim={lo}:{hi},asetpts=PTS-STARTPTS,afade=t=in:d=0.03,afade=t=out:st={hi - lo - 0.08:.2f}:d=0.08",
                     str(cut)])
                path, d = cut, hi - lo
            a = base + at
            if text:
                cap = work / f"{stem}_{li}_cap.png"
                build_caption(stem, text, cap, shots[si].get("caption_y", 1500))
                vi = inputs.count("-i")
                inputs += ["-i", str(cap)]
                vgraph.append(f"[{cur}][{vi}:v]overlay=0:0:enable='between(t,{a:.2f},{a + d + 0.25:.2f})'[o{vi}]")
                cur = f"o{vi}"
            ai = inputs.count("-i")
            inputs += ["-i", str(path)]
            ms = int(a * 1000)
            agraph.append(f"[{ai}:a]adelay={ms}|{ms}[vo{ai}]")
            voice_labels.append(f"[vo{ai}]")
            print(f"  {a:5.1f}-{a + d:5.1f}s  {stem}")
        for path, at, d in end_voices:
            ai = inputs.count("-i")
            inputs += ["-i", str(path)]
            ms = int((end_start + at) * 1000)
            agraph.append(f"[{ai}:a]adelay={ms}|{ms}[vo{ai}]")
            voice_labels.append(f"[vo{ai}]")
            print(f"  {end_start + at:5.1f}-{end_start + at + d:5.1f}s  end card: {path.stem}")

        # Sound effects at absolute times (not part of the voice key, so they don't duck the music).
        sfx_labels = []
        for si, shot in enumerate(shots):
            for name, at, gain in shot.get("sfx", []):
                fi = inputs.count("-i")
                inputs += ["-i", str(SFX / name)]
                ms = int((starts[si] + at) * 1000)
                agraph.append(f"[{fi}:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={gain},"
                              f"adelay={ms}|{ms}[sfx{fi}]")
                sfx_labels.append(f"[sfx{fi}]")
                print(f"  {starts[si] + at:5.1f}s       sfx {name}")
        if sfx_labels:
            agraph.append("".join(sfx_labels) + f"amix=inputs={len(sfx_labels)}:normalize=0,apad=whole_dur={total:.2f},atrim=0:{total:.2f}[sfx]")
        else:
            agraph.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{total:.2f}[sfx]")

        # Music: the theme for the story, the chase music from the robots' arrival until the gameplay (which has
        # its own game music) or the end card, then the theme again under the end card.
        game_at = next((starts[i] for i, s in enumerate(shots) if "gameplay" in s), end_start)   # no gameplay: up to the end card
        if ep.get("music_through"):   # gameplay is cut in among other shots (the Scout Reviews): keep the bed going
            game_at = end_start
        chase_at = next((starts[i] for i, s in enumerate(shots) if s.get("chase_music")), game_at)   # optional
        level = "loudnorm=I=-14:TP=-1.5:LRA=11,aformat=sample_rates=48000:channel_layouts=stereo"
        m1, m2, m3 = (inputs.count("-i") + k for k in range(3))
        chase_len = game_at - chase_at
        # Looped (in case a stretch outlasts the track) but capped with -t: an endless input kept ffmpeg reading
        # long after its atrim had ended, turning a ~2 min render into 10+ min or a hang.
        # A track shorter than its stretch is looped into a wav first: looping it with -stream_loop inside this
        # many-input render froze ffmpeg at the loop point (Ep 12: a 24.9 s chase track under a 34.6 s chase).
        chase_src = Path(ep.get("chase_track", CHASE_MUSIC))
        if chase_len > 0 and probe_duration(ffmpeg, chase_src) < chase_len + 2:
            looped = work / "chase_looped.wav"
            run([ffmpeg, "-v", "error", "-y", "-nostdin", "-stream_loop", "-1", "-i", str(chase_src),
                 "-t", f"{chase_len + 2:.2f}", "-ar", "48000", "-ac", "2", str(looped)])
            chase_src = looped
        inputs += ["-stream_loop", "-1", "-t", f"{chase_at + 2:.2f}", "-i", str(ep["music"]),
                   "-t", f"{max(chase_len, 0) + 2:.2f}", "-i", str(chase_src),
                   "-t", f"{card_s + 2:.2f}", "-i", str(THEME)]
        story_bed = chase_at >= 1.0   # the chase can open the episode (Ep 12): then there is no story bed before it
        if story_bed:
            agraph.append(f"[{m1}:a]{level},atrim=0:{chase_at + 0.5:.2f},afade=t=in:d=1,"
                          f"afade=t=out:st={chase_at - 0.3:.2f}:d=0.8[mu1]")
        else:   # a silent stub (anullsink here stalled the whole render)
            agraph.append(f"[{m1}:a]{level},atrim=0:0.1,volume=0[mu1]")
        if chase_len > 0:
            agraph.append(f"[{m2}:a]{level},atrim=0:{chase_len + 0.6:.2f},afade=t=in:d=0.5,"
                          f"afade=t=out:st={chase_len - 0.3:.2f}:d=0.8,adelay={int(chase_at * 1000)}|{int(chase_at * 1000)}[mu2]")
        else:   # no chase stretch: the input is still opened (indices stay fixed) but not used
            agraph.append(f"[{m2}:a]anullsink")
        agraph.append(f"[{m3}:a]{level},atrim=0:{card_s + 1:.2f},afade=t=in:d=0.8,"
                      f"adelay={int(end_start * 1000)}|{int(end_start * 1000)}[mu3]")
        beds = "[mu1]" + ("[mu2]" if chase_len > 0 else "") + "[mu3]"
        agraph.append(f"{beds}amix=inputs={len(beds) // 5}:normalize=0,apad=whole_dur={total:.2f},atrim=0:{total:.2f},volume={MUSIC_GAIN}[mus]")

        agraph.append("".join(voice_labels) + f"amix=inputs={len(voice_labels)}:normalize=0,apad,"
                      f"atrim=0:{total:.2f},asplit=3[vox][key][key2]")
        agraph.append(f"[{acur}]volume={AMBIENCE},apad,afade=t=out:st={end_start:.2f}:d={END_CARD_XFADE},atrim=0:{total:.2f}[amb]")
        agraph.append("[mus][key]sidechaincompress=threshold=0.02:ratio=8:attack=15:release=400[mbed]")
        agraph.append("[amb][key2]sidechaincompress=threshold=0.02:ratio=8:attack=15:release=400[abed]")
        agraph.append("[mbed][abed][vox][sfx]amix=inputs=4:normalize=0:duration=first,"
                      f"loudnorm=I=-14:TP=-1.5:LRA=11,afade=t=out:st={total - FADE_OUT:.2f}:d={FADE_OUT}[a]")
        fade_in = f"fade=t=in:d={ep.get('fade_in', 0.4)}," if ep.get("fade_in", 0.4) else ""   # 0 = start on a full frame
        vgraph.append(f"[{cur}]{fade_in}fade=t=out:st={total - FADE_OUT:.2f}:d={FADE_OUT},format=yuv420p[v]")

        # Two passes: the sound mix to a wav, then the picture with that wav. One combined pass froze ffmpeg 9
        # for good on Ep 12 (each half rendered fine on its own).
        mix = work / "mix.wav"
        run([ffmpeg, "-v", "error", "-y", "-nostdin", *inputs, "-filter_complex", ";".join(agraph),
             "-map", "[a]", "-t", f"{total:.2f}", "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", str(mix)])
        mix_index = inputs.count("-i")
        run([ffmpeg, "-v", "error", "-y", "-nostdin", *inputs, "-i", str(mix), "-filter_complex", ";".join(vgraph),
             "-map", "[v]", "-map", f"{mix_index}:a", "-t", f"{total:.2f}", *VIDEO_OUT, *AUDIO_OUT,
             "-movflags", "+faststart", str(out_path)])
    if ep.get("opener", True):
        add_opener(ffmpeg, out_path, final_path)
        print(f"{final_path}  {total + OPENER_SECONDS:.1f}s")
    else:   # fast-start shorts (2026-12-02 analytics): no opener, the hook is on frame 1
        shutil.copy(out_path, final_path)
        print(f"{final_path}  {total:.1f}s")


if __name__ == "__main__":
    main()
