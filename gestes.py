"""Gestes de la main : points MediaPipe -> vecteur normalisé -> classe.

Deux classifieurs avec la même interface :
- par règles (marche sans entraînement),
- GestureNet (1D CNN + GRU) entraîné sur tes propres enregistrements (entrainer.py).
"""
from collections import Counter, deque
from pathlib import Path
import math

import numpy as np

CLASSES = ["aucun", "poing", "ouverte", "pouce_haut", "pouce_bas", "deux", "trois"]
FENETRE = 12  # images par séquence pour le modèle
FICHIER_MODELE = Path(__file__).with_name("modele_gestes.pt")

DOIGTS = [(8, 6), (12, 10), (16, 14), (20, 18)]  # (bout, articulation) index, majeur, annulaire, auriculaire


def caracteristiques(points: np.ndarray, main_gauche: bool) -> np.ndarray:
    """(21, 3) en coordonnées image -> (63,) : poignet à l'origine, taille 1, main gauche en miroir."""
    p = points - points[0]
    echelle = np.linalg.norm(p[9, :2]) or 1.0
    p = p / echelle
    if main_gauche:
        p[:, 0] *= -1  # un seul modèle pour les deux mains
    return p.astype(np.float32).ravel()


def par_regles(points: np.ndarray) -> str:
    """Classe une main sur une image, d'après les doigts tendus. points : (21, 3), y vers le bas."""
    d = lambda a, b: float(np.linalg.norm(points[a, :2] - points[b, :2]))
    echelle = d(0, 9) or 1e-6
    tendus = [d(bout, 0) > d(art, 0) * 1.1 for bout, art in DOIGTS]
    pouce = d(4, 5) > 0.75 * echelle and d(4, 0) > d(3, 0)
    n = sum(tendus)

    if n == 0 and pouce:
        dy = (points[4, 1] - points[2, 1]) / echelle  # < 0 : le pouce monte
        if dy < -0.5:
            return "pouce_haut"
        if dy > 0.5:
            return "pouce_bas"
        return "aucun"
    if n == 0:
        return "poing"
    if n == 4:
        return "ouverte"
    if tendus[:3] == [True, True, True] and not tendus[3]:
        return "trois"
    if tendus[:2] == [True, True] and not any(tendus[2:]):
        return "deux"
    return "aucun"


class Classifieur:
    """Une file d'images par main (gauche/droite à l'écran) ; vote sur les 5 dernières prédictions."""

    def __init__(self):
        self.modele = None
        if FICHIER_MODELE.exists():
            import torch
            sauvegarde = torch.load(FICHIER_MODELE, map_location="cpu")
            self.modele = GestureNet(len(sauvegarde["classes"]))
            self.modele.load_state_dict(sauvegarde["poids"])
            self.modele.eval()
            self.classes = sauvegarde["classes"]
        self.files = {}
        self.votes = {}

    @property
    def source(self):
        return "modèle CNN+GRU" if self.modele else "règles"

    def reinitialiser(self):
        self.files.clear()
        self.votes.clear()

    def predire(self, emplacement: int, points: np.ndarray, main_gauche: bool) -> str:
        file = self.files.setdefault(emplacement, deque(maxlen=FENETRE))
        file.append(caracteristiques(points, main_gauche))
        if self.modele is not None and len(file) == FENETRE:
            import torch
            with torch.no_grad():
                x = torch.from_numpy(np.stack(file))[None]
                brut = self.classes[int(self.modele(x).argmax(1))]
        else:
            brut = par_regles(points)
        votes = self.votes.setdefault(emplacement, deque(maxlen=5))
        votes.append(brut)
        return Counter(votes).most_common(1)[0][0]


def GestureNet(n_classes: int, entree: int = 63, cache: int = 64):
    """1D CNN (motifs locaux dans le temps) + GRU (mémoire de la séquence). Entrée (B, T, 63)."""
    import torch.nn as nn

    class _Net(nn.Module):
        def __init__(self):
            super().__init__()
            self.conv = nn.Sequential(
                nn.Conv1d(entree, cache, 3, padding=1), nn.ReLU(),
                nn.Conv1d(cache, cache, 3, padding=1), nn.ReLU(),
            )
            self.gru = nn.GRU(cache, cache, batch_first=True)
            self.sortie = nn.Linear(cache, n_classes)

        def forward(self, x):
            h = self.conv(x.transpose(1, 2)).transpose(1, 2)
            _, dernier = self.gru(h)
            return self.sortie(dernier[-1])

    return _Net()


def angle_deg(dx: float, dy: float) -> float:
    return math.degrees(math.atan2(dy, dx))
