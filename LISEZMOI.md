# Mains au Volant

Jeu de course en 3D que l'on pilote avec les mains devant la webcam.
Ça repose sur le suivi des mains MediaPipe (21 points par main) et sur un modèle de gestes PyTorch (1D CNN + GRU) que tu entraînes sur tes propres données.

## Version navigateur (sans installation)

```bash
cd course-mains/web
python3 serveur.py   # serveur local sans cache
```
Puis ouvre **http://localhost:8765** et clique « ▶ Jouer ». Autorise la webcam quand le navigateur la demande.
La première fois, le suivi des mains (environ 10 Mo) se télécharge, ce qui peut prendre une minute.

- **Deux modes** sur l'écran d'accueil :
  - **Catégories du permis** : 🏍️ **A Moto** (moto sportive avec pilote qui se penche dans les virages, casque vérifié par la police, accélère fort, glisse plus), 🚗 **B Voiture**, 🚚 **C Camion** et 🚌 **D Bus** (lourds, freinage long, 80 km/h maximum même sur une route à 90). Toutes les catégories sont ouvertes dès le départ. Chaque catégorie a ses 4 niveaux et sa progression ; le permis virtuel affiche les 4 lignes A, B, C, D.
  - **Auto-école** (par défaut), en **4 niveaux** : 🟢 Débutant → 🟡 Intermédiaire → 🟠 Confirmé → 🔴 Expert. Chaque niveau ajoute des panneaux (limitations, virages dangereux, STOP, passage piéton, contrôle radar, cédez le passage, zone école à 30), des chantiers (cônes, barrières), une voiture plus puissante et un moniteur plus sévère. Un tour = un examen : avec assez de points sur 12, le niveau suivant se débloque (progression gardée dans le navigateur). Le radar flashe l'écran si tu passes trop vite. `N` = nouvel examen, `Échap` = menu.
  - **Course** : dérive, score, nitro, route sans panneaux.
- **📖 Apprendre le code de la route** (bouton de l'accueil) : chaque panneau du jeu, ce qu'il veut dire et la faute qu'il coûte.
- Un volant tourne à l'écran comme tes mains.
- **⏱ Régulateur** (en bas à droite) : tu choisis la vitesse avec **−** et **+** (de 5 en 5, touches `-` et `=`), puis tu l'allumes (bouton du milieu ou `V` ; J2 : `Ctrl droit` et pavé `−` `+`). Il garde cette vitesse ; freiner le coupe.
- **Obstacles au choix** sur l'accueil : nombre de chantiers (0 à 10), type (cônes, barrières ou les deux), chauffard (aucun, lent, normal, rapide, très agressif). Choisir un niveau propose des réglages, que tu peux changer. En mode Course, les chantiers et le chauffard sont aussi là.
- **Ambiance** sur l'accueil : jour ou nuit (phares, étoiles, lampadaires allumés), sec ou pluie (route glissante, freinage plus long).
- **Décor solide** : arbres, palmiers, maisons, poteaux et collines ne se traversent plus. Les toucher fait rebondir la voiture et coûte 2 points (−200 en mode Course).
- **Vrais obstacles** : cônes, barrières, voitures en panne (avec triangle), nids-de-poule, vaches, et un piéton qui traverse vraiment au passage piéton (ne pas le laisser passer −4, le renverser −6). Le moniteur explique comment réagir à chacun.
- **Plusieurs voitures en face** : de 0 à 5, de lentes à très agressives.
- **Ceinture** (bouton ou `B`) et **contrôle de police** (au début du tour) : l'agent lève le bras, la voiture s'arrête à sa hauteur, il marche jusqu'à ta portière et vérifie. Sans ceinture (ou casque) −3 points, et tu ne repars qu'une fois attachée ; il retourne ensuite à sa place.
- **Traversée de village** (tous les niveaux, sur la ligne droite après le rond-point) : limite à 50, puis deux passages piétons avec feux tricolores. Au rouge, des piétons traversent dans un sens puis dans l'autre : arrête-toi avant la ligne blanche (feu grillé −4, piéton renversé −6).
- **Feux tricolores** à tous les niveaux : 3 sur le circuit, dont un à l'entrée du **rond-point** (îlot, fontaine, routes qui en partent). Le moniteur dit la couleur du feu qui arrive. Entrée trop rapide dans le rond-point −2.
- **Frein aux gestes** : 2 mains ouvertes = freinage fort, 1 main ouverte = freinage moyen. Les feux stop de la voiture et le bouton FREIN s'allument quand tu freines.
- **Comment freiner** : mains ouvertes (2 = fort, 1 = moyen), flèche ↓ ou `S`, ou maintenir le bouton 🛑 FREIN. Freiner coupe le régulateur. Sous la pluie et en camion ou bus, il faut freiner plus tôt.
- **Taxis** (0 à 3, réglage « Taxis devant toi ») : ils roulent devant toi et s'arrêtent net pour prendre un client (feux de détresse, client qui fait signe). Le moniteur crie « FREINE ! ». Le percuter coûte 2 points, rester collé plus de 3 s coûte 1 point : garde 2 secondes d'écart.
- **Progression** : barre « Ta progression » sur l'accueil, barre d'avancement de l'examen pendant la conduite, et statistiques (examens, km, minutes, fautes).
- **Permis virtuel** (bouton « 🪪 Mon permis ») : carte qui évolue avec ta progression (statut Élève → Expert, catégories validées ou en cours avec ton meilleur essai, numéro, date, statistiques, signature, photo prise par la webcam quand tu réussis). Tu peux le télécharger en image. C'est une carte de jeu, sans valeur légale.
- **Pause** : bouton ⏸ en haut ou touche `P` (la webcam passe sur `O`). **Bouton FREIN** à l'écran : maintenir appuyé.
- Paysage : ciel dégradé, nuages, collines, palmiers, flamboyants, maisons, bas-côtés en terre rouge, lampadaires.
- **Chauffard à contresens** : une voiture noire arrive en face et se rabat sur toi. Écarte-toi au dernier moment pour l'esquiver (accident = −2 pts).
- Sur le circuit, selon le niveau : feu tricolore (rouge grillé −4), ralentisseur (plus de 30 km/h −1), panneaux travaux, chaussée glissante, animaux, priorité à droite, dépassement interdit.
- Liens directs : `?joueurs=1` (sauter l'accueil), `&clavier` (sans webcam), `?salle=CODE` (ouvrir un salon), `&mode=course`, `&niveau=debutant|intermediaire|confirme|expert`, `&categorie=A|B|C|D` et `&depart=0.5` (départ à mi-tour) pour tester sans débloquer.
- **🌐 Jouer à plusieurs, chacun sur son écran** (même Wi-Fi). Le mode 2 joueurs sur un seul écran a été retiré.
  1. Sur l'ordinateur qui héberge : `python3 serveur.py --reseau`. Le terminal affiche une adresse `https://192.168…:8765` ; ouvre-la (la première fois : « connexion non privée » → Avancé → Continuer : c'est le certificat du jeu).
  2. **Inviter** : « ➕ Créer une salle et inviter ». Un code de 4 lettres et un **lien d'invitation** apparaissent : « 📋 Copier » ou « 📤 Partager » (WhatsApp, SMS…). L'ami ouvre le lien et arrive directement dans la salle, ou il tape le code sur l'accueil puis « Rejoindre ».
  3. **Salle d'attente** : chacun voit la liste des joueurs et clique « ✋ Je suis prêt ». Quand tout le monde est prêt, « 🏁 Lancer la course » démarre un **compte à rebours 3-2-1 commun** et tout le monde part en même temps, chacun sur sa voie.
  4. **En course** : les autres apparaissent avec leur prénom au-dessus de leur véhicule ; le classement (points du permis, 🏁 temps à l'arrivée) est à droite ; un message dit quand quelqu'un rejoint ou quitte la course. Un retardataire peut « 🏎 Rejoindre la course en cours ».
  5. **Revanche** : `Échap` (ou Menu dans la pause) ramène au salon.
  Les véhicules se traversent (pas de choc entre joueurs). Le certificat est rangé dans `course-mains/.certificat/`, hors du dossier servi.
- **Webcam déplaçable** : glisse le carré de la webcam où tu veux ; il se colle au bord le plus proche (comme le bouton flottant de l'iPhone) et garde sa place.
- **Paysage moto** : le permis A se passe sur une route de savane (herbe sèche, collines ocre).
- **Situations réelles** : 🚌 bus scolaire arrêté (feux orange, enfants : 30 km/h maximum, sinon −2), 🧺 marché au bord de la route (limite à 30, étals, clients qui traversent), 🚑 ambulance avec sirène qui arrive derrière (serre-toi à droite, sinon −2), 🛵 moto qui remonte la file (regarde ton rétro).
- **Coucher de soleil** (ambiance par défaut, menu « Moment ») : lumière dorée rasante, brume chaude, vraies ombres portées (palmiers, péage, immeubles) et reflets sur les chromes. Le jour a aussi les ombres ; la nuit n'en a pas. En solo, l'image passe par un filtre « cinéma » : soleil en contre-jour face à la voiture, halo doré sur les reflets, flou de vitesse sur les bords au-dessus de 25 km/h, couleurs plus contrastées et vignette.
- **Voiture du permis B** : coupé classique vert foncé (bandes blanches, pare-chocs chromés, 4 feux ronds, double échappement), caméra plus proche. De vieux coupés de toutes les couleurs sont garés en ville.
- **Avenue** autour du marché et du village : immeubles pastel à balcons derrière les boutiques, rangée de palmiers le long du trottoir.
- **Péage** : auvent sur toute la largeur, néons, cabines sur les bas-côtés, voyant de voie (✕ rouge puis ↓ vert quand tu as payé).
- **Un paysage par permis** : 🏍️ A savane du Nord, 🚗 B Abidjan et la lagune, 🚚 C montagnes de l'Ouest (Man), 🚌 D bord de mer (Grand-Bassam : dunes, océan). Le nom s'affiche au départ.
- **Péage et pont** (à tous les niveaux) : arrête-toi devant la barrière, tu paies (500 à 3 000 F CFA selon le véhicule), elle se lève ; passer sans s'arrêter −4. Juste après, un pont à arches au-dessus de la rivière, avec parapets et pirogues.
- **Route abîmée** : panneau « chaussée déformée », puis 7 nids-de-poule en quinconce à contourner (en plus des chantiers réglés, maximum 8).
- **Feux et piétons** : aux passages du village, un feu piéton (bonhomme rouge / vert) ; les piétons attendent sur le trottoir et ne traversent qu'au vert pour eux (rouge pour les voitures). Les taxis s'arrêtent aussi au feu orange ou rouge et paient au péage. En auto-école, tu pars sur la voie de droite.
- **Ville façon Abidjan** autour du marché et des feux du village : trottoirs, boutiques et maquis avec enseignes, gbakas et taxis orange garés.
- **🪞 Rétroviseur** en haut de l'écran (image inversée comme un vrai rétro). Touche `M` pour le cacher ou l'afficher.
- **🔊 Sons** fabriqués en direct (aucun fichier) : moteur qui suit la vitesse, clignotants, sifflet du policier, klaxon du taxi, pluie, sirène, moto. Bouton 🔊/🔇 en jeu.
- **🅿️ Créneau** (3ᵉ mode de l'accueil) : gare-toi en marche arrière entre deux voitures, guidé étape par étape. Note sur 12 (−2 par contact, −2 au-delà de 90 s, −1 si mal droit). `N` = recommencer.
- **Après chaque examen** : 🎬 **Revoir ma conduite** (ton tour en accéléré vu de haut, ×2 / ×4 / ×8, fautes entourées en rouge sur la route), 🧠 quiz, 📊 bilan.
- **🧠 Quiz du code** : 4 niveaux comme le permis (Débutant → Expert), 8 questions, 6 bonnes réponses pour débloquer le suivant, avec l'explication de chaque réponse.
- **📊 Mon tableau de bord** : fautes par famille (vitesse, feux, priorités, sécurité, trajectoire), points à chaque examen, vitesse moyenne, temps de réaction au feu orange ou rouge. Chaque graphique a son tableau de chiffres (« Voir les chiffres »).
- **🏆 Classement** des meilleurs scores, filtrable par niveau ou créneau. Avec `serveur.py`, il est commun à tous les joueurs du serveur ; sinon il reste sur l'appareil.
- **🤖 Entraîner mes gestes** : enregistre 3 s de chaque geste devant la webcam, entraîne un petit réseau de neurones dans le navigateur (courbe d'apprentissage, précision, matrice de confusion), puis coche « Utiliser mon modèle dans le jeu ». S'il hésite (confiance < 60 %), les règles prennent le relais. Tout reste dans le navigateur.
- **Jouer à distance depuis n'importe où** (pas seulement le même Wi-Fi) : héberge `serveur.py` en mode API sur Render (gratuit) :
  1. Sur render.com : New → Web Service → ton dépôt `portfolio`, dossier racine `serveur-mains`, environnement Python, commande de build vide (ou `true`), commande de démarrage `python3 serveur.py --hebergement`.
  2. Mets l'adresse donnée par Render (ex. `https://mains-au-volant.onrender.com/`, avec `/` final) dans `SERVEUR_EN_LIGNE` en haut de `main.js`, puis republie le jeu : le bloc « Jouer à plusieurs » et le classement commun apparaissent en ligne.
  Sur l'offre gratuite, le serveur s'endort après 15 min sans visite (premier appel lent) et son disque est effacé à chaque redémarrage : le classement commun repart alors de zéro.
- La version web utilise les **règles**, ou ton modèle entraîné dans le navigateur ; le modèle PyTorch reste pour la version Python.
- La webcam ne marche qu'en `localhost` ou en HTTPS : depuis un autre appareil du réseau en `http://192.168…`, le navigateur la bloque.
- Tests de la logique : `node web/test.mjs`.
- Le classement de `serveur.py` est rangé dans `course-mains/.classement.json`, hors du dossier servi.

## Installer la version Python (une fois)

```bash
cd course-mains
python3.11 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Versions fixées pour un Mac Intel : PyTorch 2.2.2 et MediaPipe 0.10.21 sont les dernières versions qui existent pour ce type de processeur.

La première fois, macOS demande l'accès à la caméra pour le Terminal (ou VS Code) : accepte. Si tu as refusé, va dans Réglages Système → Confidentialité → Caméra.

## Jouer

```bash
.venv/bin/python jeu.py            # mains + clavier
.venv/bin/python jeu.py --clavier  # clavier seul, sans webcam
.venv/bin/python jeu.py --deux     # 2 joueurs en écran partagé, une seule webcam
```

**À deux** : J1 se place à gauche de la caméra, J2 à droite (la ligne blanche au milieu de l'incrustation webcam marque la séparation). Chacun garde ses mains de son côté. Le classement 1er / 2e est affiché en haut de chaque moitié.
Clavier à deux : J1 = ZQSD, espace, maj gauche, G ; J2 = flèches, entrée, maj droite, retour arrière.

Le modèle de main MediaPipe (environ 8 Mo) se télécharge tout seul au premier lancement.

| Action | Mains | Clavier |
|---|---|---|
| Tourner | 2 mains comme un volant (ou 1 main qu'on penche) | ← → ou Q D |
| Accélérer | poing (2 poings = plein gaz, 1 = moitié) | ↑ ou Z |
| Freiner | mains ouvertes | ↓ ou S |
| Roue libre | pas de main devant la caméra | — |
| Marche avant / arrière (à l'arrêt) | 2 pouces en haut / en bas | G |
| Frein à main (dérive) | 2 doigts | Espace |
| Nitro | 3 doigts | Maj |

Autres touches : `C` caméra poursuite / cockpit, `K` vision / clavier, `P` pause, `O` incrustation webcam, `R` replacer la voiture, `H` aide, `Échap` quitter.

Score : dérive à bonne vitesse → points. Si tu sors de la piste pendant une dérive, tu perds les points de cette dérive. Un tour ne compte que si tu as parcouru tout le circuit.

## Entraîner ton propre modèle de gestes

Au départ, les gestes sont reconnus par des **règles** (on compte les doigts tendus). Pour faire mieux, comme dans le post :

```bash
.venv/bin/python enregistrer.py   # touches 0-6 = un geste, 3 s d'enregistrement à chaque fois
.venv/bin/python entrainer.py     # entraîne, affiche la précision et la matrice de confusion
```

- Vise au moins 60 séquences par geste. Varie la distance, l'angle et la lumière, et utilise les deux mains.
- Enregistre aussi la classe `0 aucun`, avec des mains qui bougent sans faire de geste.
- `entrainer.py` crée `modele_gestes.pt`. Le jeu l'utilise alors automatiquement : la ligne vision affiche « modèle CNN+GRU ».
- Pour revenir aux règles, supprime `modele_gestes.pt`.

## Fichiers

| Fichier | Rôle |
|---|---|
| `jeu.py` | Course 3D (Ursina), caméra, interface, score, tours |
| `vision.py` | Webcam + MediaPipe dans un fil séparé ; gestes → commandes, avec lissage |
| `gestes.py` | Normalisation des 21 points, règles, modèle GestureNet (CNN + GRU) |
| `physique.py` | Dérive : adhérence des pneus, frein à main, transfert de masse, nitro |
| `piste.py` | Circuit (courbe lisse), bords, compte-tours anti-triche |
| `enregistrer.py`, `entrainer.py` | Collecte de tes gestes et entraînement |
| `test_tout.py` | Auto-vérifications sans webcam : `.venv/bin/python test_tout.py` |

## Pas encore fait

- Collisions entre les deux voitures (elles se traversent)
- Tourner la tête pour regarder dans le virage (suivi du visage)
- Distinguer la paume face à la caméra (frein) et la main de profil (roue libre) : pour l'instant, mains ouvertes = frein, aucune main = roue libre
