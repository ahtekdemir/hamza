"""Single source of truth for timing. Picture and sound both read from here.

120 BPM, one beat = 0.5 s, bar lines at 1, 3, 5 ... 19 s. The film is exactly 20 s (40 beats),
so the last bar runs straight into the first one when the reel loops.
"""
import json
import sys

DUR = 20.0
BEAT = 0.5

# scene starts
ONE, SHIRT, BUT, MIN = 0.0, 0.5, 1.0, 1.5
YANK = 3.0
CARDS = 5.5
HERD = 8.0
JUST, WHOLE, POUR, MINIMUMS, NO = 7.98, 8.60, 9.08, 9.50, 9.625   # last two: when the words land
PRINT = 10.5
SHIP = 11.5
PRESS = 12.5
SLAM = 13.0
PEEL = 14.0
REVEAL = 15.0
FOLD = 16.0
TILE = 17.0
LOOP = 19.6

# the counter runs 1 -> 24 and one shirt pops out per number
COUNT0, COUNT1 = 1.66, 2.26
COUNT_POW = 1.35


def count_at(t):
    u = min(1.0, max(0.0, (t - COUNT0) / (COUNT1 - COUNT0)))
    return 1 + 23 * u ** COUNT_POW


def clone_time(k):
    """When clone k (1..23) pops out, i.e. when the counter reaches k + 1."""
    return COUNT0 + (COUNT1 - COUNT0) * ((k - 0.35) / 23) ** (1 / COUNT_POW)


CUES = [
    # time, name, what is on screen, suggested sound, level 0..1
    (0.000, 'hit_one', '"one" + navy shirt pop toward camera on red', 'big stomp + clap, short', 1.0),
    (0.500, 'hit_shirt', '"shirt" slides in from right, cream', 'stomp + clap, slightly higher', 0.9),
    (0.700, 'dot_land', 'smiling sun drops onto the i as its dot', 'cute pop / pluck', 0.6),
    (1.000, 'hit_but', '"one shirt but the" rises, red', 'stomp', 0.8),
    (1.500, 'hit_min', '"minimum is .." cream, counter starts', 'stomp, lower', 0.9),
] + [(round(clone_time(k), 3), 'pop_%02d' % k, 'shirt clone pops out', 'tiny pop, pitch rises one step each time', 0.35) for k in range(1, 24)] + [
    (2.300, 'count_end', 'counter lands on 24 and the ? pops', 'comic "bonk" / low brass stab', 0.8),
    (2.340, 'lasso_spin', 'lasso whirls in from top right (0.3 s)', 'rope whirl: two or three quick whooshes', 0.7),
    (2.660, 'lasso_drop', 'loop drops round the pile', 'soft leather thud', 0.6),
    (2.760, 'lasso_tight', 'loop cinches the pile', 'rope creak, rising', 0.7),
    (3.000, 'yank', 'pile and text ripped off to the right', 'WHIP CRACK + whoosh; MUSIC DROPS IN here', 1.0),
    (3.150, 'phone_rise', 'phone swings up from below; "not at cowboy dtf."', 'soft whoosh up', 0.5),
    (3.960, 'dot_upload', 'sun lands on the shirt in the phone', 'satisfying blip + sparkle', 0.7),
    (4.120, 'toast', '"my-idea.png" label pops up on the phone', 'soft pop, a note above dot_upload', 0.35),
    (4.220, 'qty_out', 'quantity box jumps out of the phone, large', 'soft whoop up', 0.45),
    (4.300, 'qty_one', 'the "1" bounces', 'UI tick / wood block', 0.5),
    (4.600, 'qty_back', 'box flies back into the phone', 'tiny swish', 0.3),
    (4.750, 'tap', 'button tap', 'UI tap', 0.5),
    (4.820, 'added', '"Added!" with sparks', 'bright little ding with sparkle', 0.55),
    (5.160, 'whip_down', 'camera whips down from phone to cards, fastest at 5.36, still at 5.60', 'whoosh, peak at 5.36', 0.6),
    (5.520, 'cards', 'cards settle', 'double soft thump', 0.5),
    (5.420, 'rope_a', 'rope runs round card "shirts"', 'rope slide', 0.35),
    (5.750, 'pop_shirt', 'printed shirts pop out of the card', 'pop', 0.6),
    (6.150, 'pan_b', 'camera pans to "tumblers", rope runs along', 'light whoosh', 0.4),
    (6.500, 'pop_tumbler', 'tumbler pops', 'pop + tiny metal ting', 0.6),
    (6.900, 'pan_c', 'camera pans to "gang sheets"', 'light whoosh', 0.4),
    (7.250, 'pop_sheet', 'long gang sheet unrolls', 'paper roll + pop', 0.6),
    (7.500, 'sheet_hop', 'sun jumps off the sheet', 'tiny boing up', 0.4),
    (7.600, 'circle', 'red circle grows to full screen', 'riser swell', 0.5),
    (8.115, 'catch', 'navy shirt catches the sun', 'pop with sparkle', 0.6),
    (13.200, 'peel_word', '"peel" pops up on the steam', 'pop', 0.4),
    (8.000, 'whip_one', 'one shirt whips up, "just one?"', 'whoosh up + thump', 0.8),
    (8.625, 'whip_herd', 'herd fans out, "whole herd?"', 'triple flutter + "yeehaw" style whistle or cowbell run', 0.8),
    (9.100, 'pour', 'cream liquid pours down', 'liquid swoosh', 0.5),
    (9.500, 'land_minimums', '"minimums." lands', 'bouncy thump', 0.8),
    (9.625, 'land_no', '"no" lands on top of it: the main message', 'bigger thump + bright chord', 1.0),
    (10.250, 'slide_left', 'scene slides away left', 'whoosh', 0.4),
    (10.500, 'printer_in', 'printer slides in, "we print it."', 'soft clunk', 0.6),
    (10.750, 'print_1', 'film feeds out, step 1 of 4', 'printer zzt', 0.5),
    (10.875, 'print_2', 'step 2', 'printer zzt', 0.5),
    (11.000, 'print_3', 'step 3', 'printer zzt', 0.5),
    (11.125, 'print_4', 'step 4', 'printer zzt, resolves', 0.5),
    (11.500, 'run_in', 'cowboy runs in from right, "we ship it."', 'whoosh', 0.7),
    (11.500, 'step_1', 'boot lands', 'boot step on wood, light', 0.4),
    (11.750, 'step_2', 'boot lands', 'boot step', 0.5),
    (12.000, 'step_3', 'boot lands', 'boot step', 0.5),
    (12.250, 'step_4', 'boot lands, he winds up', 'boot step', 0.5),
    (11.750, 'nationwide', '"nationwide" label pops', 'pop', 0.5),
    (12.300, 'run_out', 'he dashes off left, legs whirling', 'very fast light steps + cartoon zip', 0.6),
    (12.500, 'hit_press', '"press" and the hot plate slide in', 'stomp + clap', 0.8),
    (12.550, 'you', '"you" pops up on top of "press"', 'small pop', 0.3),
    (12.720, 'windup', 'hot plate winds up: rises a little', 'short creak or ratchet going up (0.15 s)', 0.4),
    (13.000, 'slam', 'heat press slams shut', 'HUGE low thud + metal clank; MUSIC STOPS (bed only)', 1.0),
    (13.060, 'steam', 'steam bursts out both sides (0.5 s)', 'tsssss', 0.6),
    (13.450, 'lift', 'steam parts, close-up of the shirt appears', 'airy whoosh opening out', 0.4),
    (13.700, 'corner', 'film corner lifts and trembles', 'tiny sticky tick', 0.4),
    (14.000, 'peel', 'one long peel, corner to corner, until 14.90', 'ASMR sticky peel, rising in pitch and speed', 0.9),
    (14.900, 'film_off', 'film snaps away', 'snap / flick', 0.6),
    (15.000, 'reveal', 'HOWDY shirt on red', 'FULL BAND HIT, music back, warm chord + twang lick', 1.0),
    (15.500, 'wink', 'printed sun winks', 'ding / sparkle', 0.7),
    (16.000, 'fold_1', 'left side folds behind', 'cloth flap', 0.6),
    (16.167, 'fold_2', 'right side folds', 'cloth flap', 0.6),
    (16.333, 'fold_3', 'bottom folds up', 'cloth flap', 0.6),
    (16.550, 'shrink', 'red screen shrinks to a tile', 'reverse whoosh', 0.5),
    (17.000, 'tile_pop', 'logo tile pops', 'pop + chord', 0.8),
    (17.250, 'tagline', '"your idea. our ink." letters', 'light arpeggio', 0.4),
    (17.500, 'pill', 'cowboydtf.com button grows', 'pluck', 0.5),
    (17.920, 'ink_drop', 'teal ink drop lands as the dot of "ink"', 'small water plip', 0.35),
    (18.260, 'sun_hop', 'sun hops off the i of "idea"', 'tiny boing up', 0.3),
    (18.500, 'bounce_1', 'sun lands on "cow" of the address, letters dip', 'plucked note 1 of a rising 4-note tune, soft', 0.45),
    (18.750, 'bounce_2', 'lands on "boy"', 'note 2', 0.45),
    (19.000, 'bounce_3', 'lands on "dtf"', 'note 3', 0.5),
    (19.250, 'tap_end', 'lands on ".com" and pushes the button in', 'note 4 (home note) + UI tap', 0.6),
    (19.340, 'sun_off', 'sun shoots up out of the frame', 'quick zip up', 0.3),
    (19.550, 'loop_out', 'tile swells to full red, first scene grows out of it', 'riser into the 0.000 hit', 0.6),
]

if __name__ == '__main__':
    out = [dict(t=c[0], name=c[1], picture=c[2], sound=c[3], level=c[4]) for c in sorted(CUES, key=lambda c: c[0])]
    text = json.dumps(dict(duration=DUR, bpm=120, bar_lines=[1 + 2 * i for i in range(10)], cues=out), indent=1)
    open(sys.argv[1], 'w').write(text) if len(sys.argv) > 1 else print(text)
