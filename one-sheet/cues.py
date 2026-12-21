"""Single source of truth for picture/sound sync. Seconds on the 15 s master clock; 120 bpm, so a beat is 0.5 s."""
BPM, BEAT, DUR = 120, .5, 15.0
# scene 1
ORDER = [3, 5, 1, 7, 0, 8, 2, 6, 10, 9, 11]                      # grid index in arrival order (hero = 4 is already there)
ARRIVE = {i: .50 + .043 * k for k, i in enumerate(ORDER)}        # shirts brake into the grid
POP = 1.0                                                        # "12 SHIRTS."
# scene 2
SEPARATE = {i: 2.02 + .018 * i for i in range(12)}; SHIRTS_OUT = 2.20; UNROLL = (2.30, 2.86)
LAND = [(r, c, 2.56 + r * .075 + c * .022) for r in range(6) for c in range(2)]
SLAM_A, SLAM_B = 3.0, 3.25                                       # "1 GANG" / "SHEET."
DIVE = (4.02, 4.52)
# scene 3
PASS = .25; WORDS3 = [('VIBRANT COLOR.', 4.75), ('SHARP DETAIL.', 5.50), ('READY TO PRESS.', 6.25)]; LIFT = (6.30, 7.0)
# scene 4
TOUCH, PRESS, OPEN = 7.40, 7.50, 8.0; PEEL = (8.30, 9.64)
# scene 5
TURN5 = [.62, .74, .86, .98, 1.10]; WORDS5 = [('YOUR DESIGNS.', 10.50), ('YOUR BRAND.', 11.25)]; RED_GO = (11.82, 12.42)
# scene 6
LOGO, WORDMARK, URL, LINES, OUT = 12.50, 12.75, 13.25, [13.50, 13.625, 13.75], 14.70
