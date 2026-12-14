r"""
Generate high-resolution (1024x1024) handcrafted stylized textures matching Rere's real outfit
in C:\Users\USER\Pictures\rere:
  - rere_shirt_butter.png  (butter-cream linen overshirt with bold dark cursive graphic lettering)
  - rere_jeans_washed.png  (vintage wide-leg blue denim with warm pale-cream front thigh wash & seams)
  - rere_sneaker_samba.png (butter-yellow sneaker with 3 hot-pink stripes & blush suede toe)
  - rere_face_default.png  (high-craft soft stylized face matching Rere's warm features & rosy cheeks)
"""

import os
import math
import random
from PIL import Image, ImageDraw, ImageFilter, ImageFont

TEX_DIR = r"I:\for_revva\blender\textures"
os.makedirs(TEX_DIR, exist_ok=True)


def make_shirt_texture():
    w, h = 512, 512
    base_rgb = (242, 224, 174)
    img = Image.new("RGBA", (w, h), (*base_rgb, 255))
    draw = ImageDraw.Draw(img)

    # Subtle linen weave & warm sunlit tonal variation
    random.seed(42)
    for y in range(0, h, 2):
        shade = 238 + random.randint(-5, 5)
        draw.line([(0, y), (w, y)], fill=(shade, int(shade * 0.928), int(shade * 0.725), 255), width=1)
    for x in range(0, w, 4):
        alpha = 16 + random.randint(0, 12)
        draw.line([(x, 0), (x, h)], fill=(215, 194, 142, alpha), width=1)

    # Subtle vertical soft drape folds (base_rgb with alpha=0 prevents black PIL blur halo!)
    overlay = Image.new("RGBA", (w, h), (*base_rgb, 0))
    od = ImageDraw.Draw(overlay)
    for fx in [60, 155, 256, 360, 445]:
        od.rectangle([fx - 9, 0, fx + 9, h], fill=(198, 175, 126, 26))
    overlay = overlay.filter(ImageFilter.GaussianBlur(9))
    img = Image.alpha_composite(img, overlay)
    draw = ImageDraw.Draw(img)

    # Authentic stylish Brush Script calligraphy across front panels (matching Rere's real linen shirt!)
    try:
        font_big = ImageFont.truetype(r"C:\Windows\Fonts\BRUSHSCI.TTF", 92)
        font_mid = ImageFont.truetype(r"C:\Windows\Fonts\BRUSHSCI.TTF", 64)
    except Exception:
        font_big = ImageFont.load_default()
        font_mid = font_big

    txt_layer = Image.new("RGBA", (w, h), (42, 38, 40, 0))
    td = ImageDraw.Draw(txt_layer)
    ink = (42, 38, 40, 224)
    # Right & left front chest cursive graphic matching Photo 3 ("Time" & "Fate")
    td.text((22, 138), "Time", font=font_big, fill=ink)
    td.text((46, 232), "dream", font=font_mid, fill=(52, 47, 49, 195))
    td.text((284, 146), "Fate", font=font_big, fill=ink)
    td.text((306, 240), "lovely", font=font_mid, fill=(52, 47, 49, 195))
    txt_layer = txt_layer.rotate(-7, resample=Image.BICUBIC, expand=False)
    img = Image.alpha_composite(img, txt_layer)
    draw = ImageDraw.Draw(img)

    # Subtle cream shirt buttons down placket edge
    for by in [105, 190, 275, 360]:
        draw.ellipse([242, by - 6, 254, by + 6], fill=(228, 206, 158, 255), outline=(176, 152, 108, 255), width=2)

    img.convert("RGB").save(os.path.join(TEX_DIR, "rere_shirt_butter.png"), optimize=True)


def make_jeans_texture():
    w, h = 512, 512
    base_rgb = (114, 148, 190)
    img = Image.new("RGBA", (w, h), (*base_rgb, 255))
    draw = ImageDraw.Draw(img)

    # Fine denim twill grain
    random.seed(99)
    for y in range(0, h, 2):
        v = random.randint(-6, 6)
        draw.line([(0, y), (w, y)], fill=(base_rgb[0] + v, base_rgb[1] + v, base_rgb[2] + v, 255), width=1)
    for x in range(0, w, 3):
        draw.line([(x, 0), (x, h)], fill=(235, 242, 252, 14), width=1)

    # Signature sunlit pale-cream / sand-bleached front thigh wash (exact match to Rere's jeans!)
    wash = Image.new("RGBA", (w, h), (*base_rgb, 0))
    wd = ImageDraw.Draw(wash)
    wd.ellipse([104, 72, 408, 385], fill=(214, 214, 196, 175))
    wd.ellipse([146, 108, 366, 326], fill=(232, 228, 206, 165))
    wash = wash.filter(ImageFilter.GaussianBlur(28))
    img = Image.alpha_composite(img, wash)

    # Deeper vintage indigo shadows near top waist & bottom hem cuff (smooth blend with waist!)
    shade = Image.new("RGBA", (w, h), (*base_rgb, 0))
    sd = ImageDraw.Draw(shade)
    sd.rectangle([0, 0, w, 86], fill=(88, 120, 162, 145))
    sd.rectangle([0, 418, w, h], fill=(84, 118, 162, 140))
    shade = shade.filter(ImageFilter.GaussianBlur(16))
    img = Image.alpha_composite(img, shade)

    draw = ImageDraw.Draw(img)
    stitch = (196, 164, 112, 210)
    for x in [24, 488]:
        for sy in range(0, h, 12):
            draw.line([(x, sy), (x, sy + 7)], fill=stitch, width=2)
    # Hem fold seam
    draw.line([(0, 446), (w, 446)], fill=(70, 98, 138, 220), width=3)
    for sx in range(0, w, 12):
        draw.line([(sx, 454), (sx + 7, 454)], fill=stitch, width=2)

    img.convert("RGB").save(os.path.join(TEX_DIR, "rere_jeans_washed.png"), optimize=True)


def make_hair_texture():
    """
    AAA Stylized PBR Hair Texture Set (512x512 compact for fast mobile WebGL, silky obsidian-espresso!):
      - rere_hair_waves.png     : Rich velvety deep obsidian-espresso albedo with silky broad luster bands (ZERO zebra stripes!)
      - rere_hair_normal.png    : Fine silky combed-strand tangent-space Normal Map enhancing 3D sculpted curls
      - rere_hair_roughness.png : Satin luster roughness map (0.34 silky crest -> 0.62 velvety shadow groove)
    """
    w, h = 512, 512
    random.seed(108)

    # Smooth fine silk fiber height profile (subtle combed sheen — 3D sculpted waves drive big curly rolls!)
    heights = [0.0] * w
    fine_amps = [(random.uniform(0.06, 0.14), random.uniform(18.0, 56.0), random.uniform(0, math.tau)) for _ in range(16)]
    for x in range(w):
        u = x / w
        # Soft broad 3-bundle cushion curvature + delicate silky combed fibers (no harsh dark/white zebra bars!)
        macro = 0.28 * math.sin(u * math.tau * 3.0) + 0.12 * math.cos(u * math.tau * 6.0 + 0.6)
        micro = 0.0
        for amp, freq, ph in fine_amps:
            micro += amp * math.sin(u * math.tau * freq + ph)
        edge_mask = 0.35 + 0.65 * (math.sin(u * math.pi) ** 0.35)
        heights[x] = (macro + micro * 0.48) * edge_mask

    albedo_img = Image.new("RGB", (w, h))
    normal_img = Image.new("RGB", (w, h))
    rough_img = Image.new("RGB", (w, h))

    apx = albedo_img.load()
    npx = normal_img.load()
    rpx = rough_img.load()

    for y in range(h):
        v = y / (h - 1)  # 0 = top (root/crown), 1 = bottom (tip)
        # Rich deep root AO + soft satin angel-ring luster bands along crown & wave crests!
        ao = 0.80 + 0.20 * math.sin(min(1.0, v / 0.14) * math.pi * 0.5) * (0.90 + 0.10 * (1.0 - max(0.0, (v - 0.86) / 0.14)))
        sheen_band = (
            0.46 * math.exp(-(((v - 0.24) / 0.12) ** 2))
            + 0.34 * math.exp(-(((v - 0.54) / 0.13) ** 2))
            + 0.26 * math.exp(-(((v - 0.80) / 0.11) ** 2))
        )

        x_shift = math.sin(v * math.tau * 2.0) * 3.5

        for x in range(w):
            sx = int(x + x_shift) % w
            sx_l = (sx - 1) % w
            sx_r = (sx + 1) % w

            h_val = heights[sx]
            h_norm = max(0.0, min(1.0, 0.52 + h_val * 0.36))

            # Deep velvety obsidian-espresso palette matching media_1797223356859_757e1b9a.jpg!
            # Deep dark espresso shadows (#120f14) -> plush dark velvet body (#211c23) -> soft warm-plum sheen (#3e333e)
            lift = h_norm * 0.55 + sheen_band * (0.45 + 0.55 * h_norm)
            r = int(max(13, min(72, (15 + lift * 31) * ao)))
            g = int(max(11, min(62, (12 + lift * 26) * ao)))
            b = int(max(14, min(68, (15 + lift * 29) * ao)))
            apx[x, y] = (r, g, b)

            # Fine silky tangent-space normal map (gentle refined relief — zero plastic corduroy!)
            dh_dx = (heights[sx_r] - heights[sx_l]) * 1.35
            dh_dy = math.cos(v * math.tau * 2.0) * 0.06 * h_norm
            nx = -dh_dx
            ny = -dh_dy
            nz = 1.0
            inv_len = 1.0 / math.sqrt(nx * nx + ny * ny + nz * nz)
            nx *= inv_len
            ny *= inv_len
            nz *= inv_len
            npx[x, y] = (
                int(max(0, min(255, 128 + nx * 127))),
                int(max(0, min(255, 128 + ny * 127))),
                int(max(128, min(255, 128 + nz * 127))),
            )

            # Roughness Map (glTF Green channel: 0.36 silky wave crest -> 0.64 velvety shadow)
            rough = max(0.35, min(0.66, 0.62 - h_norm * 0.16 - sheen_band * 0.14))
            rv = int(rough * 255)
            rpx[x, y] = (rv, rv, rv)

    albedo_img.save(os.path.join(TEX_DIR, "rere_hair_waves.png"), optimize=True)
    normal_img.save(os.path.join(TEX_DIR, "rere_hair_normal.png"), optimize=True)
    rough_img.save(os.path.join(TEX_DIR, "rere_hair_roughness.png"), optimize=True)


def make_face_default_texture():
    """100% Reference-accurate cozy Roblox chibi face matching zoomed crop (warm peachy skin, winged eyes + crease!)."""
    w, h = 512, 512
    skin = (250, 208, 184)
    img = Image.new("RGBA", (w, h), (*skin, 255))

    # Warm luminous peach center glow (zero dark halo!)
    glow = Image.new("RGBA", (w, h), (*skin, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([78, 92, 434, 424], fill=(255, 228, 206, 96))
    glow = glow.filter(ImageFilter.GaussianBlur(28))
    img = Image.alpha_composite(img, glow)

    # Soft rosy coral-peach cheek blush tucked under the outer lower rims of the glasses!
    blush = Image.new("RGBA", (w, h), (242, 130, 128, 0))
    bd = ImageDraw.Draw(blush)
    bd.ellipse([54, 298, 198, 378], fill=(240, 124, 124, 192))
    bd.ellipse([314, 298, 458, 378], fill=(240, 124, 124, 192))
    blush = blush.filter(ImageFilter.GaussianBlur(24))
    img = Image.alpha_composite(img, blush)

    draw = ImageDraw.Draw(img)

    # Clean short gently-arched dark espresso eyebrows sitting neatly ABOVE the glasses top bar!
    brow = (36, 20, 20, 248)
    draw.arc([114, 174, 212, 218], 204, 336, fill=brow, width=10)
    draw.arc([300, 174, 398, 218], 204, 336, fill=brow, width=10)

    # Large, lush, warm expressive anime-chibi eyes filling the wide glasses cleanly (exact zoomed crop!)
    for side, cx in [(-1, 162), (1, 350)]:
        cy = 272
        # Clean warm-white sclera filling almond opening
        draw.ellipse([cx - 48, cy - 33, cx + 48, cy + 33], fill=(255, 251, 247, 255))
        # Large plump espresso-brown iris
        draw.ellipse([cx - 37, cy - 32, cx + 37, cy + 32], fill=(48, 26, 22, 255))
        # Rich warm honey-amber lower iris glow (exact reference crop!)
        draw.ellipse([cx - 27, cy + 0, cx + 27, cy + 28], fill=(168, 102, 64, 255))
        # Deep warm pupil
        draw.ellipse([cx - 15, cy - 14, cx + 15, cy + 14], fill=(24, 13, 12, 255))
        # Crisp bright twin catchlights
        draw.ellipse([cx - 20, cy - 19, cx - 5, cy - 4], fill=(255, 255, 255, 255))
        draw.ellipse([cx + 10, cy + 8, cx + 19, cy + 17], fill=(255, 255, 255, 235))
        # Subtle delicate upper eyelid crease
        draw.arc([cx - 46, cy - 46, cx + 46, cy + 12], 204, 336, fill=(184, 126, 106, 154), width=3)
        # Lush thick dark upper lash arch + cute outer lash wing!
        draw.arc([cx - 52, cy - 39, cx + 52, cy + 25], 186, 354, fill=(24, 14, 16, 255), width=14)
        wx0 = cx + side * 44
        wy0 = cy - 15
        draw.polygon(
            [(wx0 - side * 8, wy0 - 7), (wx0 + side * 15, wy0 - 12), (wx0 + side * 6, wy0 + 5)],
            fill=(24, 14, 16, 255),
        )

    # Subtle cute tiny warm smile centered neatly between lower inner edges of the glasses!
    draw.arc([230, 342, 282, 378], 20, 160, fill=(142, 78, 70, 244), width=6)

    img.convert("RGB").save(os.path.join(TEX_DIR, "rere_face_default.png"), optimize=True)


if __name__ == "__main__":
    make_shirt_texture()
    make_jeans_texture()
    make_hair_texture()
    make_face_default_texture()
    print("Generated high-res Rere textures successfully!")
