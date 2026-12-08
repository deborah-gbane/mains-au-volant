"""Entraîne GestureNet (1D CNN + GRU) sur donnees/<geste>/*.npy et écrit modele_gestes.pt.

Lancer : .venv/bin/python entrainer.py
Le jeu utilise alors automatiquement le modèle à la place des règles (supprime modele_gestes.pt pour revenir aux règles).
"""
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn

from gestes import CLASSES, FICHIER_MODELE, GestureNet

DOSSIER = Path(__file__).with_name("donnees")


def charger():
    X, y = [], []
    for k, c in enumerate(CLASSES):
        for f in sorted((DOSSIER / c).glob("*.npy")):
            X.append(np.load(f))
            y.append(k)
    if not X:
        raise SystemExit("Aucune donnée : lance d'abord enregistrer.py")
    return torch.tensor(np.stack(X)), torch.tensor(y)


def augmenter(x):
    """Bruit + petite rotation dans le plan : le modèle supporte mieux les mains qui tremblent ou penchent."""
    a = (torch.rand(len(x), 1, 1) - 0.5) * 0.5  # ±0,25 rad
    pts = x.view(len(x), x.shape[1], 21, 3).clone()
    cx, cy = pts[..., 0].clone(), pts[..., 1].clone()
    pts[..., 0] = cx * torch.cos(a) - cy * torch.sin(a)
    pts[..., 1] = cx * torch.sin(a) + cy * torch.cos(a)
    return pts.view_as(x) + torch.randn_like(x) * 0.02


def entrainer(X, y, epoques=60, graine=0):
    torch.manual_seed(graine)
    ordre = torch.randperm(len(X))
    coupe = int(len(X) * 0.8)
    a, v = ordre[:coupe], ordre[coupe:]
    modele = GestureNet(len(CLASSES))
    opt = torch.optim.Adam(modele.parameters(), lr=2e-3)
    perte = nn.CrossEntropyLoss()
    for e in range(epoques):
        modele.train()
        for lot in a[torch.randperm(len(a))].split(32):
            opt.zero_grad()
            l = perte(modele(augmenter(X[lot])), y[lot])
            l.backward()
            opt.step()
        if (e + 1) % 10 == 0 and len(v):
            modele.eval()
            with torch.no_grad():
                precision = (modele(X[v]).argmax(1) == y[v]).float().mean().item()
            print(f"époque {e + 1:3d}  perte {l.item():.3f}  précision validation {precision:.1%}")
    return modele, v


def main():
    X, y = charger()
    print("séquences par geste :", {c: int((y == k).sum()) for k, c in enumerate(CLASSES)})
    modele, v = entrainer(X, y)
    modele.eval()
    with torch.no_grad():
        pred = modele(X[v]).argmax(1)
    print("\nMatrice de confusion (lignes = vrai geste)")
    print(" " * 11 + " ".join(f"{c[:6]:>6}" for c in CLASSES))
    for k, c in enumerate(CLASSES):
        ligne = [int(((y[v] == k) & (pred == j)).sum()) for j in range(len(CLASSES))]
        print(f"{c:>10} " + " ".join(f"{n:6d}" for n in ligne))
    torch.save({"poids": modele.state_dict(), "classes": CLASSES}, FICHIER_MODELE)
    print(f"\nModèle écrit : {FICHIER_MODELE.name}")


if __name__ == "__main__":
    main()
