// Auto-vérifications de logique.js (mêmes cas que test_tout.py) : node test.mjs
import assert from 'node:assert'
import { CompteTours, Piste, calculerCommandes, nouvelleVoiture, parRegles, pas, repartir, vLat, vLong , latPietonFeu, etatFeu as etatFeuT } from './logique.js'

function main(tendus = [false, false, false, false], pouce = null, inclinaison = 0, x0 = 0.5) {
  const p = Array.from({ length: 21 }, () => [0, 0, 0])
  p[0] = [x0, 0.8, 0]
  ;[0.44, 0.48, 0.52, 0.56].forEach((bx, k) => {
    const dx = bx - 0.5, t = tendus[k]
    p[5 + 4 * k] = [x0 + dx, 0.6, 0]
    p[6 + 4 * k] = [x0 + dx, 0.5, 0]
    p[7 + 4 * k] = [x0 + dx, t ? 0.42 : 0.55, 0]
    p[8 + 4 * k] = [x0 + dx, t ? 0.35 : 0.66, 0]
  })
  p[1] = [x0 - 0.06, 0.75, 0]; p[2] = [x0 - 0.1, 0.7, 0]
  if (pouce === 'haut') { p[3] = [x0 - 0.13, 0.58, 0]; p[4] = [x0 - 0.16, 0.42, 0] }
  else if (pouce === 'bas') { p[3] = [x0 - 0.13, 0.82, 0]; p[4] = [x0 - 0.16, 0.95, 0] }
  else if (pouce === 'cote') { p[3] = [x0 - 0.16, 0.68, 0]; p[4] = [x0 - 0.24, 0.68, 0] }
  else { p[3] = [x0 - 0.08, 0.66, 0]; p[4] = [x0 - 0.04, 0.63, 0] }
  if (inclinaison) {
    const c = Math.cos(inclinaison), s = Math.sin(inclinaison)
    for (const q of p) {
      const dx = q[0] - p[0][0], dy = q[1] - p[0][1]
      if (q !== p[0]) { q[0] = p[0][0] + dx * c - dy * s; q[1] = p[0][1] + dx * s + dy * c }
    }
  }
  return p
}

// Gestes
assert.equal(parRegles(main()), 'poing')
assert.equal(parRegles(main([true, true, true, true], 'cote')), 'ouverte')
assert.equal(parRegles(main([true, true, false, false])), 'deux')
assert.equal(parRegles(main([true, true, true, false])), 'trois')
assert.equal(parRegles(main(undefined, 'haut')), 'pouce_haut')
assert.equal(parRegles(main(undefined, 'bas')), 'pouce_bas')

// Commandes
const g = main(undefined, null, 0, 0.3), d = main(undefined, null, 0, 0.7)
for (const q of d) q[1] += 0.15 // main droite plus basse = tourner à droite
let c = calculerCommandes([g, d], ['poing', 'poing'])
assert.ok(c.volant > 0.3 && c.gaz === 1 && c.frein === 0)
assert.equal(calculerCommandes([g, d], ['poing', 'aucun']).gaz, 0.5)
c = calculerCommandes([g, d], ['ouverte', 'ouverte'])
assert.ok(c.frein === 1 && c.gaz === 0)
assert.equal(calculerCommandes([g, d], ['pouce_bas', 'pouce_bas']).rapport, 'R')
assert.ok(calculerCommandes([main(undefined, null, 0.5)], ['poing']).volant > 0.3, 'une main penchée à droite')
assert.equal(calculerCommandes([], []).gaz, 0)

// Répartition 2 joueurs
const [j1, j2] = repartir([main(undefined, null, 0, 0.15), main(undefined, null, 0, 0.3), main(undefined, null, 0, 0.8)], 2)
assert.ok(j1.length === 2 && j2.length === 1)

// Physique
let v = nouvelleVoiture()
for (let i = 0; i < 120; i++) pas(v, 0, 1, 0, false, false, true, 1 / 60)
assert.ok(v.z > 5 && vLong(v) > 15, 'accélère')
const vit = vLong(v)
for (let i = 0; i < 60; i++) pas(v, 0, 0, 1, false, false, true, 1 / 60)
assert.ok(vLong(v) < vit / 2, 'freine')
v = { ...nouvelleVoiture(), vz: 25 }
for (let i = 0; i < 60; i++) pas(v, 1, 0.5, 0, false, false, true, 1 / 60)
assert.ok(v.cap > 0.3 && v.x > 0, 'tourne à droite')
const glisse = [false, true].map((fm) => {
  const w = { ...nouvelleVoiture(), vz: 25 }
  for (let i = 0; i < 30; i++) pas(w, 1, 0.5, 0, fm, false, true, 1 / 60)
  return Math.abs(vLat(w))
})
assert.ok(glisse[1] > glisse[0] * 2, 'le frein à main fait dériver')
v = { ...nouvelleVoiture(), rapport: 'R' }
for (let i = 0; i < 60; i++) pas(v, 0, 1, 0, false, false, true, 1 / 60)
assert.ok(vLong(v) < -3, 'marche arrière')
v = nouvelleVoiture()
for (let i = 0; i < 600; i++) pas(v, 0, 1, 0, false, false, false, 1 / 60)
assert.ok(vLong(v) <= 18.01, 'limité hors piste')

// Piste
const piste = new Piste()
const [a, b] = [piste.points[0], piste.points.at(-1)]
assert.ok(Math.hypot(a[0] - b[0], a[1] - b[1]) < 15, 'circuit fermé')
assert.equal(piste.plusProche(...piste.points[100])[0], 100)
const t = new CompteTours(piste.n)
for (let i = 0; i < piste.n; i++) assert.ok(!t.maj(i))
assert.ok(t.maj(0) && t.tours === 1, 'un tour complet compte')
const t2 = new CompteTours(piste.n)
t2.maj(piste.n - 1)
assert.ok(!t2.maj(0), 'reculer sur la ligne ne compte pas')

console.log('tout est ok')

// ---------- Auto-école ----------
const { genererParcours, Moniteur, courbure, obstacleTouche, positionObstacle, POINTS_PERMIS } = await import('./logique.js')
const parcours = genererParcours(piste)
const types = parcours.panneaux.map((p) => p.type)
assert.ok(types.includes('stop') && types.includes('pieton') && types.filter((t) => t === 'limite').length >= 3)
assert.ok(types.some((t) => t.startsWith('virage')), 'au moins un virage dangereux signalé')
assert.ok(parcours.obstacles.length >= 4)
// Panneau de virage bien orienté : la courbure 30 points plus loin a le signe annoncé.
for (const p of parcours.panneaux.filter((p) => p.type.startsWith('virage'))) {
  const c = courbure(piste, (p.i + 30) % piste.n)
  assert.ok(p.type === 'virage_droite' ? c > 0 : c < 0, `sens du virage ${p.i}`)
}
// Obstacle touché seulement de près
const o = parcours.obstacles[0]
const [ox, oz] = positionObstacle(piste, o)
assert.equal(obstacleTouche(piste, parcours.obstacles, ox + 0.5, oz), o)
assert.equal(obstacleTouche(piste, parcours.obstacles, ox + 30, oz + 30), null)

const stop = parcours.panneaux.find((p) => p.type === 'stop').i
const rouler = (m, de, a, kmh, arretA = null) => {
  const f = []
  for (let i = de; i <= a; i++) f.push(...m.maj({ i, kmh: i === arretA ? 0 : kmh, surPiste: true, obstacle: null }, 0.1))
  return f
}
let m = new Moniteur(parcours, piste.n)
assert.ok(rouler(m, stop - 30, stop + 2, 40).some((f) => f.texte.startsWith('STOP')), 'STOP grillé')
assert.equal(m.points, POINTS_PERMIS - 4)
m = new Moniteur(parcours, piste.n)
assert.equal(rouler(m, stop - 30, stop + 2, 40, stop - 3).length, 0, 'arrêt au STOP : pas de faute')
m = new Moniteur(parcours, piste.n)
assert.equal(m.limiteA(10), 50)
assert.equal(rouler(m, 5, 40, 90).filter((f) => f.texte.startsWith('Excès')).length, 1, 'un seul excès tant qu’on ne ralentit pas')
assert.equal(rouler(m, 41, 60, 50).filter((f) => f.texte.startsWith('Excès')).length, 0)
m = new Moniteur(parcours, piste.n)
m.maj({ i: 5, kmh: 20, surPiste: true, obstacle: null }, 0.1)
assert.equal(m.maj({ i: 6, kmh: 20, surPiste: false, obstacle: null }, 0.1).length, 1, 'sortie de route')
assert.equal(m.maj({ i: 7, kmh: 20, surPiste: false, obstacle: o }, 0.1).length, 1, 'obstacle')
assert.equal(m.maj({ i: 8, kmh: 20, surPiste: false, obstacle: o }, 0.1).length, 0, 'même obstacle compté une fois')
assert.ok(m.prochainPanneau(stop - 10).type === 'stop')
// Niveaux : de plus en plus de panneaux et de chantiers, débutant sans STOP ni obstacle.
const { NIVEAUX } = await import('./logique.js')
const parNiveau = NIVEAUX.map((nv) => genererParcours(piste, nv))
NIVEAUX.forEach((nv, k) => assert.equal(parNiveau[k].obstacles.filter((o) => !o.abime).length, nv.obstacles, `chantiers ${nv.id}`))
assert.ok(!parNiveau[0].panneaux.some((p) => p.type === 'stop'))
for (let k = 1; k < NIVEAUX.length; k++) {
  assert.ok(parNiveau[k].panneaux.length >= parNiveau[k - 1].panneaux.length && parNiveau[k].obstacles.length >= parNiveau[k - 1].obstacles.length, NIVEAUX[k].id)
}
const pc = parNiveau[3], cedez = pc.panneaux.find((p) => p.type === 'cedez').i
m = new Moniteur(pc, piste.n)
assert.ok(rouler(m, cedez - 5, cedez + 1, 40).some((f) => f.texte.startsWith('Cédez')), 'cédez trop vite')
const radar = pc.panneaux.find((p) => p.type === 'radar' && p.i > 20).i
m = new Moniteur(pc, piste.n, NIVEAUX[3].tolerance)
assert.ok(rouler(m, radar - 3, radar + 1, m.limiteA(radar) + 3).some((f) => f.texte.includes('radar')), 'radar flashe (tolérance 0 en expert)')
m = new Moniteur(pc, piste.n)
assert.ok(!rouler(m, radar - 3, radar + 1, m.limiteA(radar) - 5).some((f) => f.texte.includes('radar')), 'pas de flash sous la limite')
const ecole = pc.panneaux.find((p) => p.ecole).i
assert.equal(new Moniteur(pc, piste.n).limiteA(ecole + 1), 30)
console.log('auto-école ok', types.join(' '), '| niveaux', parNiveau.map((p) => `${p.panneaux.length}p/${p.obstacles.length}o`).join(' '))

// ---------- Feu, ralentisseur, chauffard ----------
const { etatFeu, Chauffard, decalageLateral } = await import('./logique.js')
assert.equal(etatFeu(1), 'vert'); assert.equal(etatFeu(8), 'orange'); assert.equal(etatFeu(10), 'rouge'); assert.equal(etatFeu(15), 'vert')
const feuI = pc.panneaux.find((p) => p.type === 'feu' && !p.decalage).i
m = new Moniteur(pc, piste.n)
m.maj({ i: feuI - 1, kmh: 20, surPiste: true, obstacle: null, t: 10 }, 0.1)
assert.ok(m.maj({ i: feuI, kmh: 20, surPiste: true, obstacle: null, t: 10 }, 0.1).some((f) => f.texte.startsWith('Feu rouge')))
m = new Moniteur(pc, piste.n)
m.maj({ i: feuI - 1, kmh: 20, surPiste: true, obstacle: null, t: 2 }, 0.1)
assert.equal(m.maj({ i: feuI, kmh: 20, surPiste: true, obstacle: null, t: 2 }, 0.1).length, 0, 'feu vert : on passe')
assert.ok(pc.panneaux.some((p) => p.type === 'travaux') && pc.panneaux.some((p) => p.type === 'ralentisseur'))
// Panneaux jamais empilés au même endroit
for (const nv of parNiveau) for (let k = 1; k < nv.panneaux.length; k++) assert.ok(nv.panneaux[k].i - nv.panneaux[k - 1].i >= 2, 'panneaux espacés')

const fixe = () => 0.5
const iJ = 100, [jx, jz] = piste.points[iJ]
const ch = new Chauffard(piste, NIVEAUX[3].chauffard, fixe)
ch.attente = 0
let r = null
for (let k = 0; k < 600 && !r; k++) r = ch.maj({ x: jx, z: jz, i: iJ }, 1 / 30)
assert.equal(r, 'choc', 'immobile au milieu : le chauffard te percute')
// Esquive : on se décale de 5 m quand il est à moins de 8 points
const ch2 = new Chauffard(piste, NIVEAUX[3].chauffard, fixe)
ch2.attente = 0
let lat = 0; r = null
for (let k = 0; k < 900 && !r; k++) {
  if (ch2.actif && (ch2.s - iJ + piste.n) % piste.n < 8) lat = ch2.lat > 0 ? -5 : 5
  const x = jx + piste.normales[iJ][0] * lat, z = jz + piste.normales[iJ][1] * lat
  r = ch2.maj({ x, z, i: iJ }, 1 / 30)
}
assert.equal(r, 'esquive', 'un écart au dernier moment esquive le chauffard')
// Contrôle de police : arrêté·e au milieu, le chauffard reste dans sa voie et ne te percute pas
const ch3 = new Chauffard(piste, NIVEAUX[3].chauffard, fixe)
ch3.attente = 0; r = null
for (let k = 0; k < 900 && r !== 'choc' && !(k > 10 && !ch3.actif); k++) r = ch3.maj({ x: jx, z: jz, i: iJ, calme: true }, 1 / 30)
assert.notEqual(r, 'choc', 'pendant le contrôle de police, pas de choc')
assert.ok(Math.abs(decalageLateral(piste, iJ, jx + piste.normales[iJ][0] * 3, jz + piste.normales[iJ][1] * 3) - 3) < 1e-9)
console.log('feu, ralentisseur, chauffard ok')

// Réglages de l'accueil : nombre et type de chantiers au choix
const { MAX_OBSTACLES } = await import('./logique.js')
for (const nv of NIVEAUX) {
  const pr = genererParcours(piste, { ...nv, obstacles: MAX_OBSTACLES, typeObstacles: 'barriere' })
  assert.equal(pr.obstacles.filter((o) => !o.abime).length, MAX_OBSTACLES, `${MAX_OBSTACLES} chantiers possibles (${nv.id})`)
  assert.ok(pr.obstacles.every((o) => o.abime || o.type === 'barriere'))
}
assert.equal(genererParcours(piste, { ...NIVEAUX[3], obstacles: 0 }).obstacles.filter((o) => !o.abime).length, 0)
console.log('réglages ok')

// Décor solide : on ne traverse plus les arbres ni les maisons
const { collisionDecor, nouvelleVoiture: nv2, pas: pas2 } = await import('./logique.js')
assert.equal(collisionDecor([{ x: 0, z: 0, r: 0.6 }], 5, 0), null)
const cc = collisionDecor([{ x: 0, z: 0, r: 0.6 }], 1, 0)
assert.ok(cc && cc.nx === 1 && Math.abs(cc.enfoncement - 0.7) < 1e-9)
const maison = { x: 0, z: 0, dl: 4, dp: 2, angle: 0 } // angle 0 : long selon z, travers selon x
assert.ok(collisionDecor([maison], 0, 3.5), 'contre le long côté')
assert.equal(collisionDecor([maison], 3.5, 0), null, 'trop loin en travers')
assert.ok(collisionDecor([maison], 2.9, 0).nx > 0.99, 'normale vers l’extérieur')
assert.ok(collisionDecor([maison], 0.5, 0).enfoncement > 1, 'centre dans la maison : on ressort')
// Pluie : on freine moins bien
const sec = nv2(0, 0, 0), pluie = nv2(0, 0, 0)
sec.vz = pluie.vz = 20
for (let k = 0; k < 8; k++) { pas2(sec, 0, 0, 1, false, false, true, 1 / 30); pas2(pluie, 0, 0, 1, false, false, true, 1 / 30, 0.55) }
assert.ok(vLong(pluie) > vLong(sec) + 1, 'freinage plus long sous la pluie')
m = new Moniteur(pc, piste.n)
assert.equal(m.maj({ i: 3, kmh: 10, surPiste: true, obstacle: null, decor: true }, 0.1).length, 1)
assert.equal(m.maj({ i: 4, kmh: 10, surPiste: true, obstacle: null, decor: true }, 0.1).length, 0, 'un choc compte une fois')
console.log('décor et pluie ok')

// Vrais obstacles et piéton qui traverse
const { TYPES_OBSTACLES, latPieton, pietonSurLaRoute } = await import('./logique.js')
const melange = genererParcours(piste, { ...NIVEAUX[3], obstacles: MAX_OBSTACLES })
assert.ok(TYPES_OBSTACLES.every((t) => melange.obstacles.some((o) => o.type === t)), 'tous les types dans le mélange')
assert.ok(genererParcours(piste, { ...NIVEAUX[0], obstacles: 3, typeObstacles: 'vache' }).obstacles.every((o) => o.abime || o.type === 'vache'))
// Route abîmée, péage et pont : à tous les niveaux, sans chantier sur le pont
for (const nv of NIVEAUX) {
  const pr = genererParcours(piste, { ...nv, obstacles: MAX_OBSTACLES })
  assert.equal(pr.obstacles.filter((o) => o.abime).length, 7, `nids-de-poule (${nv.id})`)
  assert.ok(pr.panneaux.some((p) => p.type === 'peage' && p.i === pr.pont.peage) && pr.panneaux.some((p) => p.type === 'chaussee'))
  assert.ok(!pr.obstacles.some((o) => !o.abime && o.i > pr.pont.peage - 10 && o.i < pr.pont.fin + 4), `pas de chantier au péage ni sur le pont (${nv.id})`)
  assert.ok(!pr.panneaux.some((p) => p.type === 'feu' && p.i > pr.pont.peage && p.i < pr.pont.fin), 'pas de feu sur le pont')
}
{ // péage : passer sans s'arrêter coûte 4 points, s'arrêter à la barrière ne coûte rien
  const pr = genererParcours(piste, NIVEAUX[0]), ip = pr.pont.peage
  let mo = new Moniteur(pr, piste.n); mo.ceinture = true
  mo.maj({ i: ip - 3, kmh: 30, surPiste: true, obstacle: null, t: 0 }, 0.1)
  assert.ok(mo.maj({ i: ip, kmh: 30, surPiste: true, obstacle: null, t: 0 }, 0.1).some((f) => f.texte.startsWith('Péage')))
  mo = new Moniteur(pr, piste.n)
  mo.maj({ i: ip - 3, kmh: 0, surPiste: true, obstacle: null, t: 0 }, 0.1)
  assert.ok(!mo.maj({ i: ip, kmh: 5, surPiste: true, obstacle: null, t: 0 }, 0.1).some((f) => f.texte.startsWith('Péage')))
}
assert.ok(!pietonSurLaRoute(2) && pietonSurLaRoute(8.5) && !pietonSurLaRoute(14) && pietonSurLaRoute(20.5))
assert.ok(latPieton(5) < latPieton(10), 'traverse de gauche à droite')
const pi = pc.panneaux.find((p) => p.type === 'pieton').i
m = new Moniteur(pc, piste.n)
m.maj({ i: pi - 1, kmh: 10, surPiste: true, obstacle: null, t: 8.5 }, 0.1)
assert.ok(m.maj({ i: pi, kmh: 10, surPiste: true, obstacle: null, t: 8.5 }, 0.1).some((f) => f.texte.startsWith('Piéton sur le passage')))
m = new Moniteur(pc, piste.n)
assert.equal(m.maj({ i: 3, kmh: 10, surPiste: true, obstacle: null, pieton: true }, 0.1)[0].retrait, 6)
console.log('obstacles réels et piéton ok')

// Contrôle de police : s'arrêter, et avoir sa ceinture
const pol = pc.panneaux.find((p) => p.type === 'police').i
const passer = (arret, ceinture) => {
  const mm = new Moniteur(pc, piste.n)
  const f = []
  for (let i = pol - 30; i <= pol + 1; i++) f.push(...mm.maj({ i, kmh: arret && i === pol - 5 ? 0 : 20, surPiste: true, obstacle: null, ceinture, t: 1 }, 0.1))
  return [f, mm]
}
assert.ok(passer(false, true)[0].some((f) => f.texte.startsWith('Refus')))
assert.ok(passer(true, false)[0].some((f) => f.texte.includes('ceinture')))
const [fOk, mOk] = passer(true, true)
assert.equal(fOk.length, 0); assert.equal(mOk.controle, 'ok')
assert.ok(parNiveau.every((p) => p.panneaux.some((x) => x.type === 'police')), 'police à tous les niveaux')
console.log('police et ceinture ok')

// Feux tricolores à tous les niveaux, décalés entre eux
const { etatFeu: ef } = await import('./logique.js')
for (const pr of parNiveau) assert.equal(pr.panneaux.filter((p) => p.type === 'feu' && !p.pietons).length, 3, 'trois feux (hors village)')
const fx = parNiveau[0].panneaux.filter((p) => p.type === 'feu')
assert.ok(new Set(fx.map((p) => ef(10 + p.decalage))).size > 1, 'les feux ne sont pas tous rouges en même temps')
const f2 = fx.find((p) => p.decalage === 5)
m = new Moniteur(parNiveau[0], piste.n)
m.maj({ i: f2.i - 1, kmh: 20, surPiste: true, obstacle: null, t: 5 }, 0.1) // t + 5 = 10 : rouge pour ce feu
assert.ok(m.maj({ i: f2.i, kmh: 20, surPiste: true, obstacle: null, t: 5 }, 0.1).some((f) => f.texte.startsWith('Feu rouge')))
console.log('feux tricolores ok')

// Rond-point : feu à l'entrée, entrée trop rapide sanctionnée, police tôt dans le tour
const { rondPoint } = await import('./logique.js')
const rp = rondPoint(piste)
assert.ok(rp.rayonIle > 8 && rp.rayonIle < 30, 'îlot de taille raisonnable')
for (const pr of parNiveau) {
  assert.ok(pr.panneaux.some((p) => p.type === 'feu' && p.rondPoint && p.i === rp.entree), 'feu au rond-point')
  assert.ok(pr.panneaux.find((p) => p.type === 'police').i < piste.n * 0.2, 'police tôt')
}
// la route passe bien autour de l'îlot (jamais dessus)
for (let k = -20; k <= 20; k++) { const q = piste.points[(rp.i + k + piste.n) % piste.n]; assert.ok(Math.hypot(q[0] - rp.cx, q[1] - rp.cz) > rp.rayonIle + 2) }
const gir = parNiveau[0].panneaux.find((p) => p.type === 'giratoire')
m = new Moniteur(parNiveau[0], piste.n)
const fr = rouler(m, gir.i + 5, gir.i + 15, 45)
assert.ok(fr.some((f) => f.texte.startsWith('Entrée dans le rond-point')))
console.log('rond-point ok')

// Frein aux gestes : 2 mains ouvertes = fort, 1 = moyen, et pas de gaz en même temps
const deuxMains = [piste.points.slice(0, 21).map(() => [0.3, 0.5, 0]), piste.points.slice(0, 21).map(() => [0.7, 0.5, 0])]
const { calculerCommandes: cc2 } = await import('./logique.js')
assert.equal(cc2(deuxMains, ['ouverte', 'ouverte']).frein, 1)
assert.equal(cc2(deuxMains, ['ouverte', 'poing']).frein, 0.7)
assert.equal(cc2(deuxMains, ['ouverte', 'poing']).gaz, 0, 'freiner coupe le gaz')
assert.equal(cc2([deuxMains[0]], ['ouverte']).frein, 1)
console.log('frein aux gestes ok')

// Catégories : moto plus vive, camion plus lourd, camion limité à 80, C et D après le B
const { VEHICULES, categorieDebloquee } = await import('./logique.js')
const essai = (veh, gaz, frein, vz = 0) => { const v = nv2(0, 0, 0); v.vz = vz; for (let k = 0; k < 30; k++) pas2(v, 0, gaz, frein, false, false, true, 1 / 30, 1, veh); return vLong(v) }
assert.ok(essai(VEHICULES.A, 1, 0) > essai(VEHICULES.B, 1, 0) && essai(VEHICULES.B, 1, 0) > essai(VEHICULES.C, 1, 0), 'accélérations A > B > C')
assert.ok(essai(VEHICULES.C, 0, 1, 25) > essai(VEHICULES.B, 0, 1, 25), 'le camion freine moins vite')
const limite90 = pc.panneaux.find((p) => p.type === 'limite' && p.valeur === 90).i + 1
assert.equal(new Moniteur(pc, piste.n, 5, VEHICULES.C).limiteA(limite90), 80)
assert.equal(new Moniteur(pc, piste.n, 5, VEHICULES.B).limiteA(limite90), 90)
assert.ok(['A', 'B', 'C', 'D'].every((c) => categorieDebloquee(c, {})) && !categorieDebloquee('Z', {}))
console.log('catégories ok')

// Taxi : il s'arrête net, il faut freiner et garder ses distances
const { Taxi } = await import('./logique.js')
const tx = new Taxi(piste, () => 0.5); tx.attente = 0
const iJ2 = 50, [x0, z0] = piste.points[iJ2]
tx.maj({ x: x0, z: z0, i: iJ2, vitesse: 0 }, 0.01)
assert.ok(tx.actif && ((tx.s - iJ2 + piste.n) % piste.n) > 20, 'le taxi apparaît devant')
let vu = new Set()
for (let k = 0; k < 400; k++) { const r = tx.maj({ x: x0, z: z0, i: iJ2, vitesse: 0 }, 1 / 30); if (r) vu.add(r); if (tx.etat === 'arret') vu.add('arret') }
assert.ok(vu.has('arret'), 'le taxi finit par s’arrêter')
// Un joueur qui colle le taxi à 15 m/s : trop près
const tx2 = new Taxi(piste, () => 0.5); tx2.apparaitre(iJ2); tx2.s = iJ2 + 5; tx2.etat = 'roule'; tx2.minuteur = 99
const derriere = piste.points[iJ2]
assert.equal(tx2.maj({ x: derriere[0], z: derriere[1], i: iJ2, vitesse: 15 }, 1 / 30), 'trop_pres')
// Taxi arrêté juste devant, on arrive dessus : choc
const tx3 = new Taxi(piste, () => 0.5); tx3.apparaitre(iJ2); tx3.etat = 'arret'; tx3.minuteur = 99; tx3.v = 0
tx3.s = iJ2 + 0.5
assert.equal(tx3.maj({ x: tx3.position()[0], z: tx3.position()[1], i: iJ2, vitesse: 10 }, 1 / 30), 'choc')
m = new Moniteur(pc, piste.n)
let fc = []
for (let k = 0; k < 40; k++) fc.push(...m.maj({ i: 3, kmh: 40, surPiste: true, obstacle: null, tropPres: true }, 0.1))
assert.equal(fc.filter((f) => f.texte.startsWith('Distance')).length, 1, 'distance de sécurité : une faute après 3 s')
console.log('taxis ok')

// Traversée de village : 2 feux avec passage piéton à tous les niveaux ; les piétons ne sont sur la route qu'au rouge.
{
  const pisteV = new Piste()
  for (const nv of NIVEAUX) {
    const pc = genererParcours(pisteV, nv)
    const pass = pc.panneaux.filter((p) => p.type === 'feu' && p.pietons)
    if (pass.length !== 2) throw new Error(`${nv.id} : ${pass.length} passages à feu`)
    if (pc.obstacles.some((o) => pass.some((p) => Math.abs(o.i - p.i) < 20))) throw new Error('obstacle sur un passage')
    const rpV = rondPoint(pisteV)
    if (pass.some((p) => Math.abs(p.i - rpV.i) < 40)) throw new Error('passage dans le rond-point')
  }
  for (let t = 0; t < 56; t += 0.1) for (const sens of [1, -1]) {
    const surRoute = Math.abs(latPietonFeu(t, sens)) < 7
    if (surRoute && etatFeuT(t) !== 'rouge') throw new Error(`piéton sur la route au ${etatFeuT(t)} (t=${t.toFixed(1)})`)
  }
  if (latPietonFeu(5, 1) !== -latPietonFeu(5, -1)) throw new Error('sens')
  if (!(latPietonFeu(16, 1) > 7 && latPietonFeu(2, 1) < -7)) throw new Error('aller-retour')
  console.log('passages à feu ok')
}

// Situations réelles : marché, bus scolaire, ambulance, moto qui remonte la file
{
  const { latTraversee, surLaRoute, Depasseur, Moniteur: Mo, genererParcours: gp, NIVEAUX: NV, Piste: Pi } = await import('./logique.js')
  const pi = new Pi()
  for (const nv of NV) {
    const pc = gp(pi, nv)
    assert.ok(pc.panneaux.some((p) => p.type === 'bus_scolaire'), 'bus scolaire ' + nv.id)
    assert.ok(pc.panneaux.some((p) => p.type === 'limite' && p.marche && p.valeur === 30), 'marché ' + nv.id)
    assert.equal(pc.depasseurs.length, 2)
  }
  // un piéton du marché n'est sur la route qu'une petite partie du temps
  let sur = 0; for (let t = 0; t < 60; t += 0.1) sur += surLaRoute(latTraversee(t, { periode: 30, duree: 5 }))
  assert.ok(sur > 30 && sur < 120, 'traversée courte ' + sur)
  // bus : passer à 50 → faute, à 25 → rien
  const pc = gp(pi, NV[0]), bus = pc.panneaux.find((p) => p.type === 'bus_scolaire')
  const essai = (kmh) => { const m = new Mo(pc, pi.n); m.maj({ i: bus.i - 2, kmh, surPiste: true }, 0.1); return m.maj({ i: bus.i + 1, kmh, surPiste: true }, 0.1).length }
  assert.equal(essai(50), 1); assert.equal(essai(25), 0)
  // ambulance : si on reste au milieu de la route, elle est gênée ; serré à droite, elle passe
  const rouler = (lat) => {
    const d = new Depasseur(pi, 'ambulance', 100), v = 10, ec = d.ecart
    let s = 95, evts = []
    for (let k = 0; k < 200; k++) {
      s += (v * 0.05) / ec; const i = Math.floor(s) % pi.n
      const [x, z] = [pi.points[i][0] + pi.normales[i][0] * lat, pi.points[i][1] + pi.normales[i][1] * lat]
      const e = d.maj({ x, z, i, lat, vitesse: v }, 0.05); if (e) evts.push(e)
    }
    return evts
  }
  assert.ok(rouler(0).includes('gene'), 'ambulance gênée au milieu')
  const droite = rouler(3.5); assert.ok(!droite.includes('gene') && !droite.includes('choc'), 'ambulance passe : ' + droite.filter((e) => e !== 'proche'))
  console.log('situations réelles ok')
}

// Réseau de gestes : il apprend à séparer des mains de synthèse (poing replié / main ouverte / deux doigts)
{
  const { ReseauGestes, normaliser, separer, evaluer, hasardGraine } = await import('./reseau.js')
  const h = hasardGraine(3)
  const main = (ouverts, bruit) => Array.from({ length: 21 }, (_, k) => {
    const doigt = Math.floor((k - 1) / 4), long = k === 0 ? 0 : ((k - 1) % 4 + 1) * (ouverts[doigt] ? 0.12 : 0.04)
    return [0.5 + (doigt - 2) * 0.03 + (h() - 0.5) * bruit, 0.8 - long + (h() - 0.5) * bruit]
  })
  const types = [[0, 0, 0, 0, 0], [1, 1, 1, 1, 1], [0, 1, 1, 0, 0]]
  const ex = []
  for (let n = 0; n < 240; n++) { const y = n % 3; ex.push({ x: normaliser(main(types[y], 0.02)), y }) }
  const { apprentissage, validation } = separer(ex)
  const r = new ReseauGestes(42, 16, ['poing', 'ouverte', 'deux'])
  const X = apprentissage.map((e) => e.x), Y = apprentissage.map((e) => e.y)
  const p0 = r.epoque(X, Y, { hasard: h }); let p = p0
  for (let e = 0; e < 40; e++) p = r.epoque(X, Y, { hasard: h })
  assert.ok(p < p0 / 3, `la perte baisse (${p0.toFixed(2)} → ${p.toFixed(3)})`)
  const { precision, matrice } = evaluer(r, validation)
  assert.ok(precision > 0.9, 'précision ' + precision)
  assert.equal(matrice.flat().reduce((a, b) => a + b), validation.length)
  const copie = ReseauGestes.depuisJSON(JSON.parse(JSON.stringify(r.versJSON())))
  assert.equal(copie.predire(validation[0].x).geste, r.predire(validation[0].x).geste)
  console.log('réseau de gestes ok', `(précision ${(precision * 100).toFixed(0)} %)`)
}

// Bilan (tableau de bord) et quiz du code
{
  const { typeFaute, ajouterExamen, lireHistorique, resumer, svgBarres, svgCourbe } = await import('./bilan.js')
  const { QUESTIONS, tirerQuiz, noterQuiz, lireQuiz, QUESTIONS_PAR_QUIZ } = await import('./quiz.js')
  const memoire = () => { const m = new Map(); return { getItem: (k) => m.get(k) ?? null, setItem: (k, v) => m.set(k, String(v)) } }
  assert.equal(typeFaute('Feu rouge grillé'), 'feu'); assert.equal(typeFaute('📸 Flashé par le radar : 70 km/h pour 50'), 'vitesse')
  assert.equal(typeFaute('Piéton sur le passage : tu devais le laisser traverser'), 'priorite'); assert.equal(typeFaute('Contrôle de police : ceinture absente !'), 'securite')
  assert.equal(typeFaute('Sortie de route'), 'trajectoire')
  const st = memoire()
  ajouterExamen(st, { date: '01/12', points: 9, vitesseMoy: 38, reactions: [0.8, 1.2], fautes: [{ texte: 'Feu rouge grillé' }, { texte: 'Sortie de route' }] })
  ajouterExamen(st, { date: '02/12', points: 11, vitesseMoy: 42, reactions: [], fautes: [{ texte: 'Feu rouge grillé' }] })
  const r = resumer(lireHistorique(st))
  assert.equal(r.parType.feu, 2); assert.equal(r.parType.trajectoire, 1); assert.equal(r.points.length, 2)
  assert.equal(r.reactions.length, 1); assert.ok(Math.abs(r.reactions[0].y - 1) < 1e-9)
  assert.ok(svgBarres([{ etiquette: 'Feux', valeur: 2 }]).includes('<title>Feux : 2'))
  assert.ok(svgCourbe(r.points, { yMax: 12 }).includes('Examen 2'))
  for (let k = 0; k < 60; k++) st.setItem('x', 1), ajouterExamen(st, { points: 1, fautes: [] })
  assert.equal(lireHistorique(st).length, 50, 'historique limité')
  // quiz : 8 questions par niveau, la bonne réponse est dans les choix, 6/8 débloque le suivant une seule fois
  for (let nv = 0; nv < 4; nv++) {
    const q = tirerQuiz(nv)
    assert.equal(q.length, QUESTIONS_PAR_QUIZ)
    assert.ok(q.every((x) => x.choix.length === 4 && x.choix.includes(x.bonne) && new Set(x.choix).size === 4 && x.niveau <= nv))
  }
  assert.ok(QUESTIONS.filter((q) => q.niveau === 0).length >= QUESTIONS_PAR_QUIZ)
  const sq = memoire()
  assert.equal(noterQuiz(sq, 0, 5), false); assert.equal(lireQuiz(sq).debloque, 0)
  assert.equal(noterQuiz(sq, 0, 7), true); assert.equal(lireQuiz(sq).debloque, 1); assert.equal(noterQuiz(sq, 0, 8), false)
  console.log('bilan et quiz ok')
}
{ // Taxi : il s'arrête au feu rouge, repart au vert, s'arrête 2 s au péage
  const { Taxi } = await import('./logique.js')
  const tx = new Taxi(piste, () => 0.5); tx.arrets = [{ i: 300, decalage: 0 }, { i: 340, peage: true }]
  Object.assign(tx, { actif: true, s: 285, v: 10, vCroisiere: 10, minuteur: 1e9 })
  const joueur = { x: 1e4, z: 1e4, i: 270, vitesse: 0 }
  for (let k = 0; k < 300; k++) tx.maj({ ...joueur, t: 10 }, 1 / 30) // 10 s de rouge (t fixe)
  assert.ok(tx.s < 300 && tx.s > 295 && tx.v < 0.5, `arrêté avant la ligne du feu (s=${tx.s.toFixed(1)})`)
  let t = 0; for (let k = 0; k < 600 && tx.s < 330; k++) tx.maj({ ...joueur, i: Math.floor(tx.s) - 15, t: (t += 1 / 30) % 7 }, 1 / 30) // vert
  assert.ok(tx.s >= 330, 'repart au vert')
  let arretPeage = 0; for (let k = 0; k < 900 && tx.s < 345; k++) { tx.maj({ ...joueur, i: Math.floor(tx.s) - 15, t: 1 }, 1 / 30); if (tx.v < 0.5) arretPeage += 1 / 30 }
  assert.ok(tx.s >= 345 && arretPeage > 1.8, `paie au péage puis repart (${arretPeage.toFixed(1)} s)`)
  console.log('taxis aux feux et au péage ok')
}
