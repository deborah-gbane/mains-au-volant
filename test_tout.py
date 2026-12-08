"""Auto-vérifications sans webcam ni fenêtre : .venv/bin/python test_tout.py"""
import numpy as np

from gestes import CLASSES, FENETRE, GestureNet, caracteristiques, par_regles
from physique import Voiture, pas
from piste import CompteTours, Piste
from vision import calculer_commandes, repartir


def main_synthetique(tendus=(False,) * 4, pouce=None, inclinaison=0.0, x0=0.5):
    """Main droite, paume face caméra, y vers le bas. pouce : None, 'haut', 'bas', 'cote'."""
    p = np.zeros((21, 3), np.float32)
    p[0] = (x0, 0.8, 0)
    bases = [0.44, 0.48, 0.52, 0.56]
    for k, (bx, t) in enumerate(zip(bases, tendus)):
        mcp, pip_, dip, bout = 5 + 4 * k, 6 + 4 * k, 7 + 4 * k, 8 + 4 * k
        dx = bx - 0.5
        p[mcp] = (x0 + dx, 0.6, 0)
        p[pip_] = (x0 + dx, 0.5, 0)
        p[dip] = (x0 + dx, 0.42 if t else 0.55, 0)
        p[bout] = (x0 + dx, 0.35 if t else 0.66, 0)  # replié : le bout revient vers la paume
    p[1], p[2] = (x0 - 0.06, 0.75, 0), (x0 - 0.1, 0.7, 0)
    if pouce == "haut":
        p[3], p[4] = (x0 - 0.13, 0.58, 0), (x0 - 0.16, 0.42, 0)
    elif pouce == "bas":
        p[3], p[4] = (x0 - 0.13, 0.82, 0), (x0 - 0.16, 0.95, 0)
    elif pouce == "cote":
        p[3], p[4] = (x0 - 0.16, 0.68, 0), (x0 - 0.24, 0.68, 0)
    else:
        p[3], p[4] = (x0 - 0.08, 0.66, 0), (x0 - 0.04, 0.63, 0)
    if inclinaison:  # rotation autour du poignet
        c, s = np.cos(inclinaison), np.sin(inclinaison)
        d = p[:, :2] - p[0, :2]
        p[:, :2] = p[0, :2] + d @ np.array([[c, s], [-s, c]], np.float32)
    return p


# ---------- Gestes par règles ----------
assert par_regles(main_synthetique()) == "poing"
assert par_regles(main_synthetique((True,) * 4, "cote")) == "ouverte"
assert par_regles(main_synthetique((True, True, False, False))) == "deux"
assert par_regles(main_synthetique((True, True, True, False))) == "trois"
assert par_regles(main_synthetique(pouce="haut")) == "pouce_haut"
assert par_regles(main_synthetique(pouce="bas")) == "pouce_bas"

# Normalisation : même geste à une autre place / taille -> mêmes caractéristiques
a = main_synthetique()
b = a.copy(); b[:, :2] = (b[:, :2] - b[0, :2]) * 2 + 0.2
assert np.allclose(caracteristiques(a, False), caracteristiques(b, False), atol=1e-5)
assert caracteristiques(a, True)[0::3][8] == -caracteristiques(a, False)[0::3][8]  # miroir main gauche

# ---------- Commandes ----------
g, d = main_synthetique(x0=0.3), main_synthetique(x0=0.7)
d[:, 1] += 0.15  # main droite plus basse = on tourne à droite
c = calculer_commandes([(g, True), (d, False)], ["poing", "poing"])
assert c.volant > 0.3 and c.gaz == 1.0 and c.frein == 0
c = calculer_commandes([(g, True), (d, False)], ["poing", "aucun"])
assert c.gaz == 0.5
c = calculer_commandes([(g, True), (d, False)], ["ouverte", "ouverte"])
assert c.frein == 1.0 and c.gaz == 0
assert calculer_commandes([(g, True), (d, False)], ["pouce_bas", "pouce_bas"]).rapport == "R"
assert calculer_commandes([(main_synthetique(inclinaison=0.5), False)], ["poing"]).volant > 0.3  # une main penchée à droite
assert calculer_commandes([], []).gaz == 0

# 2 joueurs : moitié gauche de l'image = J1, droite = J2
m2, m3 = (main_synthetique(x0=0.3), True), (main_synthetique(x0=0.8), False)
m1 = (main_synthetique(x0=0.15), True)
j1, j2 = repartir([m1, m2, m3], 2)
assert len(j1) == 2 and len(j2) == 1
assert repartir([m1, m3], 1) == [[m1, m3]]

# ---------- Physique ----------
v = Voiture()
for _ in range(120):
    pas(v, 0, 1, 0, False, False, True, 1 / 60)
assert v.z > 5 and v.v_long > 15, "accélère tout droit"
vit = v.v_long
for _ in range(60):
    pas(v, 0, 0, 1, False, False, True, 1 / 60)
assert v.v_long < vit / 2, "freine"
v = Voiture(vz=25)
for _ in range(60):
    pas(v, 1, 0.5, 0, False, False, True, 1 / 60)
assert v.cap > 0.3 and v.x > 0, "tourne à droite"
glisse = []
for fm in (False, True):
    v = Voiture(vz=25)
    for _ in range(30):
        pas(v, 1, 0.5, 0, fm, False, True, 1 / 60)
    glisse.append(abs(v.v_lat))
assert glisse[1] > glisse[0] * 2, f"le frein à main fait dériver {glisse}"
v = Voiture(rapport="R")
for _ in range(60):
    pas(v, 0, 1, 0, False, False, True, 1 / 60)
assert v.v_long < -3, "marche arrière"
v = Voiture()
for _ in range(600):
    pas(v, 0, 1, 0, False, False, False, 1 / 60)
assert v.v_long <= 18.01, "limité hors piste"

# ---------- Piste ----------
piste = Piste()
assert np.linalg.norm(piste.points[0] - piste.points[-1]) < 15, "circuit fermé"
assert piste.plus_proche(*piste.points[100])[0] == 100
t = CompteTours(piste.n)
assert not any(t.maj(i) for i in range(0, piste.n))
assert t.maj(0) and t.tours == 1, "un tour complet compte"
t2 = CompteTours(piste.n)
t2.maj(piste.n - 1)
assert not t2.maj(0), "reculer sur la ligne ne compte pas"

# ---------- Modèle ----------
import torch
net = GestureNet(len(CLASSES))
assert net(torch.zeros(4, FENETRE, 63)).shape == (4, len(CLASSES))

print("tout est ok")
