r"""
Collectible-grade stylized PBR textures reconstructed 1:1 from Primary Reference Image 1
(media_1797231815335_6236ac3f.jpg):
  - hero_face_skin.png       : Smooth warm peach collectible skin + soft rosy cheek blush (3D face geometry sits on top!)
  - hero_hair_albedo.png     : Rich dark brown-black glossy hair albedo with subtle silk bands
  - hero_hair_normal.png     : Fine silky combed strand tangent-space Normal Map
  - hero_hair_roughness.png  : Glossy silk crest (0.30) to soft velvety crevice (0.60) Roughness Map
  - hero_jacket_cream.png    : Matte warm cream-beige woven linen + Image 1's bold dark brushstroke front graphics
  - hero_jeans_denim.png     : Medium-light vintage wide-leg blue denim with thigh fade, pocket/fly seams & stitching
  - hero_jeans_normal.png    : Subtle twill denim weave + seam crease normal map
"""

import os
import math
import random
from PIL import Image, ImageDraw, ImageFilter

TEX_DIR = r"I:\for_revva\blender\textures_hero"
os.makedirs(TEX_DIR, exist_ok=True)


def make_face_skin_texture():
    """Smooth soft peach collectible skin with delicate pink blush under glasses rims (eyes/nose/mouth are true 3D!)."""
    w, h = 512, 512
    skin = (252, 214, 194)
    img = Image.new("RGBA", (w, h), (*skin, 255))

    # Warm luminous peach forehead/center glow (same-color alpha=0 prevents PIL dark blur halo)
    glow = Image.new("RGBA", (w, h), (*skin, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([86, 92, 426, 412], fill=(255, 232, 218, 90))
    glow = glow.filter(ImageFilter.GaussianBlur(30))
    img = Image.alpha_composite(img, glow)

    # Subtle soft rosy pink cheeks sitting naturally beneath the lower glasses rims (exact Image 1!)
    blush = Image.new("RGBA", (w, h), (244, 148, 156, 0))
    bd = ImageDraw.Draw(blush)
    bd.ellipse([66, 286, 198, 366], fill=(242, 138, 148, 162))
    bd.ellipse([314, 286, 446, 366], fill=(242, 138, 148, 162))
    # Tiny gentle peach-pink warmth on nose bridge tip
    bd.ellipse([236, 286, 276, 316], fill=(244, 166, 158, 72))
    blush = blush.filter(ImageFilter.GaussianBlur(26))
    img = Image.alpha_composite(img, blush)

    img.convert("RGB").save(os.path.join(TEX_DIR, "hero_face_skin.png"), optimize=True)


def make_hair_pbr_set():
    """Dark brown-black slightly glossy collectible hair PBR texture set."""
    w, h = 512, 512
    random.seed(2026)

    heights = [0.0] * w
    fine_amps = [
        (random.uniform(0.05, 0.13), random.uniform(16.0, 52.0), random.uniform(0, math.tau))
        for _ in range(18)
    ]
    for x in range(w):
        u = x / w
        macro = 0.26 * math.sin(u * math.tau * 3.0) + 0.12 * math.cos(u * math.tau * 6.0 + 0.5)
        micro = 0.0
        for amp, freq, ph in fine_amps:
            micro += amp * math.sin(u * math.tau * freq + ph)
        edge_mask = 0.36 + 0.64 * (math.sin(u * math.pi) ** 0.36)
        heights[x] = (macro + micro * 0.45) * edge_mask

    albedo_img = Image.new("RGB", (w, h))
    normal_img = Image.new("RGB", (w, h))
    rough_img = Image.new("RGB", (w, h))
    apx, npx, rpx = albedo_img.load(), normal_img.load(), rough_img.load()

    for y in range(h):
        v = y / (h - 1)
        # Soft root AO + gentle collectible silk highlight bands
        ao = 0.80 + 0.20 * math.sin(min(1.0, v / 0.14) * math.pi * 0.5) * (
            0.88 + 0.12 * (1.0 - max(0.0, (v - 0.86) / 0.14))
        )
        sheen_band = (
            0.40 * math.exp(-(((v - 0.22) / 0.12) ** 2))
            + 0.32 * math.exp(-(((v - 0.54) / 0.13) ** 2))
            + 0.24 * math.exp(-(((v - 0.80) / 0.11) ** 2))
        )
        x_shift = math.sin(v * math.tau * 2.0) * 3.2

        for x in range(w):
            sx = int(x + x_shift) % w
            sx_l = (sx - 1) % w
            sx_r = (sx + 1) % w

            h_val = heights[sx]
            h_norm = max(0.0, min(1.0, 0.52 + h_val * 0.36))

            # Rich glossy dark brown-black matching Image 1 (#1b1518 deep espresso -> #362c31 mid -> #52434b silk)
            lift = h_norm * 0.58 + sheen_band * (0.42 + 0.58 * h_norm)
            r = int(max(18, min(92, (20 + lift * 38) * ao)))
            g = int(max(15, min(78, (16 + lift * 31) * ao)))
            b = int(max(17, min(84, (18 + lift * 34) * ao)))
            apx[x, y] = (r, g, b)

            dh_dx = (heights[sx_r] - heights[sx_l]) * 1.45
            dh_dy = math.cos(v * math.tau * 2.0) * 0.06 * h_norm
            nx, ny, nz = -dh_dx, -dh_dy, 1.0
            inv_l = 1.0 / math.sqrt(nx * nx + ny * ny + nz * nz)
            npx[x, y] = (
                int(max(0, min(255, 128 + nx * inv_l * 127))),
                int(max(0, min(255, 128 + ny * inv_l * 127))),
                int(max(128, min(255, 128 + nz * inv_l * 127))),
            )

            rough = max(0.30, min(0.62, 0.58 - h_norm * 0.16 - sheen_band * 0.14))
            rv = int(rough * 255)
            rpx[x, y] = (rv, rv, rv)

    albedo_img.save(os.path.join(TEX_DIR, "hero_hair_albedo.png"), optimize=True)
    normal_img.save(os.path.join(TEX_DIR, "hero_hair_normal.png"), optimize=True)
    rough_img.save(os.path.join(TEX_DIR, "hero_hair_roughness.png"), optimize=True)


def make_jacket_texture():
    """
    Warm cream/beige matte linen oversized jacket texture with Image 1's iconic
    bold dark expressive brushstroke graphics on both front panels!
    u=0..0.5 maps Right front flap (viewer's left), u=0.5..1.0 maps Left front flap (viewer's right).
    """
    w, h = 1024, 1024
    base_rgb = (242, 224, 184)
    img = Image.new("RGBA", (w, h), (*base_rgb, 255))
    draw = ImageDraw.Draw(img)

    # Soft matte woven linen micro-grain
    random.seed(77)
    for y in range(0, h, 2):
        d = random.randint(-4, 4)
        draw.line(
            [(0, y), (w, y)],
            fill=(base_rgb[0] + d, base_rgb[1] + d, base_rgb[2] + d, 255),
            width=1,
        )
    for x in range(0, w, 4):
        draw.line([(x, 0), (x, h)], fill=(220, 200, 158, 18), width=1)

    # Subtle sculpted drape fold shading
    folds = Image.new("RGBA", (w, h), (*base_rgb, 0))
    fd = ImageDraw.Draw(folds)
    for fx in [90, 240, 420, 610, 790, 930]:
        fd.rectangle([fx - 16, 0, fx + 16, h], fill=(204, 182, 138, 30))
    # Soft hem shadow
    fd.rectangle([0, h - 64, w, h], fill=(198, 174, 132, 36))
    folds = folds.filter(ImageFilter.GaussianBlur(18))
    img = Image.alpha_composite(img, folds)

    # Iconic Image 1 dark expressive charcoal-ink calligraphy brushstroke graphics!
    ink_layer = Image.new("RGBA", (w, h), (56, 48, 46, 0))
    idraw = ImageDraw.Draw(ink_layer)
    ink = (64, 56, 52, 225)
    ink_soft = (76, 67, 62, 190)

    def brush_curve(pts, width=18, col=ink):
        for i in range(len(pts) - 1):
            t = i / max(1, len(pts) - 2)
            w_seg = max(5, int(width * (0.55 + 0.55 * math.sin(t * math.pi))))
            idraw.line([pts[i], pts[i + 1]], fill=col, width=w_seg, joint="curve")
            r = w_seg // 2
            x1, y1 = pts[i]
            idraw.ellipse([x1 - r, y1 - r, x1 + r, y1 + r], fill=col)

    # Viewer's LEFT jacket panel (u = 0.08..0.46): bold expressive diagonal calligraphic strokes matching Image 1!
    brush_curve([(110, 255), (215, 225), (320, 195), (255, 295), (155, 360), (295, 345), (390, 325)], width=24)
    brush_curve([(140, 445), (245, 405), (355, 390), (275, 485), (170, 565), (305, 535), (385, 515)], width=22)
    brush_curve([(165, 650), (255, 610), (345, 595), (240, 710), (145, 795)], width=20, col=ink_soft)
    brush_curve([(230, 770), (310, 725), (365, 715)], width=16, col=ink_soft)

    # Viewer's RIGHT jacket panel (u = 0.56..0.94): iconic sweeping lower-side calligraphic flourish matching Image 1!
    brush_curve([(690, 540), (745, 465), (780, 415), (710, 560), (635, 685), (610, 760)], width=22)
    brush_curve([(605, 645), (705, 575), (810, 525), (875, 515)], width=20)
    brush_curve([(765, 565), (790, 650), (775, 740), (725, 815), (675, 860)], width=21, col=ink_soft)
    brush_curve([(670, 705), (755, 670), (835, 660)], width=15, col=ink_soft)

    ink_layer = ink_layer.filter(ImageFilter.GaussianBlur(1.2))
    img = Image.alpha_composite(img, ink_layer)

    # Subtle double-needle edge hem & lapel stitching
    draw = ImageDraw.Draw(img)
    st = (205, 184, 144, 195)
    for sx in range(0, w, 18):
        draw.line([(sx, h - 26), (sx + 10, h - 26)], fill=st, width=2)
    for sy in range(0, h, 18):
        draw.line([(496, sy), (496, sy + 10)], fill=st, width=2)
        draw.line([(528, sy), (528, sy + 10)], fill=st, width=2)

    img.convert("RGB").save(os.path.join(TEX_DIR, "hero_jacket_cream.png"), optimize=True)


def make_jeans_pbr_set():
    """Medium-light blue wide-leg denim with soft thigh fade, realistic twill grain, indigo hems & stitching."""
    w, h = 1024, 1024
    base_rgb = (118, 152, 196)
    img = Image.new("RGBA", (w, h), (*base_rgb, 255))
    draw = ImageDraw.Draw(img)

    # Diagonal denim twill micro-weave
    random.seed(99)
    for y in range(0, h, 2):
        v = random.randint(-5, 5)
        draw.line(
            [(0, y), (w, y)],
            fill=(base_rgb[0] + v, base_rgb[1] + v, base_rgb[2] + v, 255),
            width=1,
        )
    for x in range(0, w, 4):
        draw.line([(x, 0), (x, h)], fill=(234, 242, 252, 16), width=1)

    # Soft vintage sun-washed pale thigh & knee fade (exact Image 1!)
    wash = Image.new("RGBA", (w, h), (*base_rgb, 0))
    wd = ImageDraw.Draw(wash)
    wd.ellipse([210, 140, 814, 770], fill=(198, 210, 224, 155))
    wd.ellipse([280, 210, 744, 650], fill=(216, 224, 232, 130))
    wash = wash.filter(ImageFilter.GaussianBlur(56))
    img = Image.alpha_composite(img, wash)

    # Richer denim shading along waist, inner seam, knee creases & wide cuff hem
    shade = Image.new("RGBA", (w, h), (*base_rgb, 0))
    sd = ImageDraw.Draw(shade)
    sd.rectangle([0, 0, w, 130], fill=(88, 120, 166, 135))
    sd.rectangle([0, h - 175, w, h], fill=(82, 114, 162, 160))
    # Subtle soft thigh/knee horizontal fabric drape creases
    for cy in [220, 440, 680, 835]:
        sd.line([(160, cy), (864, cy + 16)], fill=(86, 116, 160, 42), width=16)
    shade = shade.filter(ImageFilter.GaussianBlur(28))
    img = Image.alpha_composite(img, shade)

    draw = ImageDraw.Draw(img)
    # Crisp folded bottom hem line + vintage ochre topstitching!
    draw.line([(0, h - 88), (w, h - 88)], fill=(64, 92, 136, 220), width=5)
    stitch = (204, 174, 122, 220)
    for sx in range(0, w, 20):
        draw.line([(sx, h - 72), (sx + 11, h - 72)], fill=stitch, width=3)
    # Side vertical denim outseam & double topstitch
    for x in [28, w - 28]:
        draw.line([(x, 0), (x, h)], fill=(74, 104, 148, 175), width=4)
        for sy in range(0, h, 20):
            draw.line([(x + (8 if x < 50 else -8), sy), (x + (8 if x < 50 else -8), sy + 11)], fill=stitch, width=3)

    img.convert("RGB").save(os.path.join(TEX_DIR, "hero_jeans_denim.png"), optimize=True)

    # Subtle denim twill + hem normal map
    nw, nh = 256, 256
    nimg = Image.new("RGB", (nw, nh), (128, 128, 255))
    npx = nimg.load()
    for y in range(nh):
        for x in range(nw):
            twill = math.sin((x + y) * 1.4) * 10 + math.sin(y * 0.9) * 4
            hem_bump = -28 if abs(y - (nh - 22)) < 2 else (14 if abs(y - (nh - 20)) < 2 else 0)
            npx[x, y] = (
                int(max(0, min(255, 128 + twill))),
                int(max(0, min(255, 128 + twill * 0.5 + hem_bump))),
                250,
            )
    nimg.save(os.path.join(TEX_DIR, "hero_jeans_normal.png"), optimize=True)


if __name__ == "__main__":
    make_face_skin_texture()
    make_hair_pbr_set()
    make_jacket_texture()
    make_jeans_pbr_set()
    print("Generated all hero collectible textures successfully!")
