"""Mains au Volant : course 3D pilotée avec les mains devant la webcam.

Lancer : .venv/bin/python jeu.py            1 joueur (mains + clavier)
         .venv/bin/python jeu.py --deux     2 joueurs en écran partagé, une seule webcam
         .venv/bin/python jeu.py --clavier  sans webcam (combinable avec --deux)
"""
import math
import os
import random
import sys
import time

import numpy as np
from panda3d.core import Filename, Texture as PandaTexture
from ursina import (Entity, Mesh, Text, Ursina, Vec3, application, camera, color, held_keys, lerp, window)

from physique import Voiture, pas
from piste import DEMI_LARGEUR, CompteTours, Piste
from vision import Commandes, Vision

DEUX = "--deux" in sys.argv
AIDE = """COMMANDES – MAINS
VOLANT    2 mains = volant, 1 main = inclinaison
GAZ       poing (2 poings = plein, 1 = moitié)
FREIN     mains ouvertes      ROUE LIBRE pas de main
MARCHE AV 2 pouces en haut   ARRIÈRE 2 pouces en bas
FREIN À MAIN 2 doigts        NITRO 3 doigts
""" + ("""2 JOUEURS : J1 à gauche de la caméra, J2 à droite
CLAVIER J1  ZQSD, espace, maj gauche, G rapport
CLAVIER J2  flèches, entrée, maj droite, retour arrière
""" if DEUX else """CLAVIER   flèches/ZQSD, espace, maj, G rapport
""") + "C caméra  K vision/clavier  P incrustation  R replacer  H aide  Échap quitter"

app = Ursina(title="Mains au Volant", size=(1280, 720), borderless=False, development_mode=False)
window.update_aspect_ratio()  # Ursina 7 sur macOS : sinon la caméra d'interface reste 1×1 et tout le HUD sort de l'écran
window.color = color.hex("#87CEEB")
# Pas de Sky() : son shader GLSL 130 ne compile pas avec l'OpenGL 2.1 de macOS. Le fond fait le ciel.
random.seed(4)

# ---------- Décor ----------
piste = Piste()
P, N, W = piste.points, piste.normales, DEMI_LARGEUR
centre = P.mean(axis=0)
Entity(model="plane", scale=(900, 1, 900), position=(centre[0], 0, centre[1]), color=color.hex("#3f7f3a"))


def bande(interieur, exterieur, y, couleur_de, pas_i=1, longueur=1):
    """Bandes de quads le long de la piste, entre deux décalages latéraux."""
    sommets, couleurs = [], []
    for i in range(0, piste.n, pas_i):
        j = (i + longueur) % piste.n
        a, b = P[i], P[j]
        na, nb = N[i], N[j]
        coins = [a + na * interieur, a + na * exterieur, b + nb * exterieur, b + nb * interieur]
        quad = [Vec3(c[0], y, c[1]) for c in coins]
        sommets += [quad[0], quad[1], quad[2], quad[0], quad[2], quad[3]]
        couleurs += [couleur_de(i)] * 6
    return Entity(model=Mesh(vertices=sommets, colors=couleurs, mode="triangle"), double_sided=True)


bande(-W, W, 0.02, lambda i: color.hex("#3b3b40"))  # asphalte
rouge_blanc = lambda i: color.hex("#d6332b") if (i // 4) % 2 else color.white
bande(W, W + 1.6, 0.03, rouge_blanc)  # vibreurs
bande(-W - 1.6, -W, 0.03, rouge_blanc)
bande(-0.15, 0.15, 0.04, lambda i: color.white, pas_i=8, longueur=4)  # pointillés
bande(-W, W, 0.05, lambda i: color.white, pas_i=piste.n, longueur=1)  # ligne de départ

for _ in range(90):
    while True:
        x, z = centre + np.random.uniform(-260, 260, 2)
        if piste.plus_proche(x, z)[1] > W + 8:
            break
    h = random.uniform(3, 6)
    Entity(model="cube", position=(x, h / 2, z), scale=(0.6, h, 0.6), color=color.hex("#6b4a2f"))
    Entity(model="sphere", position=(x, h + 1.2, z), scale=random.uniform(3, 5), color=color.hex(random.choice(["#2f6b2a", "#3c8a34", "#2a5e2a"])))

# ---------- Vision ----------
vision = None if "--clavier" in sys.argv else Vision(joueurs=2 if DEUX else 1)
if vision:
    vision.start()
mode_vision = vision is not None

# ---------- Caméras : une par moitié d'écran en mode 2 joueurs ----------
ui = dict(parent=camera.ui)
A = window.aspect_ratio
camera.fov = 75
if DEUX:
    camera.display_region.setDimensions(0, 0.5, 0, 1)
    camera.perspective_lens.set_aspect_ratio(A / 2)
    support_cam2 = Entity()  # entité Ursina : on la déplace en coordonnées Ursina, la caméra Panda suit
    cam2 = app.makeCamera(app.win, displayRegion=(0.5, 1, 0, 1), lens=camera.perspective_lens.make_copy(),
                          clearColor=window.color, clearDepth=1)
    cam2.reparentTo(support_cam2)
    Entity(**ui, model="quad", scale=(0.006, 1), color=color.black)  # séparation
cameras = [camera] + ([support_cam2] if DEUX else [])


def fmt(t):
    return "--:--.--" if t is None else f"{int(t // 60)}:{t % 60:05.2f}"


class Joueur:
    def __init__(self, num, couleur, decalage, gauche, largeur, touches):
        self.num, self.touches = num, touches
        self.v = Voiture(x=P[0][0] + N[0][0] * decalage, z=P[0][1] + N[0][1] * decalage, cap=piste.cap_depart())
        self.tours = CompteTours(piste.n)
        self.indice = 0
        self.score = self.combo = 0.0
        self.debut_tour, self.meilleur, self.dernier = time.time(), None, None
        self.cam = cameras[num]

        self.modele = Entity()
        Entity(parent=self.modele, model="cube", scale=(2, 0.7, 4.2), y=0.6, color=color.hex(couleur))
        Entity(parent=self.modele, model="cube", scale=(1.7, 0.6, 2), position=(0, 1.2, -0.4), color=color.hex("#1d2333"))
        for rx in (-1, 1):
            for rz in (-1.4, 1.4):
                Entity(parent=self.modele, model="cube", scale=(0.4, 0.7, 0.9), position=(rx, 0.35, rz), color=color.black)

        # Interface dans sa moitié d'écran [gauche, gauche + largeur].
        g, mil, d = gauche + 0.02, gauche + largeur / 2, gauche + largeur - 0.02
        prefixe = f"J{num + 1}  " if DEUX else ""
        self.t_tour = Text(**ui, position=(g, 0.48), origin=(-0.5, 0.5), scale=1.1)
        self.t_score = Text(**ui, position=(mil, 0.48), origin=(0, 0.5), scale=1.4, color=color.hex("#ffd84a"))
        self.t_alerte = Text(**ui, position=(mil, 0.15), origin=(0, 0), scale=1.6 if DEUX else 2, color=color.hex("#ff3b3b"))
        self.t_vitesse = Text(**ui, position=(d, -0.36), origin=(0.5, 0), scale=2.2 if DEUX else 2.6)
        self.t_rapport = Text(**ui, position=(d - (0.3 if DEUX else 0.38), -0.36), origin=(0.5, 0), scale=2.2, color=color.hex("#ffb000"))
        self.t_place = Text(**ui, position=(d, 0.48), origin=(0.5, 0.5), scale=1.6, color=color.hex(couleur)) if DEUX else None
        self.prefixe = prefixe
        self.b_volant, self.b_gaz, self.b_frein = (self._barre(g, y, t, e) for y, t, e in
                                                   ((-0.4, "#ffa500", "VOLANT"), (-0.43, "#2ecc71", "GAZ"), (-0.46, "#e74c3c", "FREIN")))
        self.b_nitro = Entity(**ui, model="quad", origin=(0.5, 0), position=(d, -0.45), scale=(0, 0.02), color=color.hex("#3fa9f5"))

    @staticmethod
    def _barre(g, y, teinte, etiquette):
        Entity(**ui, model="quad", origin=(-0.5, 0), position=(g, y), scale=(0.3, 0.022), color=color.hex("#000000"))
        Text(etiquette, **ui, position=(g + 0.31, y), origin=(-0.5, 0), scale=0.7)
        return Entity(**ui, model="quad", origin=(-0.5, 0), position=(g, y), scale=(0, 0.022), color=color.hex(teinte))

    def clavier(self) -> Commandes:
        k = self.touches
        appui = lambda noms: any(held_keys[n] for n in noms)
        return Commandes(volant=appui(k["droite"]) - appui(k["gauche"]), gaz=float(appui(k["gaz"])),
                         frein=float(appui(k["frein"])), frein_main=appui(k["frein_main"]), nitro=appui(k["nitro"]))

    @property
    def progression(self):
        return self.tours.tours * piste.n + self.indice

    def replacer(self):
        i, _ = piste.plus_proche(self.v.x, self.v.z)
        self.v.x, self.v.z = P[i]
        dx, dz = P[(i + 1) % piste.n] - P[i]
        self.v.cap, self.v.vx, self.v.vz = math.atan2(dx, dz), 0.0, 0.0

    def changer_rapport(self):
        if abs(self.v.v_long) < 4:  # on ne passe la marche arrière qu'à l'arrêt
            self.v.rapport = "R" if self.v.rapport == "D" else "D"

    def maj(self, cv: Commandes, dt):
        v, cl = self.v, self.clavier()
        # Le clavier reste utilisable en même temps que les mains.
        c = Commandes(volant=cl.volant or cv.volant, gaz=max(cl.gaz, cv.gaz), frein=max(cl.frein, cv.frein),
                      frein_main=cl.frein_main or cv.frein_main, nitro=cl.nitro or cv.nitro)
        if cv.rapport and abs(v.v_long) < 4:
            v.rapport = cv.rapport

        i, dist = piste.plus_proche(v.x, v.z)
        sur_piste = dist < W + 1.6
        pas(v, c.volant, c.gaz, c.frein, c.frein_main, c.nitro, sur_piste, dt)
        self.indice = i

        # Score de dérive : la glisse latérale à bonne vitesse rapporte, sortir de la piste fait tout perdre.
        if not sur_piste and self.combo > 0:
            self.combo = 0.0
            self.t_alerte.text = "DÉRIVE PERDUE – hors piste"
        elif abs(v.v_lat) > 2.5 and v.vitesse > 8:
            self.combo += abs(v.v_lat) * dt * 25
            self.t_alerte.text = f"DÉRIVE +{int(self.combo)}"
        else:
            self.score += self.combo
            self.combo = 0.0
            self.t_alerte.text = "" if sur_piste else "HORS PISTE"

        if self.tours.maj(i):
            t = time.time() - self.debut_tour
            self.dernier, self.debut_tour = t, time.time()
            self.meilleur = t if self.meilleur is None else min(t, self.meilleur)

        self.modele.position = (v.x, 0, v.z)
        self.modele.rotation_y = math.degrees(v.cap)
        ax, az = v.avant
        if mode_camera == "poursuite":
            self.cam.position = lerp(self.cam.position, Vec3(v.x - ax * 13, 5.5, v.z - az * 13), min(1, dt * 5))
            self.cam.look_at(Vec3(v.x + ax * 4, 1.2, v.z + az * 4), up=Vec3(0, 1, 0))  # sinon le roulis s’accumule
        else:
            self.cam.position = Vec3(v.x + ax * 0.2, 1.6, v.z + az * 0.2)
            self.cam.rotation = Vec3(4, math.degrees(v.cap), 0)

        self.t_tour.text = (f"{self.prefixe}TOUR {self.tours.tours + 1}  {fmt(time.time() - self.debut_tour)}\n"
                            f"DERNIER {fmt(self.dernier)}   MEILLEUR {fmt(self.meilleur)}")
        self.t_score.text = f"SCORE {int(self.score + self.combo):,}".replace(",", " ")
        self.t_vitesse.text = f"{abs(v.v_long) * 3.6:3.0f} km/h"
        self.t_rapport.text = v.rapport
        self.b_volant.scale_x = abs(c.volant) * 0.3
        self.b_gaz.scale_x, self.b_frein.scale_x = c.gaz * 0.3, c.frein * 0.3
        self.b_nitro.scale_x = v.nitro / 4 * 0.3


TOUCHES_SOLO = dict(gauche=["q", "a", "left arrow"], droite=["d", "right arrow"], gaz=["z", "w", "up arrow"],
                    frein=["s", "down arrow"], frein_main=["space"], nitro=["shift"])
TOUCHES_J1 = dict(gauche=["q", "a"], droite=["d"], gaz=["z", "w"], frein=["s"], frein_main=["space"], nitro=["left shift"])
TOUCHES_J2 = dict(gauche=["left arrow"], droite=["right arrow"], gaz=["up arrow"], frein=["down arrow"],
                  frein_main=["enter"], nitro=["right shift"])

if DEUX:
    joueurs = [Joueur(0, "#ff4a1c", -3.5, -A / 2, A / 2, TOUCHES_J1), Joueur(1, "#2f7dff", 3.5, 0, A / 2, TOUCHES_J2)]
else:
    joueurs = [Joueur(0, "#ff4a1c", 0, -A / 2, A, TOUCHES_SOLO)]
mode_camera = "poursuite"

# ---------- Interface commune ----------
x_aide = -A / 2 + 0.02
txt_aide = Text(AIDE, **ui, position=(x_aide, 0.36), origin=(-0.5, 0.5), scale=0.7, background=True)
txt_vision = Text(**ui, position=(x_aide, -0.3), origin=(-0.5, 0.5), scale=0.8, color=color.hex("#7dffa0"))

# Incrustation webcam (texture Panda3D mise à jour à chaque image) : en haut au centre à 2, à droite seul.
tex_cam = PandaTexture("webcam")
tex_cam.setup2dTexture(320, 240, PandaTexture.T_unsigned_byte, PandaTexture.F_rgb)
pip = Entity(**ui, model="quad", scale=(0.32, 0.24) if DEUX else (0.4, 0.3),
             position=(0, 0.3) if DEUX else (A / 2 - 0.22, 0.32))
pip.setTexture(tex_cam, 1)
pip.enabled = vision is not None


def update():
    dt = min(time.dt, 1 / 20)  # Ursina 7 range la durée de l'image dans time.dt
    commandes = [Commandes() for _ in joueurs]
    if mode_vision and vision:
        with vision.verrou:
            commandes = list(vision.commandes)
            image = vision.image
        if image is not None and pip.enabled:
            tex_cam.setRamImage(np.ascontiguousarray(np.flipud(image)[:, :, ::-1]).tobytes())  # Panda : BGR, bas en haut
    for j, cv in zip(joueurs, commandes):
        j.maj(cv, dt)

    if DEUX:  # classement : qui a parcouru le plus de circuit
        premier = max(joueurs, key=lambda j: j.progression)
        for j in joueurs:
            j.t_place.text = "1er" if j is premier else "2e"

    if vision is None:
        txt_vision.text = "MODE CLAVIER"
    elif vision.erreur:
        txt_vision.text = vision.erreur
    else:
        mains = " | ".join(f"J{k + 1} : {c.mains} {' '.join(c.gestes)}" if DEUX else f"mains : {c.mains}  {' '.join(c.gestes)}"
                           for k, c in enumerate(commandes))
        txt_vision.text = (f"{'VISION' if mode_vision else 'CLAVIER'} | {vision.classifieurs[0].source}\n"
                           f"{vision.fps:4.1f} img/s  {vision.ms:4.1f} ms  {mains}")


def input(touche):
    global mode_vision, mode_camera
    if touche == "escape":
        if vision:
            vision.actif = False
        application.quit()
    elif touche == "c":
        mode_camera = "cockpit" if mode_camera == "poursuite" else "poursuite"
    elif touche == "k" and vision:
        mode_vision = not mode_vision
    elif touche == "p" and vision:
        pip.enabled = not pip.enabled
    elif touche == "h":
        txt_aide.enabled = not txt_aide.enabled
    elif touche == "r":
        for j in joueurs:
            j.replacer()
    elif touche == "g":
        joueurs[0].changer_rapport()
    elif touche == "backspace" and DEUX:
        joueurs[1].changer_rapport()


if os.environ.get("CAPTURE"):  # vérification : CAPTURE=image.png .venv/bin/python jeu.py --clavier
    from ursina import invoke
    if os.environ.get("CAPTURE_GAZ"):  # fait rouler les voitures avant la capture
        for j in joueurs:
            j.clavier = lambda: Commandes(gaz=1.0, volant=0.3)
    invoke(lambda: (app.win.saveScreenshot(Filename.fromOsSpecific(os.environ["CAPTURE"])), application.quit()), delay=4)
app.run()
