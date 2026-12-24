#!/usr/bin/env python3
"""Draws the Canary emblem, icon and wordmarks, and the flat emblem as SVG, all from one set of contours.
The paints of line, ice and grounds, the light, the size of the lettering and the layout are those of design/render.py in the
Humboldt repository, which follows design/relief in the Emperor repository, so that the four marks sit together.

usage: pip install cairocffi numpy pillow fonttools, then render.py LibreBodoni-Regular.ttf"""
import hashlib, re, sys
import cairocffi as cairo, numpy as np
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont
from PIL import Image

# Pixels while drawing, samples across one of them, and how many of them make one pixel of the picture.
N, S, Q = 1024, 2, 2
# Each paint gives the cool and warm corners of one enamel field.
INK = {
    'line': ((0x14, 0x37, 0x54), (0x08, 0x15, 0x28)), 'ice': ((0xd6, 0xf4, 0xf5), (0x93, 0xca, 0xcc)),
    'white': ((0xff, 0xfe, 0xfa), (0xf5, 0xf9, 0xf5)), 'pupil': ((0x06, 0x17, 0x26), (0x03, 0x0a, 0x20)),
    'lemon': ((0xff, 0xee, 0x74), (0xfb, 0xc8, 0x20)), 'gold': ((0xfa, 0xd4, 0x44), (0xdc, 0xa4, 0x18)),
    'amber': ((0xff, 0xc2, 0x34), (0xe6, 0x90, 0x10)), 'olive': ((0xcf, 0xb4, 0x3a), (0x9a, 0x82, 0x22)),
    'bill': ((0xff, 0xcf, 0xb4), (0xe0, 0x90, 0x6c)), 'gape': ((0xc4, 0x74, 0x56), (0x8c, 0x44, 0x34)),
}
# Contours in a square of 1000 units: M, L and C as in SVG. Later plates cover earlier ones.
# The two edges are strokes around the body, half of which it covers. Everything else is cut off at its outline.
BODY = 'M 158 850 L 285 653 C 337 554 406 460 484 389 C 520 357 534 324 542 272 C 555 186 613 130 691 130 C 758 130 810 168 828 225 C 862 234 890 252 912 276 C 890 295 862 306 830 313 C 825 332 823 350 828 376 C 841 445 830 530 776 610 C 706 714 583 778 424 780 L 236 890 L 226 824 Z'
# The two edges are strokes around the body, half of which it covers. Everything else is cut off at its outline.
EDGE = [('ice', 50), ('line', 29)]
PLATES = [
    ('lemon', BODY),
    # Crown, nape and back
    ('gold', 'M 499 474 L 415 437 L 499 335 L 527 121 L 787 112 L 806 179 C 728 147 653 181 626 266 C 609 331 579 376 542 409 Z'),
    # Breast and flank
    ('amber', 'M 830 307 C 819 335 821 354 828 376 C 849 445 836 530 776 623 C 704 726 583 791 397 783 L 369 800 L 415 748 C 583 739 713 679 758 549 C 784 469 774 381 830 307 Z'),
    # The forked tail: the lower feather goes on from the flank, the upper one comes out from under the wing
    ('gold', 'M 470 716 C 452 744 434 764 412 790 L 236 912 L 200 830 L 300 740 Z'),
    ('olive', 'M 262 680 L 100 850 L 120 900 L 226 830 L 262 780 Z'),
    ('line', 'M 246 786 L 214 826 L 230 842 L 268 786 Z'),
    # The wing, with a dark line only where it lies on the body
    ('line', 'M 588 419 C 657 458 678 530 631 605 C 575 685 480 722 392 747 L 232 802 L 170 802 L 300 600 L 453 381 C 499 393 547 394 588 419 Z'),
    ('gold', 'M 575 437 C 639 474 653 532 614 588 C 605 601 594 614 581 625 L 372 492 L 440 398 L 474 409 C 510 407 548 418 575 437 Z'),
    ('lemon', 'M 570 640 C 557 649 544 656 529 663 L 336 540 L 368 511 Z'),
    ('olive', 'M 516 675 C 477 698 431 716 380 731 L 232 783 L 170 790 L 322 551 Z'),
    ('line', 'M 397 598 C 369 660 318 722 256 776 L 276 770 C 336 724 385 664 410 606 Z'),
    ('line', 'M 457 636 C 431 677 388 714 334 748 L 354 742 C 404 714 445 682 470 644 Z'),
    ('line', 'M 806 192 L 946 240 L 946 320 L 812 340 C 793 294 793 252 806 192 Z'),
    ('bill', 'M 819 205 L 946 251 L 946 311 L 823 328 C 810 292 810 255 819 205 Z'),
    ('gape', 'M 812 272 C 845 266 884 267 936 274 L 914 283 C 875 279 845 281 812 287 Z'),
]
DOTS = [('ice', 732, 238, 35), ('pupil', 733, 238, 27), ('white', 742, 230, 8)]


def trace(c, path):
    t = re.findall(r'[MLCZ]|-?\d+', path); i = 0
    while i < len(t):
        k = t[i]; i += 1
        n = {'M': 2, 'L': 2, 'C': 6, 'Z': 0}[k]
        while True:
            p = [int(v) for v in t[i:i + n]]; i += n
            {'M': c.move_to, 'L': c.line_to, 'C': c.curve_to, 'Z': c.close_path}[k](*p)
            if i >= len(t) or t[i].isalpha(): break


def plates():
    """The number of the plate seen by every sample. Not antialiased: samples are averaged later."""
    s = cairo.ImageSurface(cairo.FORMAT_A8, N * S, N * S); c = cairo.Context(s); c.set_antialias(cairo.ANTIALIAS_NONE)
    c.scale(N * S / 1000); c.set_operator(cairo.OPERATOR_SOURCE); c.set_miter_limit(4.5); names = [None]
    def ink(k): names.append(k); c.set_source_rgba(0, 0, 0, (len(names) - 1) / 255)
    for k, w in EDGE: ink(k); trace(c, BODY); c.fill_preserve(); c.set_line_width(2 * w); c.stroke()
    c.save(); trace(c, BODY); c.clip()
    for k, p in PLATES: ink(k); trace(c, p); c.fill()
    c.restore()
    for k, x, y, r in DOTS: ink(k); c.arc(x, y, r, 0, 7); c.fill()
    s.flush(); return np.frombuffer(s.get_data(), np.uint8).reshape(N * S, s.get_stride())[:, :N * S].copy(), names


def emblem():
    ids, names = plates()
    # The dark line around the bird and the ground of the wing are one field.
    one = np.array([names.index('line') if k == 'line' else i for i, k in enumerate(names)], np.uint8)
    mid = one[ids[S // 2::S, S // 2::S]]
    # Distance to the edge of each plate, in thirds of a pixel, up to 16 pixels of the picture.
    same = np.ones((N, N), bool)
    for a, d in ((0, 1), (0, -1), (1, 1), (1, -1)): same &= np.roll(mid, d, a) == mid
    dist = np.where(same & (mid > 0), 10 ** 6, 0)
    for _ in range(26 * Q):
        for dy, dx, w in ((0, 1, 3), (0, -1, 3), (1, 0, 3), (-1, 0, 3), (1, 1, 4), (1, -1, 4), (-1, 1, 4), (-1, -1, 4)):
            dist = np.minimum(dist, np.roll(dist, (dy, dx), (0, 1)) + w)
    d = np.minimum(dist / Q, 48.); h = np.where(mid > 0, d * (96 - d) / 2304 * 3.4 * Q, 0)
    # Light from above left, compared with a flat plate, then smoothed inside each plate.
    gy, gx = np.gradient(h); light = (.72 + gx * .42 + gy * .55) / np.sqrt(gx * gx + gy * gy + 1) / .72
    k = np.array([1, 6, 15, 20, 15, 6, 1]); k = np.convolve(np.convolve(k, k), [1, 2, 1]); r = len(k) // 2
    num = np.zeros((N, N)); den = np.zeros((N, N))
    for v in range(-r, r + 1):
        for u in range(-r, r + 1):
            m = (np.roll(mid, (v, u), (0, 1)) == mid) * (k[v + r] * k[u + r]); num += m * np.roll(light, (v, u), (0, 1)); den += m
    light = num / den
    y, x = np.mgrid[0:N, 0:N]; ramp = np.minimum((2 * y + x) / 6 / 256 / Q, 1)[..., None]
    colour = np.zeros((len(names), N, N, 3))
    for i, name in enumerate(names):
        if name:
            a, b = (np.array(c, float) for c in INK[name]); base = a * (1 - ramp) + b * ramp
            q = 1 + (light - 1)[..., None] * (.30 if name in ('line', 'pupil') else .58)
            colour[i] = np.clip(base * q + np.maximum(q - 1.012, 0) * (255 - base) * .62, 0, 255)
    out = np.zeros((N, N, 4)); block = ids.reshape(N, S, N, S).transpose(0, 2, 1, 3).reshape(N, N, S * S)
    for j in range(S * S):
        i = block[..., j]; on = i > 0
        out[..., :3] += np.where(on[..., None], colour[i, y, x], 0); out[..., 3] += on
    out = out.reshape(N // Q, Q, N // Q, Q, 4).sum((1, 3)); n = np.maximum(out[..., 3:], 1)
    return np.concatenate([out[..., :3] / n, out[..., 3:] / (S * Q) ** 2 * 255], 2).round().astype(np.uint8)


def wordmark(logo, font, dark, name='Canary'):
    W, H, em, side, gap, s4 = 1440, 360, 211, 304, 48, 4
    f = TTFont(font); g = f.getGlyphSet(); cmap = f.getBestCmap(); u = f['head'].unitsPerEm
    glyphs = [g[cmap[ord(c)]] for c in name]; width = sum(q.width - 6 * u / 1000 for q in glyphs) * em / u
    y, x = np.mgrid[0:H, 0:W]; r = ((3 * x + 2 * y) / (3 * W + 2 * H))[..., None]
    (a, b), ink = (((0x14, 0x2f, 0x45), (0x08, 0x17, 0x26)), (0xf8, 0xf6, 0xef)) if dark else (((0xf2, 0xf5, 0xf4), (0xff, 0xfc, 0xf5)), (0x10, 0x24, 0x37))
    im = np.array(a) * (1 - r) + np.array(b) * r
    s = cairo.ImageSurface(cairo.FORMAT_A8, W * s4, H * s4); c = cairo.Context(s); c.scale(s4); left = (W - side - gap - width) / 2; at = left + side + gap
    for q in glyphs:
        pen = DecomposingRecordingPen(g); q.draw(pen); c.save(); c.translate(at, 239); c.scale(em / u, -em / u); now = (0, 0)
        for op, p in pen.value:
            if op == 'moveTo': c.move_to(*p[0]); now = p[0]
            elif op == 'lineTo': c.line_to(*p[0]); now = p[0]
            elif op == 'curveTo': c.curve_to(*p[0], *p[1], *p[2]); now = p[2]
            elif op == 'qCurveTo':
                p = list(p)
                for i in range(len(p) - 1):
                    e = p[-1] if i == len(p) - 2 else ((p[i][0] + p[i + 1][0]) / 2, (p[i][1] + p[i + 1][1]) / 2); m = p[i]
                    c.curve_to(now[0] + 2 / 3 * (m[0] - now[0]), now[1] + 2 / 3 * (m[1] - now[1]), e[0] + 2 / 3 * (m[0] - e[0]), e[1] + 2 / 3 * (m[1] - e[1]), *e); now = e
            else: c.close_path()
        c.restore(); c.fill(); at += (q.width - 6 * u / 1000) * em / u
    s.flush(); m = np.frombuffer(s.get_data(), np.uint8).reshape(H * s4, -1)[:, :W * s4].reshape(H, s4, W, s4).mean((1, 3))[..., None] / 255
    im = im * (1 - m) + np.array(ink) * m
    p = np.array(Image.fromarray(logo, 'RGBA').convert('RGBa').resize((side, side), Image.LANCZOS)).astype(float); l = round(left)
    part = im[28:28 + side, l:l + side]; part[:] = part * (1 - p[..., 3:] / 255) + p[..., :3]
    return Image.fromarray(im.clip(0, 255).round().astype(np.uint8), 'RGB')


def flat():
    """The same contours without the light, for places that scale. No font, no filter, nothing loaded."""
    paint = lambda k: '#%02x%02x%02x' % k
    used = dict.fromkeys(k for k, *_ in EDGE + PLATES + DOTS)
    ramps = ''.join(f'<linearGradient id="{k}" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="600" y2="1200"><stop stop-color="{paint(INK[k][0])}"/><stop offset="1" stop-color="{paint(INK[k][1])}"/></linearGradient>\n' for k in used)
    tight = lambda p: re.sub(r' ?([MLCZ]) ?', r'\1', p)
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000" role="img" aria-label="Canary">\n<defs>\n' + ramps
            + f'<clipPath id="body"><path d="{tight(BODY)}"/></clipPath>\n</defs>\n'
            + ''.join(f'<path d="{tight(BODY)}" fill="url(#{k})" stroke="url(#{k})" stroke-width="{2 * w}" stroke-miterlimit="4.5"/>\n' for k, w in EDGE)
            + '<g clip-path="url(#body)">\n' + ''.join(f'<path d="{tight(p)}" fill="url(#{k})"/>\n' for k, p in PLATES) + '</g>\n'
            + ''.join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="url(#{k})"/>\n' for k, x, y, r in DOTS) + '</svg>\n')


if __name__ == '__main__':
    if len(sys.argv) != 2: sys.exit(__doc__)
    logo = emblem(); Image.fromarray(logo, 'RGBA').save('mascot.png')
    Image.fromarray(logo, 'RGBA').convert('RGBa').resize((64, 64), Image.LANCZOS).convert('RGBA').save('icon.png')
    for dark in (False, True): wordmark(logo, sys.argv[1], dark).save('dark.png' if dark else 'light.png')
    with open('mark.svg', 'w', newline='\n') as f: f.write(flat())
    with open('SHA256SUMS', 'w', newline='\n') as f:
        for n in ('mascot.png', 'icon.png', 'light.png', 'dark.png', 'mark.svg'): f.write(f'{hashlib.sha256(open(n, "rb").read()).hexdigest()}  {n}\n')
