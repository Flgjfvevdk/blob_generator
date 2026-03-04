from creature_gen import render_creature

img = render_creature(
    size=(512, 512),
    seed=None,                     # None -> aléatoire à chaque appel
    base_color=None,   # couleur du blob #(120, 170, 255)
    background=(0, 0, 0, 0),      # transparent
    eye_shape="circle",         # "circle", "square", "triangle, "triangle_down, rectangle"
    eye_rel_size=0.12,
    eye_spacing=0.34,
    glow_strength=0.5,
    reflect_strength=0.8,
    blur_reflect=0.3,
    irregularity=0.4,
    harmonics=8,
    outline=True
)
img.save("ma_creature.png", "PNG")