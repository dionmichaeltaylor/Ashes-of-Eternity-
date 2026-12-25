"""Who is being made. vessel_shape.py, vessel_game.py and vessel_check.py read this: WHO=smith python3 vessel_shape.py
All stand on the same skeleton and move by the same recordings. They are working roles, not characters with names."""
import os
WHO = os.environ.get('WHO', 'vessel'); M = 'macrodetails/'; YM, OM = M+'universal-male-young-', M+'universal-male-old-'
FACE = {'head/head-fat-decr': .45, 'head/head-rectangular': .35, 'cheek/l-cheek-bones-incr': .5, 'cheek/r-cheek-bones-incr': .5, 'cheek/l-cheek-volume-decr': .6, 'cheek/r-cheek-volume-decr': .6, 'eyes/l-eye-bag-incr': .5, 'eyes/r-eye-bag-incr': .5}
SPECS = dict(
    vessel=dict(name='Vessel', shape={M+'caucasian-male-young': .55, M+'caucasian-male-old': .45, YM+'averagemuscle-averageweight': .45, YM+'averagemuscle-minweight': .55, 'head/head-age-incr': .25, 'chin/chin-prominent-incr': .3, 'chin/chin-width-incr': .25, 'torso/torso-vshape-incr': .35, **FACE},
        cuff=(.80, .62), hem=.352, girth=1., skin=(.285, .182, .130), stubble=.72, scalp=.93, locks=3000, beard=0, hair=(.0105, .0078, .0060), grey=0., holes=1., tone={}, patches=1),
    # broad and heavy in the arm, bald, a short thick beard, sleeves above the elbow, a leather apron black with use
    smith=dict(name='Smith', shape={M+'caucasian-male-young': .30, M+'caucasian-male-old': .70, YM+'maxmuscle-averageweight': .55, OM+'maxmuscle-maxweight': .45, 'head/head-age-incr': .35, 'head/head-fat-decr': .1, 'head/head-rectangular': .5, 'nose/nose-width1-incr': .5, 'nose/nose-flaring-incr': .4, 'nose/nose-curve-convex': .4, 'chin/chin-width-incr': .6, 'eyes/l-eye-bag-incr': .6, 'eyes/r-eye-bag-incr': .6, 'torso/torso-vshape-incr': .3},
        cuff=(-.06, -.03), hem=.300, girth=1.16, skin=(.300, .172, .118), stubble=.9, scalp=.30, locks=0, beard=3900, hair=(.062, .036, .022), grey=.25, holes=0., tone=dict(tunic=(.094, .083, .068), trousers=(.040, .034, .028)), patches=1),
    # old, narrow, hooded, a long grey beard, a robe to the shin
    merchant=dict(name='Merchant', shape={M+'caucasian-male-old': 1., OM+'averagemuscle-averageweight': .5, OM+'averagemuscle-minweight': .5, 'head/head-age-incr': .85, 'head/head-fat-decr': .5, 'head/head-rectangular': .2, 'nose/nose-curve-convex': .8, 'nose/nose-point-down': .5, 'nose/nose-scale-vert-incr': .3, 'cheek/l-cheek-bones-incr': .5, 'cheek/r-cheek-bones-incr': .5, 'cheek/l-cheek-volume-decr': .5, 'cheek/r-cheek-volume-decr': .5, 'eyes/l-eye-bag-incr': .9, 'eyes/r-eye-bag-incr': .9},
        cuff=(.93, .93), hem=.760, girth=1.04, skin=(.300, .200, .150), stubble=.55, scalp=.55, locks=0, beard=3900, hair=(.170, .155, .136), grey=.6, holes=0., tone=dict(tunic=(.082, .046, .030), hood=(.046, .052, .046), trousers=(.034, .030, .030)), patches=0))
SPEC = SPECS[WHO]
