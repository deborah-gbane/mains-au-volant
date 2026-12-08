"""Enregistre tes propres gestes pour entraîner le modèle.

Lancer : .venv/bin/python enregistrer.py
Touche 0-6 : choisit le geste et enregistre pendant 3 s (une séquence de 12 images par main, en continu).
Varie : distance, angle, éclairage, les deux mains. Vise au moins 60 séquences par geste.
Q : quitter.
"""
import time
from pathlib import Path

import cv2
import numpy as np

from gestes import CLASSES, FENETRE, caracteristiques
from vision import charger_detecteur, detecter, dessiner

DOSSIER = Path(__file__).with_name("donnees")


def compter():
    return {c: len(list((DOSSIER / c).glob("*.npy"))) for c in CLASSES}


def main():
    mp, detecteur = charger_detecteur()
    cam = cv2.VideoCapture(0)
    classe, fin = None, 0.0
    files = {}
    comptes = compter()
    while True:
        ok, image = cam.read()
        if not ok:
            continue
        image = cv2.flip(image, 1)
        mains = detecter(mp, detecteur, image, int(time.time() * 1000))
        if classe and time.time() < fin:
            for i, (p, gauche) in enumerate(mains):
                f = files.setdefault(i, [])
                f.append(caracteristiques(p, gauche))
                if len(f) == FENETRE:
                    (DOSSIER / classe).mkdir(parents=True, exist_ok=True)
                    np.save(DOSSIER / classe / f"{time.time_ns()}_{i}.npy", np.stack(f))
                    comptes[classe] += 1
                    files[i] = []
        elif classe:
            classe, files = None, {}

        dessiner(image, mains, ["" for _ in mains])
        etat = f"ENREGISTRE : {classe}" if classe else "Touche 0-6 pour enregistrer, Q pour quitter"
        cv2.putText(image, etat, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255) if classe else (255, 255, 255), 2)
        for k, c in enumerate(CLASSES):
            cv2.putText(image, f"{k} {c}: {comptes[c]}", (10, 60 + 24 * k), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
        cv2.imshow("Enregistrer des gestes", image)
        touche = cv2.waitKey(1) & 0xFF
        if touche in (ord("q"), 27):
            break
        if ord("0") <= touche < ord("0") + len(CLASSES):
            classe, fin, files = CLASSES[touche - ord("0")], time.time() + 3, {}
    cam.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
