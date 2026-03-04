import pygame
import os

def load_frames_from_folder(folder):
    """Charge tous les PNG du dossier, triés par ordre alphabétique."""
    frames = []
    for filename in sorted(os.listdir(folder)):
        if filename.endswith(".png"):
            testeuh = os.path.join(folder, filename)
            frames.append(pygame.image.load(os.path.join(folder, filename)).convert_alpha())
    return frames

def main(folder, number_of_sprites=3, fps=12):
    pygame.init()
    pygame.display.set_mode((100, 100))

    # Charge les frames
    frames = load_frames_from_folder(folder)
    if not frames:
        print("Aucun PNG trouvé dans le dossier !")
        return
        
    frame_width, frame_height = frames[0].get_size()

    # Fenêtre large pour afficher plusieurs sprites côte à côte
    screen = pygame.display.set_mode((frame_width * number_of_sprites + 40, frame_height + 40))
    pygame.display.set_caption("Animation sprites")

    clock = pygame.time.Clock()
    running = True
    frame_index = 0

    # Positions des sprites (espacés automatiquement)
    positions = []
    for i in range(number_of_sprites):
        x = 20 + i * (frame_width + 10)
        y = 20
        positions.append((x, y))

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        screen.fill((40, 40, 40))  # fond gris foncé

        # Affiche chaque sprite avec la frame actuelle
        for pos in positions:
            screen.blit(frames[frame_index], pos)

        pygame.display.flip()

        # Passe à la frame suivante
        frame_index = (frame_index + 1) % len(frames)

        clock.tick(fps)

    pygame.quit()


# Exemple d'exécution :
# - Affiche 5 slimes animés
# - Charge tous les PNG du dossier "slime_idle"
if __name__ == "__main__":
    main(folder="ma_creature_idle", number_of_sprites=1, fps=20)
    