"""Bring the three straight Bricks Hatchback views to the car's real size and to one shared set of heights (see kit/views.py).

  python normalize_views.py

Scaled to the real length or width, the side view is 1.96 m tall, the front 1.75 m and the rear 1.64 m (the car: 1.52 m), and its
wheels are a quarter too big (so its arches are too: only the axles and the car's ends are moved to their places). The brick
courses are laid on the same heights in all three.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parent / 'kit'))
from views import run  # noqa: E402

SRC = HERE / 'concept'                                   # front.png, side.png (nose to the left), rear.png
# the real car, in metres and degrees; width without mirrors; add mirror_zone=(low, high) if the mirrors are not at .98-1.27
SPEC = dict(length=3.805, width=1.68, height=1.52, wheelbase=2.45, front_overhang=.75, rear_overhang=.605, track_front=1.476, track_rear=1.491,
            tyre_radius=.295, tyre_width=.175, clearance=.157, lock=35, mirrors=1.88)
VIEWS = {
    'side': dict(src=dict(u0=864, ppm=258.3, y=774, h=0),
                 u=[(-.538, -.605), (0, 0), (2.547, 2.45), (3.267, 3.20)],
                 h=[(0, 0), (.166, .157), (.286, .25), (.348, .285), (.449, .36), (.654, .52), (.883, .69), (1.08, .845), (1.196, .945), (1.703, 1.375), (1.82, 1.452), (1.866, 1.50), (1.955, 1.52)],
                 lamps=[(2.97, .933, .765, .85, .16)]),
    'front': dict(src=dict(u0=512, ppm=471, y=918, h=0), u=[(-1, -1), (1, 1)],
                  h=[(0, 0), (.138, .157), (.24, .255), (.374, .385), (.425, .43), (.573, .575), (.724, .70), (1.049, .945), (1.499, 1.375), (1.567, 1.44), (1.673, 1.50), (1.75, 1.52)],
                  lamps=[(-.543, .803, .765, 1.0, .15), (.543, .803, .765, 1.0, .15)], keep='right'),
    'rear': dict(src=dict(u0=512, ppm=503.6, y=923, h=0), u=[(-1, -1), (1, 1)],
                 h=[(0, 0), (.165, .157), (.266, .255), (.411, .385), (.481, .43), (.624, .575), (.721, .69), (.923, .845), (.991, .945), (1.40, 1.375), (1.567, 1.452), (1.60, 1.50), (1.638, 1.52)],
                 lamps=[], keep='right'),
}
TICKS = ((.157, 'gam .157'), (.255, 'can'), (.43, 'luoi duoi'), (.575, 'luoi tren'), (.69, 'hang gach'), (.845, 'nep'), (.945, 'chan kinh'), (1.375, 'chan mai'), (1.452, 'noc'), (1.52, '1.52'))

if __name__ == '__main__':
    run(HERE, SRC, SPEC, VIEWS, TICKS)
