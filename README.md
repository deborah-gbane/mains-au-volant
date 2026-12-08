# 🚗 Mains au Volant

**Un jeu de conduite en 3D qu'on pilote avec les mains, devant sa webcam, pour apprendre le code de la route en s'amusant.**

On tient un volant imaginaire, on serre le poing pour accélérer, on ouvre les mains pour freiner. Le jeu reconnaît les gestes en direct grâce à la vision par ordinateur, dans le navigateur, sans rien installer.

▶ **Jouer en ligne : [deborah-gbane.github.io/portfolio/mains-au-volant](https://deborah-gbane.github.io/portfolio/mains-au-volant/)**
(webcam conseillée, le clavier marche aussi)

![Sur la route : feu tricolore, piétons qui attendent au passage, péage](docs/apercu-route.png)

---

## Ce qu'on y fait

- **Passer son permis virtuel** : moto (A), voiture (B), camion (C) et bus (D), chacun avec 4 niveaux, de Débutant à Expert. Un tour égale un examen noté sur 12 points, avec un moniteur qui explique chaque faute.
- **Respecter le code de la route** : feux tricolores, STOP, passages piétons, ronds-points, limitations, radars, zone école, contrôle de police (ceinture ou casque), péage.
- **Réagir à des situations réelles en Côte d'Ivoire** : taxis qui pilent pour prendre un client, gbakas, marché au bord de la route, piétons qui traversent en groupe, bus scolaire, ambulance qui arrive derrière, nids-de-poule.
- **Revoir sa conduite** après l'examen (vue de haut, fautes entourées en rouge), répondre à un **quiz du code** et suivre ses progrès dans un **tableau de bord**.
- **Jouer à plusieurs**, chacun sur son écran, avec une salle d'attente et un départ commun.

![Vue intérieure quand on attache sa ceinture](docs/apercu-habitacle.png)

## Comment ça marche

| Partie | Technique |
|---|---|
| Suivi des mains | **MediaPipe Hand Landmarker** : 21 points par main, en direct dans le navigateur (WebAssembly) |
| Reconnaissance des gestes | Règles géométriques (doigts tendus, inclinaison des mains), ou **un petit réseau de neurones que le joueur entraîne lui-même** dans le navigateur, avec courbe d'apprentissage et matrice de confusion |
| Monde 3D | **Three.js** : circuit, ville, éclairage de coucher de soleil, ombres, filtre « cinéma » |
| Conduite | Physique maison : adhérence, dérive, freinage plus long sous la pluie et pour les poids lourds, collisions avec le décor, les piétons et les autres véhicules |
| Moniteur d'auto-école | Logique de règles qui détecte les fautes (feu grillé, excès de vitesse, piéton non prioritaire…) et les explique |
| Multijoueur et classement | Petit serveur Python (`web/serveur.py`) |
| Version de bureau | Python : **Ursina** pour la 3D, **PyTorch** pour un modèle de gestes **CNN 1D + GRU** entraîné sur ses propres enregistrements |

## Les gestes

| Action | Avec les mains | Au clavier |
|---|---|---|
| Tourner | 2 mains comme sur un volant | ← → |
| Accélérer | poing (2 poings = plein gaz) | ↑ |
| Freiner | mains ouvertes (2 = fort, 1 = moyen) | ↓ |
| Marche avant / arrière (à l'arrêt) | 2 pouces en haut / en bas | G |
| Frein à main | 2 doigts | Espace |
| Ceinture | bouton à l'écran | B |

## Lancer le jeu sur son ordinateur

```bash
cd web
python3 serveur.py
```
Puis ouvrir **http://localhost:8765** et cliquer sur « ▶ Jouer ».

Vérifier la logique du jeu (fautes, feux, taxis, gestes) :
```bash
node web/test.mjs
```

La version Python (Ursina + PyTorch) et toutes les options sont décrites dans **[LISEZMOI.md](LISEZMOI.md)**.

## Organisation du code

```
web/            le jeu dans le navigateur (mis en ligne tel quel)
  main.js       scène 3D, décor, véhicules, interface, boucle de jeu
  logique.js    règles du code, moniteur, physique, piétons, taxis (testé dans test.mjs)
  quiz.js       quiz du code de la route
  reseau.js     multijoueur
  serveur.py    serveur local (multijoueur, classement)
jeu.py, vision.py, gestes.py, physique.py, piste.py   version de bureau en Python
enregistrer.py, entrainer.py                         collecte des gestes et entraînement du modèle PyTorch
```

## Autrice

**Aïcha Déborah Gbane**, Data Science et Intelligence Artificielle.
Portfolio : [deborah-gbane.github.io/portfolio](https://deborah-gbane.github.io/portfolio/)
