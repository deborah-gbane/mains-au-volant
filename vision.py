"""Webcam + MediaPipe dans un fil à part : le jeu lit juste `vision.commandes`."""
from dataclasses import dataclass, field
from pathlib import Path
import math
import subprocess
import threading
import time

import cv2
import numpy as np

from gestes import Classifieur

URL_MODELE_MAIN = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/latest/hand_landmarker.task"
FICHIER_MAIN = Path(__file__).with_name("hand_landmarker.task")
LIAISONS = [(0, 1), (1, 2), (2, 3), (3, 4), (0, 5), (5, 6), (6, 7), (7, 8), (5, 9), (9, 10), (10, 11), (11, 12),
            (9, 13), (13, 14), (14, 15), (15, 16), (13, 17), (17, 18), (18, 19), (19, 20), (0, 17)]

ANGLE_MAX_VOLANT = 45.0  # degrés d'inclinaison des mains pour braquer à fond
LISSAGE = 0.35  # part de la nouvelle mesure à chaque image (plus bas = plus doux, plus lent)


@dataclass
class Commandes:
    volant: float = 0.0  # -1 gauche … +1 droite
    gaz: float = 0.0  # 0 … 1
    frein: float = 0.0  # 0 … 1
    frein_main: bool = False
    nitro: bool = False
    rapport: str | None = None  # "D" ou "R" quand le geste est vu, sinon None
    mains: int = 0
    gestes: list = field(default_factory=list)


def charger_detecteur(nb_mains=2):
    import mediapipe as mp
    if not FICHIER_MAIN.exists():
        print("Téléchargement du modèle de main MediaPipe…")
        # curl plutôt qu'urllib : le Python de python.org sur Mac n'a pas les certificats SSL.
        partiel = FICHIER_MAIN.with_suffix(".part")
        subprocess.run(["curl", "-fsSL", "-o", str(partiel), URL_MODELE_MAIN], check=True)
        partiel.rename(FICHIER_MAIN)
    options = mp.tasks.vision.HandLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=str(FICHIER_MAIN)),
        running_mode=mp.tasks.vision.RunningMode.VIDEO,
        num_hands=nb_mains,
        min_hand_detection_confidence=0.6,
        min_tracking_confidence=0.5,
    )
    return mp, mp.tasks.vision.HandLandmarker.create_from_options(options)


def detecter(mp, detecteur, image_bgr, horodatage_ms):
    """Renvoie [(points (21,3) en pixels normalisés, est_main_gauche)], triées de gauche à droite à l'écran."""
    rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
    res = detecteur.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), horodatage_ms)
    mains = []
    for pts, cote in zip(res.hand_landmarks, res.handedness):
        p = np.array([[l.x, l.y, l.z] for l in pts], dtype=np.float32)
        # L'image est déjà en miroir (selfie) : l'étiquette MediaPipe correspond à la vraie main.
        mains.append((p, cote[0].category_name == "Left"))
    return sorted(mains, key=lambda m: m[0][0, 0])


def repartir(mains, joueurs):
    """1 joueur : toutes les mains. 2 joueurs : moitié gauche de l'image = joueur 1, moitié droite = joueur 2."""
    if joueurs == 1:
        return [mains]
    # shortcut: une main qui passe la ligne du milieu change de joueur ; suffisant si chacun reste de son côté.
    return [[m for m in mains if m[0][0, 0] < 0.5], [m for m in mains if m[0][0, 0] >= 0.5]]


def calculer_commandes(mains, gestes) -> Commandes:
    """Gestes + positions -> commandes brutes (non lissées)."""
    c = Commandes(mains=len(mains), gestes=gestes)
    if not mains:
        return c
    if len(mains) == 2:
        # Volant : angle de la ligne entre les deux poignets.
        (g, _), (d, _) = mains
        angle = math.degrees(math.atan2(d[0, 1] - g[0, 1], d[0, 0] - g[0, 0]))
    else:
        # Une main : on l'incline (poignet -> base du majeur).
        p = mains[0][0]
        angle = math.degrees(math.atan2(p[9, 0] - p[0, 0], p[0, 1] - p[9, 1]))
    c.volant = max(-1.0, min(1.0, angle / ANGLE_MAX_VOLANT))

    n = len(mains)
    c.gaz = gestes.count("poing") / n if "ouverte" not in gestes else 0.0
    c.frein = gestes.count("ouverte") / n
    c.frein_main = "deux" in gestes
    c.nitro = "trois" in gestes
    if all(g == "pouce_haut" for g in gestes):
        c.rapport = "D"
    elif all(g == "pouce_bas" for g in gestes):
        c.rapport = "R"
    return c


class Vision(threading.Thread):
    def __init__(self, camera=0, joueurs=1):
        super().__init__(daemon=True)
        self.camera = camera
        self.joueurs = joueurs
        self.verrou = threading.Lock()
        self.commandes = [Commandes() for _ in range(joueurs)]  # une entrée par joueur
        self.image = None  # petite image RGB annotée, pour l'incrustation dans le jeu
        self.fps = 0.0
        self.ms = 0.0
        self.erreur = None
        self.actif = True
        self.classifieurs = [Classifieur() for _ in range(joueurs)]

    def run(self):
        try:
            mp, detecteur = charger_detecteur(2 * self.joueurs)
        except Exception as e:  # pas de réseau, mediapipe absent…
            self.erreur = f"MediaPipe : {e}"
            return
        cam = cv2.VideoCapture(self.camera)
        if not cam.isOpened():
            self.erreur = "Webcam introuvable (autorise l'accès caméra au Terminal)"
            return
        cam.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cam.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        lisses = [Commandes() for _ in range(self.joueurs)]
        nb_avant, t0 = [0] * self.joueurs, time.time()
        while self.actif:
            ok, image = cam.read()
            if not ok:
                continue
            debut = time.perf_counter()
            image = cv2.flip(image, 1)
            mains = detecter(mp, detecteur, image, int(time.time() * 1000))
            toutes_mains, tous_gestes = [], []
            for j, groupe in enumerate(repartir(mains, self.joueurs)):
                if len(groupe) != nb_avant[j]:  # les mains de ce joueur ont changé : on repart de zéro
                    self.classifieurs[j].reinitialiser()
                    nb_avant[j] = len(groupe)
                gestes = [self.classifieurs[j].predire(i, p, g) for i, (p, g) in enumerate(groupe)]
                brut = calculer_commandes(groupe, gestes)
                # Lissage exponentiel : le suivi tremble, la voiture ne doit pas trembler.
                l = lisses[j]
                brut.volant = l.volant + LISSAGE * (brut.volant - l.volant) if groupe else 0.0
                brut.gaz = l.gaz + 0.5 * (brut.gaz - l.gaz)
                brut.frein = l.frein + 0.5 * (brut.frein - l.frein)
                lisses[j] = brut
                toutes_mains += groupe
                tous_gestes += gestes
            self.ms = (time.perf_counter() - debut) * 1000
            dessiner(image, toutes_mains, tous_gestes, self.joueurs)
            petite = cv2.cvtColor(cv2.resize(image, (320, 240)), cv2.COLOR_BGR2RGB)
            with self.verrou:
                self.commandes, self.image = list(lisses), petite
            dt = time.time() - t0
            t0 = time.time()
            self.fps = 0.9 * self.fps + 0.1 * (1 / dt if dt else 0)
        cam.release()


def dessiner(image, mains, gestes, joueurs=1):
    h, w = image.shape[:2]
    if joueurs == 2:
        cv2.line(image, (w // 2, 0), (w // 2, h), (255, 255, 255), 2)
        cv2.putText(image, "J1", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (60, 80, 255), 3)
        cv2.putText(image, "J2", (w - 60, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 160, 40), 3)
    for (p, _), geste in zip(mains, gestes):
        xy = [(int(x * w), int(y * h)) for x, y, _ in p]
        for a, b in LIAISONS:
            cv2.line(image, xy[a], xy[b], (80, 220, 120), 2)
        for pt in xy:
            cv2.circle(image, pt, 3, (255, 255, 255), -1)
        cv2.putText(image, geste, (xy[0][0] - 30, xy[0][1] + 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 200, 255), 2)
    if len(mains) == 2 and joueurs == 1:
        cv2.line(image, xy_poignet(mains[0][0], w, h), xy_poignet(mains[1][0], w, h), (0, 165, 255), 3)


def xy_poignet(p, w, h):
    return int(p[0, 0] * w), int(p[0, 1] * h)
