"""Physique de dérive en vue de dessus (sans Ursina : testable seule).

La vitesse est séparée en longitudinale (avant) et latérale (glisse).
L'adhérence des pneus "mange" la glisse ; le frein à main la réduit → la voiture dérive.
Transfert de masse : freiner charge l'avant (tourne mieux), accélérer le déleste.
"""
from dataclasses import dataclass
import math

PUISSANCE = 26.0  # m/s² à plein gaz
NITRO = 1.7
FREINAGE = 32.0
TRAINEE = 0.0035  # résistance de l'air
ROULEMENT = 1.2
EMPATTEMENT = 2.6
BRAQUAGE_MAX = math.radians(32)
ADHERENCE = 9.0  # vitesse à laquelle la glisse disparaît
ADHERENCE_FREIN_MAIN = 1.2
ADHERENCE_HORS_PISTE = 3.0
V_MAX_HORS_PISTE = 18.0
RESERVE_NITRO_S = 4.0


@dataclass
class Voiture:
    x: float = 0.0
    z: float = 0.0
    cap: float = 0.0  # radians, 0 = vers +z
    vx: float = 0.0
    vz: float = 0.0
    rapport: str = "D"
    nitro: float = RESERVE_NITRO_S

    @property
    def avant(self):
        return math.sin(self.cap), math.cos(self.cap)

    @property
    def v_long(self):
        ax, az = self.avant
        return self.vx * ax + self.vz * az

    @property
    def v_lat(self):
        ax, az = self.avant
        return self.vx * az - self.vz * ax

    @property
    def vitesse(self):
        return math.hypot(self.vx, self.vz)


def pas(v: Voiture, volant: float, gaz: float, frein: float, frein_main: bool, nitro: bool, sur_piste: bool, dt: float):
    """Avance la voiture de dt secondes. Modifie v et le renvoie."""
    vl, vlat = v.v_long, v.v_lat
    sens = 1.0 if v.rapport == "D" else -0.45

    boost = NITRO if nitro and v.nitro > 0 and gaz > 0 else 1.0
    v.nitro = max(0.0, v.nitro - dt) if boost > 1 else min(RESERVE_NITRO_S, v.nitro + dt * 0.25)
    vl += sens * gaz * PUISSANCE * boost * dt
    # Frein : vers zéro sans repartir en arrière.
    f = frein * FREINAGE * dt
    vl = max(0.0, vl - f) if vl > 0 else min(0.0, vl + f)
    vl -= (TRAINEE * vl * abs(vl) + ROULEMENT * math.copysign(1, vl) * (abs(vl) > 0.1)) * dt
    if abs(vl) < 0.1 and gaz == 0:
        vl = 0.0
    if not sur_piste:
        vl = max(-V_MAX_HORS_PISTE, min(V_MAX_HORS_PISTE, vl))

    # 1. Vitesse remise dans les axes actuels, avec le nouveau moteur/frein.
    ax, az = v.avant
    v.vx, v.vz = ax * vl + az * vlat, az * vl - ax * vlat

    # 2. Rotation : modèle bicyclette, braquage réduit à haute vitesse, transfert de masse.
    braquage = volant * BRAQUAGE_MAX / (1 + abs(vl) / 45)
    charge_avant = 1 + 0.35 * frein - 0.2 * gaz
    taux_lacet = vl / EMPATTEMENT * math.tan(braquage) * charge_avant
    if frein_main:
        taux_lacet *= 1.5  # l'arrière décroche
    v.cap += taux_lacet * dt

    # 3. Le cap a tourné mais la vitesse garde sa direction : la différence devient de la glisse.
    vl, vlat = v.v_long, v.v_lat
    if frein_main:
        vl *= 1 - 0.6 * dt

    # 4. L'adhérence des pneus mange la glisse (peu avec le frein à main ou hors piste).
    grip = ADHERENCE_FREIN_MAIN if frein_main else ADHERENCE
    if not sur_piste:
        grip = min(grip, ADHERENCE_HORS_PISTE)
    vlat *= math.exp(-grip * dt)
    ax, az = v.avant
    v.vx, v.vz = ax * vl + az * vlat, az * vl - ax * vlat
    v.x += v.vx * dt
    v.z += v.vz * dt
    return v
