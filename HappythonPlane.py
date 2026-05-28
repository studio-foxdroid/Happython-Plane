import pygame
import sys
import random
import os

# --- Configuration et Constantes ---
SCREEN_WIDTH = 1800
SCREEN_HEIGHT = 900
GRAVITY = 0.20
FLY_SPEED = -5
DIVE_SPEED = 5
PIPE_GAP = 260  # Espace vertical entre le tube du haut et le tube du bas

# Dossier contenant tous les fichiers du jeu (images, sons)
ASSET_DIR = "ressources"

# Initialisation de Pygame
pygame.init()
pygame.mixer.init()  # Initialisation du système audio
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Happython Plane")
clock = pygame.time.Clock()  # Contrôleur de rafraîchissement d'écran (FPS)

# --- Dictionnaire de faits (Trivia Popups) ---
TRIVIA_MESSAGES = {
    2: "Contrairement à ce que l'on pense, Python ne doit pas son nom au serpent, mais à la troupe d'humoristes britanniques Monty Python. Le créateur, Guido van Rossum, était un immense fan de leur émission.",
    3: "Pygame est sorti en 2000, ce qui en fait l'une de la plus anciennes bibliothèques de création de jeux encore activement utilisée et mise à jour aujourd'hui.",
    4: "Python est massivement utilisé par la NASA pour analyser les données spatiales et automatiser les systèmes au sol. Il a même joué un rôle clé dans le traitement de la toute première image d'un trou noir.",
    5: "Bien que le code est en Python, Pygame s'appuie sur la bibliothèque SDL écrite en C. Cela lui permet de gérer les graphismes et le son de manière très rapide et optimisée.",
    6: "Python cache un \"Easter egg\" (une fonction cachée humoristique). Si vous tapez import antigravity dans votre script ou votre console, cela ouvrira automatiquement votre navigateur web sur une bande dessinée en ligne (xkcd) qui se moque gentiment de la facilité déconcertante avec laquelle on peut coder en Python."
}

# --- Chargement des Assets ---
bg_images = {}  # Dictionnaire pour stocker les images de fond des niveaux 1 à 6

try:
    # Chargement et optimisation du logo de l'application
    logo_img = pygame.image.load(os.path.join(ASSET_DIR, "logo.png")).convert_alpha()
    pygame.display.set_icon(logo_img)

    # Chargement et redimensionnement de l'avion du joueur
    plane_img = pygame.image.load(os.path.join(ASSET_DIR, "aircraft.png")).convert_alpha()
    plane_img = pygame.transform.scale(plane_img, (85, 60))

    # Chargement du visuel des obstacles (ici des nuages qui agissent comme des tubes)
    pipe_img = pygame.image.load(os.path.join(ASSET_DIR, "cloud.png")).convert_alpha()
    pipe_img = pygame.transform.scale(pipe_img, (45, 600))  # Ajustement de la largeur personnalisée ici
except Exception as e:
    # En cas d'absence des images, génération de formes géométriques de secours
    print(f"Erreur de chargement des images de base : {e}")
    plane_img = pygame.Surface((85, 60), pygame.SRCALPHA)
    pygame.draw.polygon(plane_img, (255, 60, 60), [(0, 30), (55, 0), (85, 30), (55, 60)])
    pipe_img = pygame.Surface((45, 500))
    pipe_img.fill((46, 139, 87))

# --- Chargement des Effets Sonores ---
try:
    sound_lose = pygame.mixer.Sound(os.path.join(ASSET_DIR, "lose.ogg"))
    sound_space = pygame.mixer.Sound(os.path.join(ASSET_DIR, "space.ogg"))
    sound_win = pygame.mixer.Sound(os.path.join(ASSET_DIR, "win.ogg"))
except Exception as e:
    print(f"Erreur de chargement des fichiers audio (.ogg) : {e}")


    # Classe fictive (Mock) pour éviter que le jeu ne plante si l'audio est manquant
    class MockSound:
        def play(self): pass


    sound_lose = sound_space = sound_win = MockSound()

# --- Chargement dynamique des 6 images de fond ---
fallback_colors = {
    1: (135, 206, 235),  # Niveau 1 : Bleu ciel
    2: (100, 149, 237),  # Niveau 2 : Bleu bleuet
    3: (72, 61, 139),  # Niveau 3 : Ardoise foncé
    4: (47, 79, 79),  # Niveau 4 : Gris ardoise foncé
    5: (25, 25, 112),  # Niveau 5 : Bleu nuit
    6: (20, 20, 20)  # Niveau 6 : Presque noir / Espace
}

for lvl in range(1, 7):
    try:
        bg_path = os.path.join(ASSET_DIR, f"background{lvl}.png")
        img = pygame.image.load(bg_path).convert()
        bg_images[lvl] = pygame.transform.scale(img, (SCREEN_WIDTH, SCREEN_HEIGHT))
    except Exception as e:
        # Couleur unie appliquée si l'image .png correspondante est introuvable
        print(f"background{lvl}.png introuvable dans {ASSET_DIR}, utilisation d'une couleur de secours.")
        fallback_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        fallback_surface.fill(fallback_colors[lvl])
        bg_images[lvl] = fallback_surface


# --- Classes du Jeu ---

class Plane:
    def __init__(self):
        # Positionnement initial de l'avion au centre vertical, à gauche de l'écran
        self.rect = plane_img.get_rect(center=(150, SCREEN_HEIGHT // 2))
        self.movement = 0  # Vitesse verticale actuelle
        self.angle = 0  # Angle d'inclinaison visuelle de l'avion

    def update(self, keys):
        # Gestion de la physique de l'avion selon les touches pressées
        if keys[pygame.K_UP]:
            self.movement = FLY_SPEED
            self.angle = 20  # Orientation vers le haut
        elif keys[pygame.K_DOWN]:
            self.movement = DIVE_SPEED
            self.angle = -20  # Orientation vers le bas
        else:
            self.movement += GRAVITY  # Chute progressive due à la gravité
            self.angle = 0  # Retour à plat

        # Application du déplacement sur l'axe Y (vertical)
        self.rect.centery += int(self.movement)

    def draw(self):
        # Application de la rotation visuelle sans altérer l'image source originale
        rotated_plane = pygame.transform.rotate(plane_img, self.angle)
        new_rect = rotated_plane.get_rect(center=self.rect.center)
        screen.blit(rotated_plane, new_rect)


class Pipe:
    def __init__(self):
        # Génération hors-écran à droite, hauteur aléatoire pour créer de la variété
        self.pos_x = SCREEN_WIDTH + 100
        self.height = random.randint(100, SCREEN_HEIGHT - 100 - PIPE_GAP)

        # Positionnement des rectangles de collision pour le tube du haut et du bas
        self.bottom_rect = pipe_img.get_rect(midtop=(self.pos_x, self.height + PIPE_GAP // 2))
        self.top_rect = pipe_img.get_rect(midbottom=(self.pos_x, self.height - PIPE_GAP // 2))

    def update(self, current_speed):
        # Déplacement de l'obstacle vers la gauche selon la vitesse actuelle du niveau
        self.pos_x -= current_speed
        self.bottom_rect.centerx = self.pos_x
        self.top_rect.centerx = self.pos_x

    def draw(self):
        # Le tube supérieur est retourné verticalement (Flip) pour donner l'effet de suspension
        screen.blit(pygame.transform.flip(pipe_img, False, True), self.top_rect)
        screen.blit(pipe_img, self.bottom_rect)


# --- Fenêtre Pop-up (Changement de Niveau) ---
def show_popup(message):
    # Prendre une capture d'écran du jeu pour la figer en arrière-plan
    snapshot = screen.copy()

    font_title = pygame.font.SysFont("Arial", 32, bold=True)
    font_text = pygame.font.SysFont("Arial", 22)
    font_btn = pygame.font.SysFont("Arial", 24, bold=True)

    # Découper automatiquement le texte pour qu'il s'adapte à la largeur du pop-up
    words = message.split(' ')
    lines = []
    current_line = ""
    max_text_width = 800

    for word in words:
        if font_text.size(current_line + word)[0] < max_text_width:
            current_line += word + " "
        else:
            lines.append(current_line)
            current_line = word + " "
    lines.append(current_line)

    # Dimensions de la boîte pop-up
    popup_width, popup_height = 950, 480
    popup_rect = pygame.Rect((SCREEN_WIDTH - popup_width) // 2, (SCREEN_HEIGHT - popup_height) // 2, popup_width,
                             popup_height)

    # Dimensions du bouton OK
    btn_width, btn_height = 150, 50
    btn_rect = pygame.Rect(popup_rect.centerx - btn_width // 2, popup_rect.bottom - 80, btn_width, btn_height)

    waiting = True
    while waiting:
        # Gestion des événements dans le pop-up
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.MOUSEBUTTONDOWN:
                # Clic gauche sur le bouton OK pour fermer la fenêtre
                if event.button == 1 and btn_rect.collidepoint(event.pos):
                    waiting = False
            if event.type == pygame.KEYDOWN:
                # Touches clavier de secours pour valider et fermer la fenêtre
                if event.key in [pygame.K_RETURN, pygame.K_SPACE, pygame.K_ESCAPE]:
                    waiting = False

        # Dessiner le fond du jeu figé
        screen.blit(snapshot, (0, 0))

        # Ajouter un filtre sombre semi-transparent sur tout l'écran
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        screen.blit(overlay, (0, 0))

        # Dessiner la boîte du Pop-up
        pygame.draw.rect(screen, (30, 30, 45), popup_rect, border_radius=15)
        pygame.draw.rect(screen, (0, 255, 100), popup_rect, width=3, border_radius=15)

        # Titre
        title_surf = font_title.render("FÉLICITATIONS ! NIVEAU SUPÉRIEUR", True, (0, 255, 100))
        screen.blit(title_surf, (popup_rect.centerx - title_surf.get_width() // 2, popup_rect.top + 35))

        # Affichage des lignes de texte centrées
        y_offset = popup_rect.top + 120
        for line in lines:
            text_surf = font_text.render(line.strip(), True, (240, 240, 240))
            screen.blit(text_surf, (popup_rect.centerx - text_surf.get_width() // 2, y_offset))
            y_offset += 35

        # Effet visuel au survol de la souris sur le bouton OK
        mouse_pos = pygame.mouse.get_pos()
        btn_color = (0, 210, 90) if btn_rect.collidepoint(mouse_pos) else (0, 160, 70)

        # Dessiner le bouton OK
        pygame.draw.rect(screen, btn_color, btn_rect, border_radius=8)
        btn_text = font_btn.render("OK", True, (255, 255, 255))
        screen.blit(btn_text,
                    (btn_rect.centerx - btn_text.get_width() // 2, btn_rect.centery - btn_text.get_height() // 2))

        pygame.display.update()
        clock.tick(60)


# --- Écran de Chargement ---
def show_loading_screen():
    font_large = pygame.font.SysFont("Arial", 48, bold=True)
    font_sub = pygame.font.SysFont("Arial", 24)

    progress = 0
    while progress < 100:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

        # Fond d'écran du premier niveau utilisé pour le menu de démarrage
        screen.blit(bg_images[1], (0, 0))

        # Assombrissement léger pour rendre le texte plus lisible
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 100))
        screen.blit(overlay, (0, 0))

        # Textes de présentation du jeu et des crédits
        title_surface = font_large.render("HAPPYTHON PLANE", True, (255, 255, 255))
        level_surface = font_sub.render("Par Amael, Prisca, Jade, Juliana", True, (200, 250, 200))
        control_surface = font_sub.render("Contrôles : touches HAUT / BAS pour voler | ESPACE pour un effet sonore",
                                          True,
                                          (255, 215, 0))

        screen.blit(title_surface, (SCREEN_WIDTH // 2 - title_surface.get_width() // 2, 180))
        screen.blit(level_surface, (SCREEN_WIDTH // 2 - level_surface.get_width() // 2, 250))
        screen.blit(control_surface, (SCREEN_WIDTH // 2 - control_surface.get_width() // 2, 300))

        # Dessin de la structure de la barre de progression (contour/fond)
        bar_width, bar_height = 400, 30
        bar_x = SCREEN_WIDTH // 2 - bar_width // 2
        bar_y = 400
        pygame.draw.rect(screen, (50, 50, 50), (bar_x, bar_y, bar_width, bar_height), border_radius=5)

        # Dessin du remplissage dynamique de la barre
        current_bar_width = int((progress / 100) * bar_width)
        pygame.draw.rect(screen, (0, 255, 100), (bar_x, bar_y, current_bar_width, bar_height), border_radius=5)

        # Simulation d'un chargement fluide
        progress += 1.5

        pygame.display.update()
        clock.tick(60)


# --- Boucle Principale ---

def main():
    show_loading_screen()

    # Initialisation des entités de jeu
    plane = Plane()
    pipes = []
    SPAWNPIPE = pygame.USEREVENT
    pygame.time.set_timer(SPAWNPIPE, 1500)  # Un nouvel obstacle apparaît toutes les 1.5 secondes

    score = 0
    font = pygame.font.SysFont("Arial", 28, bold=True)
    game_active = True

    # Variables de suivi de l'état audio et du niveau
    current_bg_music = None
    previous_level = 1
    was_game_active = True

    while True:
        keys = pygame.key.get_pressed()

        # Capture et traitement de tous les événements système
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    sound_space.play()

                # Réinitialisation et relance de la partie après un Game Over
                if event.key in [pygame.K_SPACE, pygame.K_UP, pygame.K_DOWN] and not game_active:
                    game_active = True
                    was_game_active = True
                    pipes.clear()
                    plane = Plane()
                    score = 0
                    previous_level = 1

            # Injection d'un nouvel obstacle à intervalle régulier si la partie est en cours
            if event.type == SPAWNPIPE and game_active:
                pipes.append(Pipe())

        # Calcul du niveau actuel (Changement tous les 15 points, max Niveau 6)
        current_level = min(6, int(score // 15) + 1)
        # Augmentation linéaire de la vitesse du défilement selon le niveau actuel
        current_pipe_speed = 4 + (current_level - 1) * 1.5

        # --- GESTION DU CHANGEMENT DE NIVEAU & POP-UP TRIVIA ---
        if game_active and current_level > previous_level:
            sound_win.play()

            # Mettre à jour l'affichage actuel du jeu juste avant de lancer le pop-up
            screen.blit(bg_images[current_level], (0, 0))
            plane.draw()
            for pipe in pipes:
                pipe.draw()
            score_surface = font.render(f"Score: {int(score)}", True, (255, 255, 255))
            level_surface = font.render(f"Level: {current_level}/6", True,
                                        (255, 215, 0) if current_level == 6 else (200, 255, 200))
            screen.blit(score_surface, (20, 20))
            screen.blit(level_surface, (20, 60))

            # Lancer le pop-up s'il y a un fait à raconter pour ce niveau
            if current_level in TRIVIA_MESSAGES:
                show_popup(TRIVIA_MESSAGES[current_level])

            previous_level = current_level
            # Nettoyer les événements accumulés pendant la pause pour éviter des sauts brusques
            pygame.event.clear()

        # --- Contrôle de la boucle de musique de fond ---
        if game_active:
            # Sélection de la musique de fond adaptée au bloc de niveaux actuel
            target_track = "level.ogg" if current_level <= 3 else "level1.ogg"
            target_music_path = os.path.join(ASSET_DIR, target_track)

            # Changement de musique uniquement si la piste ciblée est différente de la piste en cours
            if current_bg_music != target_music_path:
                try:
                    pygame.mixer.music.load(target_music_path)
                    pygame.mixer.music.play(-1)  # Argument -1 pour jouer en boucle infinie
                    current_bg_music = target_music_path
                except Exception as e:
                    print(f"Impossible de lire la musique {target_music_path}: {e}")

        # Rendu du fond d'écran dynamique du niveau actuel
        screen.blit(bg_images[current_level], (0, 0))

        if game_active:
            # Actualisation de la position et affichage de l'avion du joueur
            plane.update(keys)
            plane.draw()

            # Gestion collective des obstacles à l'écran
            for pipe in pipes:
                pipe.update(current_pipe_speed)
                pipe.draw()

                # Détection des collisions entre l'avion et l'un des deux tubes (haut ou bas)
                if plane.rect.colliderect(pipe.bottom_rect) or plane.rect.colliderect(pipe.top_rect):
                    game_active = False

            # Détection des sorties de l'écran (plafond et sol) provoquant un Game Over
            if plane.rect.top <= 0 or plane.rect.bottom >= SCREEN_HEIGHT:
                game_active = False

            # Nettoyage de la mémoire : suppression des obstacles sortis complètement à gauche de l'écran
            pipes = [p for p in pipes if p.pos_x > -100]
            # Incrémentation progressive du score à chaque frame
            score += 0.02

            # Affichage des informations de jeu en haut à gauche
            score_surface = font.render(f"Score: {int(score)}", True, (255, 255, 255))
            level_surface = font.render(f"Level: {current_level}/6", True,
                                        (255, 215, 0) if current_level == 6 else (200, 255, 200))

            screen.blit(score_surface, (20, 20))
            screen.blit(level_surface, (20, 60))
        else:
            # Menu textuel affiché lors de l'état Game Over
            msg_line1 = font.render("GAME OVER", True, (255, 60, 60))
            msg_line2 = font.render("Pressez une touche directionnelle ou Espace pour rejouer", True, (255, 255, 255))

            screen.blit(msg_line1, (SCREEN_WIDTH // 2 - msg_line1.get_width() // 2, SCREEN_HEIGHT // 2 - 40))
            screen.blit(msg_line2, (SCREEN_WIDTH // 2 - msg_line2.get_width() // 2, SCREEN_HEIGHT // 2 + 10))

        # --- Déclenchement du son de fin de partie (Game Over) ---
        if not game_active and was_game_active:
            sound_lose.play()
            pygame.mixer.music.stop()  # Arrêt immédiat de la musique d'ambiance
            current_bg_music = None

        was_game_active = game_active

        pygame.display.update()  # Rafraîchissement complet de l'écran
        clock.tick(60)  # Limitation stricte à 60 images par seconde (FPS)


if __name__ == "__main__":
    main()