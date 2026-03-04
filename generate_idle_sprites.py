import os
import math
from PIL import Image
from loop_anim import main as loop_anim_main

def generate_idle_sprites(
    input_png,
    output_folder="idle_sprites",
    frames=30,
    scale_amplitude=0.08
):
    """
    Génère plusieurs PNG représentant une animation idle (respiration).
    Aucun GIF → aucune perte de qualité.
    """

    # Charge l'image sans perte
    base = Image.open(input_png).convert("RGBA")
    w, h = base.size

    # Crée le dossier si nécessaire
    os.makedirs(output_folder, exist_ok=True)

    for i in range(frames):
        # courbe sinusoïdale lissée pour l'effet respiration
        t = (math.sin(2 * math.pi * i / frames) + 1) / 2
        scale = 1 + (t - 0.5) * 2 * scale_amplitude
        
        # Application du squash/stretch : étire verticalement, compresse horizontalement
        new_w = int(w / scale)
        new_h = int(h * scale)

        # Redimensionnement haute qualité
        frame = base.resize((new_w, new_h), Image.LANCZOS)

        # Repositionnement au centre dans un canevas de même taille que l'image originale
        canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        canvas.paste(frame, ((w - new_w) // 2, (h - new_h) // 2), frame)

        # Sauvegarde
        filename = f"frame_{i:03}.png"
        canvas.save(os.path.join(output_folder, filename))

    print(f"{frames} sprites générés dans : {output_folder}")


if __name__ == "__main__":
    name_png = "ma_creature"
    generate_idle_sprites(
        input_png=f"{name_png}.png",
        output_folder=f"{name_png}_idle",
        frames=40,
        scale_amplitude=0.1
    )
    loop_anim_main(folder=f"{name_png}_idle", number_of_sprites=1, fps=20)
    
    
