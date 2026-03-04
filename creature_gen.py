# creature_gen.py
from __future__ import annotations
from typing import Tuple, Optional
import io
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops

RGB = Tuple[int, int, int]

def _random_color(rng: np.random.Generator) -> RGB:
    """Génère une couleur RGB aléatoire avec une saturation et luminosité minimales."""
    r = rng.integers(0, 256)
    g = rng.integers(0, 256)
    b = rng.integers(0, 256)
    return (r, g, b)

# -----------------------------
# Utilitaires de géométrie
# -----------------------------
def _clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))

def _to_rgba(color: RGB, alpha: int = 255) -> Tuple[int, int, int, int]:
    r, g, b = color
    return (int(r), int(g), int(b), int(alpha))

# -----------------------------
# Génération du contour "blob"
# -----------------------------
def generate_blob_mask(
    size: Tuple[int, int] = (512, 512),
    seed: Optional[int] = None,
    irregularity: float = 0.35,      # 0..1 : quantité de déformation
    harmonics: int = 6,              # nombre de fréquences pour la perturbation
    smoothing_passes: int = 2,       # lissage du rayon
    scale: float = 0.72,             # taille relative du blob
    aa: int = 4                      # suréchantillonnage pour anti-aliasing
):
    """
    Crée un masque L (niveau de gris) d'un blob procédural lisse.
    Retourne (mask_L, center_xy, approx_radius, polygon_points_lowres)
    """
    # Constantes et bornes pour le générateur de blob
    RADIUS_MIN_CLIP = 0.55          # borne inférieure du clip du rayon normalisé
    RADIUS_MAX_CLIP = 1.45          # borne supérieure du clip du rayon normalisé
    HARMONICS_DECAY = 1.35          # facteur de décroissance des harmoniques
    ANGULAR_SAMPLES = 512           # nombre d'échantillons angulaires (plus grand = plus lisse)
    
    # Facteur de sécurité : le rayon est amplifié jusqu'à RADIUS_MAX_CLIP,
    # donc on réduit scale pour garantir que le blob ne dépasse jamais les bords
    safety_factor = RADIUS_MAX_CLIP
    
    rng = np.random.default_rng(seed)
    w, h = size
    W, H = w * aa, h * aa
    cx, cy = W // 2, H // 2
    adjusted_scale = scale / safety_factor
    base_radius = int(min(W, H) * 0.5 * adjusted_scale)

    # Échantillonnage angulaire
    theta = np.linspace(0.0, 2 * np.pi, ANGULAR_SAMPLES, endpoint=False)

    # Perturbation harmonique du rayon
    r = np.ones_like(theta, dtype=np.float64)
    for k in range(1, harmonics + 1):
        amp = irregularity * (1.0 / (k ** HARMONICS_DECAY))
        phase = rng.uniform(0, 2 * np.pi)
        r += amp * np.cos(k * theta + phase)

    # Normalisation / bornes
    r = np.clip(r, RADIUS_MIN_CLIP, RADIUS_MAX_CLIP)

    # Lissage circulaire par convolution
    kernel = np.array([1, 2, 1], dtype=np.float64)
    for _ in range(max(0, int(smoothing_passes))):
        r = np.convolve(np.r_[r[-1], r, r[0]], kernel, mode="same")[1:-1]
        r /= kernel.sum()

    # Rayon final
    r *= base_radius

    # Points (haute résolution pour AA)
    x = cx + (r * np.cos(theta))
    y = cy + (r * np.sin(theta))
    poly_hi = list(map(tuple, np.stack([x, y], axis=1)))

    # Masque haute résolution
    mask_hi = Image.new("L", (W, H), 0)
    d_hi = ImageDraw.Draw(mask_hi)
    d_hi.polygon(poly_hi, fill=255)

    # Redimensionnement avec LANCZOS -> anti-aliasing propre
    mask = mask_hi.resize(size, Image.LANCZOS)

    # Points basse résolution (facultatif : utile pour tracer un contour si besoin)
    scale_down = np.array([aa, aa], dtype=np.float64)
    poly_lo = [(px / aa, py / aa) for (px, py) in poly_hi]

    approx_radius = int(base_radius / aa)

    return mask, (w // 2, h // 2), approx_radius, poly_lo

# -----------------------------
# Yeux (formes & pupilles)
# -----------------------------
def draw_eye_shape(
    draw: ImageDraw.ImageDraw,
    center: Tuple[float, float],
    size: float,
    shape: str = "circle",
    fill=(255, 255, 255, 255),
    square_ratio: float = 0.8, # pour les carrés : hauteur = square_ratio * largeur
    rect_ratio: float = 0.7  # pour les rectangles : hauteur = rect_ratio * largeur
):
    cx, cy = center
    s = size
    if shape == "circle":
        bbox = (cx - s, cy - s, cx + s, cy + s)
        draw.ellipse(bbox, fill=fill)
    elif shape == "square":
        bbox = (cx - s * square_ratio, cy - s * square_ratio, cx + s * square_ratio, cy + s * square_ratio)
        draw.rectangle(bbox, fill=fill)
    elif shape == "rectangle":
        bbox = (cx - s, cy - s*rect_ratio, cx + s, cy + s*rect_ratio)
        draw.rectangle(bbox, fill=fill)
    elif shape == "triangle":
        h = s * math.sqrt(3)
        p1 = (cx, cy - 2 * s / 3)               # sommet haut
        p2 = (cx - s, cy + h / 3)               # bas gauche
        p3 = (cx + s, cy + h / 3)               # bas droit
        draw.polygon([p1, p2, p3], fill=fill)
    elif shape == "triangle_down":
        h = s * math.sqrt(3)
        p1 = (cx, cy + 2 * s / 3)               # sommet bas
        p2 = (cx - s, cy - h / 3)               # haut gauche
        p3 = (cx + s, cy - h / 3)               # haut droit
        draw.polygon([p1, p2, p3], fill=fill)
    else:
        # défaut = cercle
        bbox = (cx - s, cy - s, cx + s, cy + s)
        draw.ellipse(bbox, fill=fill)

def draw_eyes_layer(
    size: Tuple[int, int],
    center: Tuple[int, int],
    radius: int,
    eye_shape: str = "circle",
    eye_rel_size: float = 0.1,     # taille relative à radius
    eye_spacing: float = 0.35,      # distance horizontale en multiples de radius
    pupil_rel: float = 0.2,        # taille pupille relative à l'œil
    y_offset_rel: float = -0.10     # position verticale (négatif = vers le haut)
) -> Image.Image:
    w, h = size
    cx, cy = center
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    eye_s = max(4, eye_rel_size * radius)
    dy = y_offset_rel * radius
    dx = (eye_spacing * radius) / 2.0

    left_c = (cx - dx, cy + dy)
    right_c = (cx + dx, cy + dy)

    # Blanc de l'œil
    fill_white = (0, 0, 0, 255)
    draw_eye_shape(d, left_c, eye_s, eye_shape, fill=fill_white)
    draw_eye_shape(d, right_c, eye_s, eye_shape, fill=fill_white)

    # Pupilles (toujours rondes pour un "regard" lisible)
    pupil_s = max(2, pupil_rel * eye_s)
    offset_pupil = eye_s * -0.2  # léger décalage pour un regard plus vivant
    for ex, ey in [left_c, right_c]:
        bbox = (ex - pupil_s + offset_pupil, ey - pupil_s + offset_pupil, ex + pupil_s + offset_pupil, ey + pupil_s + offset_pupil)
        d.ellipse(bbox, fill=(255, 255, 255, 255))

    return layer

# -----------------------------
# Effets slime/reflet
# -----------------------------
def make_outer_glow(mask: Image.Image, color: RGB, strength: float, blur_px: int) -> Image.Image:
    """Glow externe coloré à partir du masque."""
    strength = _clamp01(strength)
    if strength <= 0:
        return Image.new("RGBA", mask.size, (0, 0, 0, 0))
    
    glow_alpha = mask.filter(ImageFilter.GaussianBlur(radius=blur_px))
    # Ajuste l'intensité globale du glow
    glow_alpha = glow_alpha.point(lambda a: int(a * 0.6 * strength))
    glow = Image.new("RGBA", mask.size, _to_rgba(color, 255))
    glow.putalpha(glow_alpha)
    return glow


def make_specular_highlight(
    size: Tuple[int, int],
    mask: Image.Image,                # masque L (0..255)
    center: Tuple[int, int],
    radius: int,
    strength: float,                  # 0..1 -> alpha cible au centre
    diffusion: float | None = None    # 0..1 -> spread (plus grand = fadeout lent)
) -> Image.Image:
    """
    Reflet avec contrôle indépendant :
    - strength : alpha au centre (1 => blanc)
    - diffusion : étalement (fadeout plus lent si grand)
    Retourne un calque RGBA blanc avec alpha prêt pour alpha_composite.
    """
    # Bornes sûres
    strength = _clamp01(strength)
    if strength <= 0.0:
        return Image.new("RGBA", size, (0, 0, 0, 0))
    if diffusion is None:
        diffusion = strength
    diffusion = _clamp01(diffusion)

    # Assure masque L
    mask_l = mask if mask.mode == "L" else mask.convert("L")

    w, h = size
    cx, cy = center

    # 1) Masque alpha brut : ellipse pleine 255
    alpha_reflect = Image.new("L", size, 0)
    d = ImageDraw.Draw(alpha_reflect)

    # Géométrie de l'ellipse (hotspot en haut-gauche, comme avant)
    rx = radius * 0.65
    ry = radius * 0.45
    ox = radius * 0.35
    oy = radius * 0.35
    bbox = (cx - ox - rx, cy - oy - ry, cx - ox + rx, cy - oy + ry)
    d.ellipse(bbox, fill=255)

    # 2) Flou (diffusion) — plus diffusion est grand, plus le rayon est large
    blur_px = int(max(1, radius * (0.06 + 0.44 * diffusion)))
    alpha_reflect = alpha_reflect.filter(ImageFilter.GaussianBlur(radius=blur_px))

    # 3) Renormalisation : garantir alpha_centre = 255 * strength
    max_a = alpha_reflect.getextrema()[1] or 1
    target_max = int(255 * strength)
    # facteur d'échelle pour atteindre l'alpha cible au centre
    scale = target_max / max_a
    alpha_reflect = alpha_reflect.point(lambda a: min(255, int(a * scale)))

    # 4) Clip par le masque du blob (préserve anti-aliasing du bord)
    clipped_alpha = ImageChops.multiply(alpha_reflect, mask_l)

    # 5) Calque blanc avec cet alpha
    spec = Image.new("RGBA", size, (255, 255, 255, 0))
    spec.putalpha(clipped_alpha)
    return spec


# -----------------------------
# Rendu principal
# -----------------------------
def render_creature(
    size: Tuple[int, int] = (512, 512),
    seed: Optional[int] = None,
    base_color: Optional[RGB] = None,
    background: Tuple[int, int, int, int] = (0, 0, 0, 0),  # transparent par défaut (PNG)
    eye_shape: str = "circle",           # "circle" | "square" | "triangle"
    eye_rel_size: float = 0.14,
    eye_spacing: float = 0.36,
    glow_strength: float = 0.6,
    reflect_strength: float = 0.9,
    blur_reflect:float = 0.3,
    irregularity: float = 0.35, 
    harmonics: int = 6,              
    outline: bool = False,
    outline_color: Optional[RGB] = None,
) -> Image.Image:
    """
    Génère une créature procédurale RGBA.

    Retour: PIL.Image RGBA
    """
    # 0) Genere une couleur de base si pas spécifiée
    if base_color is None:
        rng = np.random.default_rng(seed)
        base_color = _random_color(rng)

    # 1) Masque du blob
    mask, center, radius, _poly = generate_blob_mask(
        size=size,
        seed=seed,
        irregularity=irregularity,
        harmonics=harmonics
    )

    # 2) Fond
    canvas = Image.new("RGBA", size, background)

    # 3) Glow (slime) en dessous
    glow = make_outer_glow(mask, base_color, strength=glow_strength * 0.55, blur_px=max(4, int(radius * 0.18)))
    canvas = Image.alpha_composite(canvas, glow)

    # 4) Corps coloré (découpé par le masque)
    body = Image.new("RGBA", size, _to_rgba(base_color, 255))
    body.putalpha(mask)
    canvas = Image.alpha_composite(canvas, body)

    # 5) Reflet specular (au-dessus)
    spec = make_specular_highlight(size, mask, center, radius, strength=reflect_strength, diffusion=blur_reflect)
    # Simule un mode "screen"
    canvas = Image.alpha_composite(canvas, spec)
    # canvas = ImageChops.screen(canvas, spec)

    # 6) Yeux (dans les limites du blob via masque)
    eyes = draw_eyes_layer(size, center, radius, eye_shape=eye_shape, eye_rel_size=eye_rel_size, eye_spacing=eye_spacing)
    eyes_clipped = Image.new("RGBA", size, (0, 0, 0, 0))
    eyes_clipped.paste(eyes, (0, 0), mask)  # coupe ce qui dépasse
    canvas = Image.alpha_composite(canvas, eyes_clipped)

    # 7) Option contour (fin, discret)
    if outline:
        # Détecte les contours du masque
        edges = mask.filter(ImageFilter.FIND_EDGES)
        # Épaissir légèrement
        edges = edges.filter(ImageFilter.MaxFilter(size=3))
        col = outline_color if outline_color is not None else tuple(max(0, c - 60) for c in base_color)
        outline_layer = Image.new("RGBA", size, _to_rgba(col, 255))
        outline_layer.putalpha(edges.point(lambda a: int(a * 0.6)))  # alpha modéré
        canvas = Image.alpha_composite(canvas, outline_layer)

    return canvas

# -----------------------------
# Aide : sauvegarde / bytes
# -----------------------------
def to_png_bytes(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf.read()

# -----------------------------
# Démo locale
# -----------------------------
if __name__ == "__main__":
    # Exemple: génère quelques variantes reproductibles
    for i, shape in enumerate(["circle", "square", "rectangle", "triangle", "triangle_down"]):
        im = render_creature(
            size=(512, 512),
            seed=42 + i,
            base_color=(60, 200, 150),
            background=(0, 0, 0, 0),      # PNG transparent
            eye_shape=shape,
            eye_spacing=0.38,
            glow_strength=0.65,
            irregularity=0.33,
            outline=True
        )
        im.save(f"creature_{shape}.png", "PNG")