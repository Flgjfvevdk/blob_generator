from PIL import Image
import math

def generate_idle_animation(input_png, output_gif, frames=30, scale_amplitude=0.08, duration=80):
    """
    Génère une animation idle (respiration) à partir d'un PNG.
    
    - input_png : chemin du fichier source (PNG)
    - output_gif : chemin du fichier GIF à créer
    - frames : nombre de frames dans l'animation
    - scale_amplitude : amplitude de l’étirement (0.08 = 8%)
    - duration : durée de chaque frame en ms
    """
    
    base = Image.open(input_png).convert("RGBA")
    w, h = base.size
    
    animation_frames = []

    for i in range(frames):
        # facteur sinus seulement pour un mouvement doux
        t = (math.sin(2 * math.pi * i / frames) + 1) / 2  # 0 → 1
        # scale varie entre -scale_amplitude et +scale_amplitude
        scale = 1 + (t - 0.5) * 2 * scale_amplitude

        # on étire verticalement et compresse horizontalement (inversement proportionnel)
        new_w = int(w / scale)
        new_h = int(h * scale)

        # resize avec interpolation
        frame = base.resize((new_w, new_h), Image.LANCZOS)

        # replacer l’image au centre dans un canevas original
        canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        canvas.paste(frame, ((w - new_w) // 2, (h - new_h) // 2), frame)

        animation_frames.append(canvas)

    # sauvegarde en GIF animé
    animation_frames[0].save(
        output_gif,
        save_all=True,
        append_images=animation_frames[1:],
        duration=duration,
        loop=0,
        disposal=2
    )

    print("Animation générée :", output_gif)


# Exemple d’appel :
generate_idle_animation(
    input_png="ma_creature.png",
    output_gif="ma_creature_idle.gif",
    frames=40,
    scale_amplitude=0.1  # 10% d'étirement
)