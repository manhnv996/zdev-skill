"""Bring the three straight Cozy Hatchback views to the car's real size and to one shared set of heights (see kit/views.py).

  python normalize_views.py

Scaled to the real length or width, the rear view has the right height, the front one is 9 % too tall and the side one 27 %.
Its wheel openings are also a tenth too big for the car's tyres.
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
    'side': dict(src=dict(u0=823, ppm=243.9, y=685, h=.157),
                 u=[(-.672, -.605), (-.50, -.445), (-.385, -.345), (0, 0), (.394, .345), (.504, .445), (1.993, 2.005), (2.099, 2.105), (2.46, 2.45), (2.808, 2.80),
                    (2.964, 2.93), (3.132, 3.200)],
                 h=[(0, 0), (.157, .157), (.317, .28), (.717, .64), (.854, .73), (1.20, 1.01), (1.686, 1.365), (1.854, 1.495), (1.895, 1.52)],
                 lamps=[(2.83, .915, .775, .89, .15), (-.46, 1.018, .793, .87, .16)]),
    'front': dict(src=dict(u0=513.5, ppm=341.7, y=763, h=.157), u=[(-1, -1), (1, 1)],
                  h=[(0, 0), (.157, .157), (.303, .30), (.447, .42), (1.055, 1.0), (1.474, 1.365), (1.614, 1.495), (1.661, 1.52)],
                  lamps=[(-.615, .827, .775, 1.0, .14), (.615, .827, .775, 1.0, .14)], keep='right'),
    'rear': dict(src=dict(u0=512.5, ppm=401, y=758, h=.157), u=[(-1, -1), (1, 1)],
                 h=[(0, 0), (.157, .157), (.327, .33), (.985, 1.005), (1.287, 1.30), (1.379, 1.385), (1.494, 1.495), (1.52, 1.52)],
                 lamps=[(-.652, .793, .793, 1.0, .15), (.652, .793, .793, 1.0, .15)], keep='right'),
}
TICKS = ((.157, 'gam .157'), (.28, 'bau'), (.64, 'vom'), (.775, 'den'), (1.01, 'chan kinh'), (1.365, 'mep kinh'), (1.495, 'noc'), (1.52, '1.52'))

if __name__ == '__main__':
    run(HERE, SRC, SPEC, VIEWS, TICKS)
