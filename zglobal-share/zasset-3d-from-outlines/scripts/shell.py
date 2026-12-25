"""The Cozy car body: one smooth formula drawn from a few lines, see `Shell`. Its normals are exact."""
import numpy as np

from lines import curve

LEVELS, AROUND, STEP = 66, 116, .0005


def ease(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


class Shell:
    """One smooth car body, 0 on the skin and negative inside. `car` holds its drawing:

    bottom, top          lowest and highest point of the shell
    front_line, rear_line  centre line (f, h) from each bumper up to the roof; section: half width (x, h)
    nose, tail           (h, power) how square the corners are from above; swept, tail_swept: (h, share) of `sweep`
    sweep(x), wings(x), crown   how the face falls back to the corners, how the bonnet drops and the wings rise
    belly, doors         (h, metres) added to the half width between the two f in `doors`
    lamp                 dict(c=(x, h), r, axis): a flat round ring the skin is eased up to; None for other lamps
    reach, wide, waist   search range along the car, half width no skin lies beyond, a height below the roof edge
    corner               optional: metres of extra mesh per radian of turn seen from above, for tight corners
    around               optional: mesh columns round the car, more for a long one (cracks show where the mesh is coarse beside a bulge)
    """
    def __init__(self, car):
        self.car, self.around = car, getattr(car, 'around', AROUND)
        # Everything that depends on height only, on one fine and smooth grid: a kink here would show as a band in the reflections.
        self.h = np.arange(car.bottom, car.top, STEP)

        def fair(v, sigma):
            k = np.exp(-.5 * (np.arange(-3 * sigma, 3 * sigma + STEP, STEP) / sigma) ** 2)
            return np.convolve(np.pad(v, len(k) // 2, mode='edge'), k / k.sum(), 'valid')[:len(v)]

        def drawn(points, u, h):
            line = curve(points, 2400)
            return np.interp(self.h, line[:, h], line[:, u])
        middle = (self.h > car.bottom + .025) & (self.h < car.top - .026)
        self.nose, tail, self.w = (np.where(middle, fair(v, .006), v) for v in (drawn(car.front_line, 0, 1), drawn(car.rear_line, 0, 1), drawn(car.section, 0, 1)))
        under = np.interp(self.h, [car.bottom, car.bottom + .006, car.bottom + .018], [.07, .03, 0])           # rolled under
        self.nose, tail = self.nose - under, tail + under
        self.a, self.c = (self.nose - tail) / 2, (self.nose + tail) / 2
        self.table = np.stack([self.a, self.c, self.w] + [fair(np.interp(self.h, *v), .025) for v in (car.nose, car.tail, car.swept, car.tail_swept, car.crown, car.belly)])
        self.lamp = None
        if car.lamp is None:
            return
        self.r, self.axis = car.lamp['r'], np.array(car.lamp['axis']) / np.linalg.norm(car.lamp['axis'])
        x, h = car.lamp['c']
        at = np.array([x, h, float(self.front(x, h))])
        self.across = np.cross([0, 1., 0], self.axis) / np.hypot(self.axis[0], self.axis[2])
        self.up = np.cross(self.axis, self.across)
        t = np.linspace(0, 2 * np.pi, 64, endpoint=False)
        rim = at + self.r * (np.cos(t)[:, None] * self.across + np.sin(t)[:, None] * self.up)
        out = self.solve(lambda k: self.body(*(rim + self.axis * k[:, None]).T), np.full(64, -.15), .15)
        wave = np.fft.rfft(out.mean() - out) / 32                              # how far the body must move to meet the flat ring
        self.lift = [(k, wave[k].real, -wave[k].imag) for k in range(1, 5)]
        self.lamp = at + self.axis * (out.mean() + .004)

    def at(self, h):
        return (np.interp(h, self.h, v) for v in (self.a, self.c, self.w))

    def body(self, x, h, f):
        """0 on the body, negative inside; not in metres."""
        x = np.abs(x)

        def look(h):
            i = np.clip((h - self.h[0]) / STEP, 0, len(self.h) - 1.001)
            k = i.astype(int)
            return k, i - k
        k, r = look(h)
        a, c, w, nose_n, tail_n, swept, tail_swept, crown, belly = self.table[:, k] * (1 - r) + self.table[:, k + 1] * r
        small = np.clip(a, 0, 1)                                              # the sweep dies out where the roof closes
        k, r = look(h + self.car.wings(x) * crown)
        front = f > c
        reach = np.where(front, self.nose[k] * (1 - r) + self.nose[k + 1] * r - small * self.car.sweep(x) * swept - c, a - small * x ** 2 * tail_swept)
        w = w + belly * ease((f - self.car.doors[0]) / .55) * ease((self.car.doors[1] - f) / .55)
        n = np.where(front, nose_n, tail_n)
        return ((np.abs(f - c) / np.maximum(reach, .004)) ** n + (x / w) ** n) ** (1 / n) - 1

    def field(self, x, h, f):
        """The body, eased up or down round each headlamp until it meets the lamp's flat ring."""
        x, h, f = (np.array(v, float) for v in np.broadcast_arrays(x, h, f))
        if self.lamp is None:
            return self.body(x, h, f)
        p = np.stack([np.abs(x), h, f], -1) - self.lamp
        u, v = p @ self.across, p @ self.up
        r = np.hypot(u, v) / self.r
        k = (r < 2.6) & (f > self.car.lamp_from)
        if k.any():
            t = np.arctan2(v[k], u[k])
            move = sum(c * np.cos(n * t) + s * np.sin(n * t) for n, c, s in self.lift) * .75 * ease(r[k] / .9) * ease((2.6 - r[k]) / 1.6)
            x = np.abs(x)
            x[k], h[k], f[k] = (q[k] - m * move for q, m in zip((x, h, f), self.axis))
        return self.body(x, h, f)

    def solve(self, at, lo, hi, n=15):
        """Where the field changes sign between lo (inside) and hi: false position, halving every third step."""
        lo, hi = (np.array(v, float) for v in np.broadcast_arrays(lo, hi))
        vl, vh = at(lo), at(hi)
        for i in range(n):
            with np.errstate(divide='ignore', invalid='ignore'):
                m = lo - vl * (hi - lo) / (vh - vl)
            m = np.where((i % 3 == 2) | ~(np.abs(m - (lo + hi) / 2) <= np.abs(hi - lo) / 2), (lo + hi) / 2, m)
            v = at(m)
            inside = v < 0
            lo, vl, hi, vh = np.where(inside, m, lo), np.where(inside, v, vl), np.where(inside, hi, m), np.where(inside, vh, v)
        return np.where(np.abs(vl) < np.abs(vh), lo, hi)

    def front(self, x, h):
        x, h = np.broadcast_arrays(np.asarray(x, float), np.asarray(h, float))
        return self.solve(lambda f: self.field(x, h, f), np.interp(h, self.h, self.c), self.car.reach[1])

    def back(self, x, h):
        x, h = np.broadcast_arrays(np.asarray(x, float), np.asarray(h, float))
        return self.solve(lambda f: self.field(x, h, f), np.interp(h, self.h, self.c), self.car.reach[0])

    def top(self, x, f):
        """Height of the roof over a point of the plan."""
        x, f = np.broadcast_arrays(np.asarray(x, float), np.asarray(f, float))
        return self.solve(lambda h: self.field(x, h, f), np.full(x.shape, self.car.waist), self.car.top)

    def side(self, f, h):
        f, h = np.broadcast_arrays(np.asarray(f, float), np.asarray(h, float))
        return self.solve(lambda x: self.field(x, h, f), np.zeros(f.shape), self.car.wide)

    def normal(self, p):
        x, h, f = p[..., 0], p[..., 1], p[..., 2]
        e, k = .002, .004
        n = np.stack([(self.field(x + e, h, f) - self.field(x - e, h, f)) / (2 * e), (self.field(x, h + k, f) - self.field(x, h - k, f)) / (2 * k),
                      (self.field(x, h, f + e) - self.field(x, h, f - e)) / (2 * e)], -1)
        n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12
        k = ease((h - self.car.top + .006) / .004)[..., None]                               # the very top of the roof closes in a point: level it
        n = n * (1 - k) + np.array([0, 1., 0]) * k
        return n / (np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12)

    def triangles(self):
        s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(self.h), np.where((self.h[1:] > self.car.cowl[0]) & (self.h[1:] < self.car.cowl[1]), .9, .4) * np.abs(np.diff(self.nose)) + .3 * np.abs(np.diff(self.c - self.a))) + .3 * np.abs(np.diff(self.w)))])
        lv = np.interp(np.linspace(0, s[-1], LEVELS), s, self.h)
        half, g = self.around // 2, np.zeros((LEVELS, self.around, 3))
        t = np.linspace(0, np.pi, 900)
        for i, y in enumerate(lv):
            a, c, w = (float(v) for v in self.at(y))
            if i == LEVELS - 1:
                y -= 1e-4
            u, v = 1.35 * w * np.sin(t) ** .5, 1.35 * a * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** .5
            r = self.solve(lambda r: self.field(u * r, np.full(900, y), c + v * r), np.zeros(900), 1.0)
            x, f = u * r, c + v * r
            x[[0, -1]] = 0
            d = np.concatenate([[0], np.cumsum(np.hypot(np.diff(f), np.diff(x)) * np.interp(f[1:], self.car.fine_nose, [1, 1.8]))])   # finer at the nose
            if getattr(self.car, 'corner', 0):
                turn = np.unwrap(np.arctan2(np.diff(x), np.diff(f)))
                d += self.car.corner * np.concatenate([[0, 0], np.cumsum(np.abs(np.diff(turn)))])
            u = np.linspace(0, d[-1], half + 1)
            f, x = np.interp(u, d, f), np.interp(u, d, x)
            g[i, :half + 1] = np.stack([x, np.full(half + 1, y), f], 1)
            g[i, half + 1:] = (np.stack([-x[1:-1], np.full(half - 1, y), f[1:-1]], 1))[::-1]
        i, j = np.meshgrid(np.arange(LEVELS - 1), np.arange(self.around), indexing='ij')
        k = (j + 1) % self.around
        A, B, C, D = (v.reshape(-1, 3) for v in (g[i, j], g[i, k], g[i + 1, k], g[i + 1, j]))
        s = (np.linalg.norm(A - C, axis=1) < np.linalg.norm(B - D, axis=1))[:, None, None]      # the shorter diagonal
        q = np.concatenate([np.where(s, np.stack([A, B, C], 1), np.stack([A, B, D], 1)), np.where(s, np.stack([A, C, D], 1), np.stack([B, C, D], 1))])
        for ring in (g[-1],):
            m = ring.mean(0)
            q = np.concatenate([q, np.stack([ring, np.roll(ring, -1, 0), np.tile(m, (self.around, 1))], 1)])
        x, f = g[0, :half + 1, 0], g[0, :half + 1, 2]                    # flat underside, in strips the arches can cut
        rib = np.stack([np.stack([v, np.full(half + 1, self.h[0]), f], 1) for v in (-x, -np.minimum(x, self.car.well), 0 * x, np.minimum(x, self.car.well), x)])
        a, b, c, d = rib[:-1, :-1], rib[:-1, 1:], rib[1:, 1:], rib[1:, :-1]
        return np.concatenate([q, np.stack([a, b, c], 2).reshape(-1, 3, 3), np.stack([a, c, d], 2).reshape(-1, 3, 3)])

    def lamp_hole(self, p):
        """0 on the edge of the hole the headlamp sits in, in lamp radii."""
        q = np.stack([np.abs(p[..., 0]), p[..., 1], p[..., 2]], -1) - self.lamp
        along = q @ self.axis
        return np.sqrt(np.maximum((q ** 2).sum(-1) - along ** 2, 0)) / self.r - .93
