"""Where the beginning of the game happens on the lane: writes SourceArt/World/Lane/story.json, which setup_project.py reads. Metres: x along the road, y to the south.
   python3 story_spots.py"""
import sys, os, json; sys.argv = ['lane.py', 'none']; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from lane import G, OUT; import numpy as np
at = lambda x, y, up=0.: [round(x*100, 1), round(y*100, 1), round((float(G(x, y))+up)*100, 1)]
V = json.load(open(OUT+'village.json')); L, M = json.load(open(OUT+'layout.json')), json.load(open(OUT+'more.json'))
def top(x, y): s = min(L['solid']+M['solid'], key=lambda q: abs(q[0]-x*100)+abs(q[1]-y*100)); return [s[0], s[1], round(s[2]+s[5]/2-6, 1)] # on top of whatever stands there
# The third fire is on the tavern's red awning.
story = dict(wake=at(-4.2, 11.2), wake_yaw=-78,
    arms=[dict(kind='SWORD', at=at(-3.7, 9.0, .035), yaw=24), dict(kind='BOW', at=at(-2.8, 9.5, .035), yaw=-52), dict(kind='STAFF', at=at(-4.7, 8.8, .05), yaw=68)],
    # x, y, z, yaw, which part of the village, what he is about (0 watches, 1 breaks a door in, 2 lies among the dead), and his own name in saved games, which never changes (Docs/SiegeMission.md).
    posts=[[*at(-.3, .6), 0, 0, 0, 'Road1'], [*at(2.2, -.9), 200, 0, 0, 'Road2'],
        # The square: five who stand apart and look different ways.
        [*at(6.4, .9), 150, 1, 0, 'Square1'], [*at(8.6, -1.7), 250, 1, 0, 'Square2'], [*at(10.4, 1.3), 80, 1, 0, 'Square3'], [*at(12.6, -.8), 200, 1, 0, 'Square4'], [*at(13.4, 1.0), 20, 1, 0, 'Square5'],
        # The lane beyond it: two pull at the boards by the broken cart, two stand further on in the smoke. It is long and open, and they come one behind the other.
        # The doors of the northern houses are left out: from the game's camera whoever stands there is behind a roof.
        [*at(17.2, -1.55), 270, 4, 1, 'Lane1'], [*at(18.2, -1.35), 250, 4, 1, 'Lane2'], [*at(20.6, .2), 180, 4, 0, 'Lane3'], [*at(22.4, -.7), 160, 4, 0, 'Lane4'],
        # The smith's door, at the end of the village: four with their backs to the lane.
        [*at(27.9, 7.1), 70, 2, 1, 'Smithy1'], [*at(27.1, 7.2), 50, 2, 1, 'Smithy2'], [*at(26.0, 6.1), 100, 2, 0, 'Smithy3'], [*at(26.4, 1.2), 180, 2, 0, 'Smithy4'],
        # The merchant's corner: it looks empty.
        [*at(17.6, 5.6), 40, 3, 2, 'Stall1'], [*at(19.0, 6.3), 200, 3, 2, 'Stall2'], [*at(20.9, 5.5), 310, 3, 2, 'Stall3'], [*at(22.0, 6.1), 200, 3, 0, 'Stall4']],
    # answer: so many more come when one of a place's own is left, and through which gates (0 west, 1 east, 2 side lane, 3 the far end). The smith's helpers come up behind him.
    fronts=[dict(name='Road', group=0, heart=at(1.2, .2), reach=300, door=at(1.2, .2), wake=at(-.6, .2)),
        dict(name='Square', group=1, heart=at(10.0, .3), reach=560, door=at(9.1, 3.1), wake=at(7.2, .4), answer=4, answer_gates=[0, 1]),
        dict(name='Lane', group=4, heart=at(19.4, -.2), reach=460, door=at(17.4, -2.65, .9), wake=at(15.2, .2), answer=3, answer_gates=[3, 2]),
        dict(name='Smithy', group=2, heart=at(26.6, 6.2), reach=560, door=at(28.5, 8.6, 1.2), wake=at(24.0, 1.0), answer=3, answer_gates=[1], who='SMITH', run=[at(27.8, 7.1), at(26.4, 6.4), at(23.9, 6.1), at(20.4, 5.7), at(16.6, 5.4), at(14.4, 4.5), at(14.2, 3.1), at(14.4, 1.5), at(11.8, 1.3), at(9.2, 1.6), at(9.0, 2.05)]),
        dict(name='Stall', group=3, heart=at(19.4, 5.2), reach=430, door=at(21.0, 8.3, 1.2), wake=at(16.4, 1.4), answer=3, answer_gates=[1, 0], who='MERCHANT', run=[at(20.8, 6.6), at(19.4, 5.8), at(16.6, 5.4), at(14.4, 4.5), at(14.2, 3.1), at(14.4, 1.5), at(11.8, 1.3), at(9.2, 1.6), at(9.0, 2.05)])],
    tavern=at(8.9, 3.4, 1.2), threshold=at(8.9, 1.9), gates=[at(-1.6, .3), at(22.6, .2), at(19.4, 5.6), at(27.0, .4)],
    leader=at(27.4, .1), fires=[top(17.35, 3.0), top(5.2, 3.6), V['burning'], top(28.17, 4.8)])
json.dump(story, open(OUT+'story.json', 'w'), indent=1); print(json.dumps(story))
