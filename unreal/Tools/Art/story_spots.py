"""Where the beginning of the game happens on the lane: writes SourceArt/World/Lane/story.json, which setup_project.py reads. Metres: x along the road, y to the south.
   python3 story_spots.py"""
import sys, os, json; sys.argv = ['lane.py', 'none']; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from lane import G, OUT; import numpy as np
at = lambda x, y, up=0.: [round(x*100, 1), round(y*100, 1), round((float(G(x, y))+up)*100, 1)]
V = json.load(open(OUT+'village.json')); L, M = json.load(open(OUT+'layout.json')), json.load(open(OUT+'more.json'))
def top(x, y): s = min(L['solid']+M['solid'], key=lambda q: abs(q[0]-x*100)+abs(q[1]-y*100)); return [s[0], s[1], round(s[2]+s[5]/2-6, 1)] # on top of whatever stands there
# The third fire is on the tavern's red awning.
story = dict(wake=at(-4.2, 11.2), wake_yaw=-78,
    arms=[dict(kind='SWORD', at=at(-3.7, 9.0, .035), yaw=24), dict(kind='BOW', at=at(-2.8, 9.5, .035), yaw=-52), dict(kind='STAFF', at=at(-4.7, 8.8, .05), yaw=68)],
    # One by himself on the road, then twos and threes, each group out of earshot of the next.
    posts=[[*at(-.3, .6), 0, 0], [*at(3.7, -.2), 160, 1], [*at(5.3, 1.5), 210, 1], [*at(8.8, 1.6), 200, 2], [*at(10.9, -.5), 150, 2], [*at(12.6, 1.5), 240, 2], [*at(17.0, .3), 170, 3], [*at(19.7, 1.1), 200, 3], [*at(22.5, -.2), 180, 3]],
    leader=at(27.4, .1), fires=[top(17.35, 3.0), top(5.2, 3.6), V['burning'], top(28.17, 4.8)])
json.dump(story, open(OUT+'story.json', 'w'), indent=1); print(json.dumps(story))
