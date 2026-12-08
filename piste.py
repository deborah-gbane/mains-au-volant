"""Circuit fermé : points de contrôle -> courbe lisse (Catmull-Rom) -> bords, vibreurs, tours."""
import numpy as np

DEMI_LARGEUR = 7.0
POINTS_CONTROLE = np.array([
    (0, 0), (0, 120), (30, 190), (100, 210), (150, 170), (140, 110), (190, 70),
    (260, 90), (300, 30), (270, -60), (190, -90), (120, -50), (60, -110), (10, -80),
], dtype=float)


def echantillonner(controle=POINTS_CONTROLE, par_segment=40):
    """Courbe fermée passant par tous les points. Renvoie (N, 2)."""
    n = len(controle)
    t = np.linspace(0, 1, par_segment, endpoint=False)[:, None]
    morceaux = []
    for i in range(n):
        p0, p1, p2, p3 = (controle[(i + k) % n] for k in (-1, 0, 1, 2))
        morceaux.append(0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t**2
                               + (-p0 + 3 * p1 - 3 * p2 + p3) * t**3))
    return np.vstack(morceaux)


def normales(points):
    """Vecteur unitaire vers la droite de la piste, en chaque point."""
    tangente = np.roll(points, -1, axis=0) - np.roll(points, 1, axis=0)
    tangente /= np.linalg.norm(tangente, axis=1, keepdims=True)
    return np.stack([tangente[:, 1], -tangente[:, 0]], axis=1)


class Piste:
    def __init__(self):
        self.points = echantillonner()
        self.normales = normales(self.points)
        self.n = len(self.points)

    def plus_proche(self, x, z):
        """(indice du point le plus proche, distance au centre de la piste)."""
        d = np.hypot(self.points[:, 0] - x, self.points[:, 1] - z)
        i = int(d.argmin())
        return i, float(d[i])

    def cap_depart(self):
        dx, dz = self.points[1] - self.points[0]
        return float(np.arctan2(dx, dz))


class CompteTours:
    """Un tour compte si on passe la ligne après être passé par les 4 quarts du circuit (pas de triche)."""

    def __init__(self, n):
        self.n = n
        self.quarts = set()
        self.tours = 0
        self.dernier = 0

    def maj(self, i) -> bool:
        self.quarts.add(i * 4 // self.n)
        franchi = self.dernier > self.n * 0.9 and i < self.n * 0.1
        self.dernier = i
        if franchi and len(self.quarts) == 4:
            self.tours += 1
            self.quarts = {0}
            return True
        return False
