"""
graphe.py
Construit le réseau sémantique à partir de la base de connaissances (les frames et
les instances en mémoire, qui sont celles enregistrées dans base_connaissances.json).

Nœuds :
  - "instance" : une fiche saisie (Patient_Mansouri, Dr_Benali...)
  - "frame"    : une frame générique (Patient, Medecin...)      [option]
  - "valeur"   : une valeur simple d'un slot (nom, âge...)      [option]

Liens :
  - "relation" : un slot qui pointe vers une autre instance (patient, medecin, salle...)
  - "est_un"   : instance -> sa frame
  - "sorte_de" : frame -> frame parente
  - "valeur"   : instance -> valeur d'un de ses slots
Ce module n'utilise pas tkinter : il peut être testé seul.
"""

import math
import random

import frames as fr


class Noeud:
    def __init__(self, id, label, genre, famille, objet=None):
        self.id = id
        self.label = label
        self.genre = genre          # "instance" | "frame" | "valeur"
        self.famille = famille      # Personne, Symptome, Salle, Urgence
        self.objet = objet          # la Frame correspondante (None pour une valeur)
        self.x = 0.0
        self.y = 0.0
        self.w = 80.0
        self.h = 30.0


class Arete:
    def __init__(self, src, dst, label, genre):
        self.src = src
        self.dst = dst
        self.label = label
        self.genre = genre          # "relation" | "est_un" | "sorte_de" | "valeur"


def famille_de(frame):
    while frame.parent is not None:
        frame = frame.parent
    return frame.nom


def _court(texte, n=30):
    texte = texte.replace("\n", " ")
    return texte if len(texte) <= n else texte[:n - 1] + "…"


class Graphe:
    def __init__(self, avec_frames=True, avec_attributs=False):
        self.avec_frames = avec_frames
        self.avec_attributs = avec_attributs
        self.noeuds = {}
        self.aretes = []
        self._construire()

    # --- construction --------------------------------------------------------
    def _noeud(self, id, label, genre, famille, objet=None):
        self.noeuds[id] = Noeud(id, label, genre, famille, objet)

    def _arete(self, src, dst, label, genre):
        if src in self.noeuds and dst in self.noeuds and src != dst:
            self.aretes.append(Arete(src, dst, label, genre))

    def _construire(self):
        instances = [i for racine in fr.RACINES for i in racine.instances()]

        if self.avec_frames:
            for frame in fr.FRAMES.values():
                self._noeud("frame:" + frame.nom, "▣ " + frame.nom, "frame",
                            famille_de(frame), frame)
            for frame in fr.FRAMES.values():
                if frame.parent is not None:
                    self._arete("frame:" + frame.nom, "frame:" + frame.parent.nom, "", "sorte_de")

        for inst in instances:
            self._noeud(inst.nom, "◆ " + inst.nom, "instance", famille_de(inst), inst)

        for inst in instances:
            if self.avec_frames:
                self._arete(inst.nom, "frame:" + inst.parent.nom, "", "est_un")
            for nom, slot in inst.slots.items():
                valeur = slot.valeur
                if valeur is None:
                    continue
                elements = valeur if isinstance(valeur, (list, tuple)) else [valeur]
                simples = []
                for el in elements:
                    cible = self.noeuds.get(el.nom) if isinstance(el, fr.Frame) else None
                    if cible is not None and cible.objet is el:
                        self._arete(inst.nom, el.nom, nom, "relation")
                    elif not isinstance(el, fr.Frame):
                        simples.append(el)
                if self.avec_attributs and simples:
                    texte = _court(fr.afficher_valeur(simples if len(simples) > 1 else simples[0]))
                    id_val = f"val:{inst.nom}:{nom}"
                    self._noeud(id_val, texte, "valeur", famille_de(inst))
                    self._arete(inst.nom, id_val, nom, "valeur")

    # --- tailles -------------------------------------------------------------
    def mesurer(self, largeur_texte):
        """largeur_texte : fonction texte -> largeur en pixels (ex : Font.measure)."""
        for nd in self.noeuds.values():
            if nd.genre == "valeur":
                nd.w, nd.h = largeur_texte(nd.label) + 18, 24
            else:
                nd.w, nd.h = largeur_texte(nd.label) + 24, 30

    # --- voisinage -----------------------------------------------------------
    def voisins(self, id):
        res = {id}
        for a in self.aretes:
            if a.src == id:
                res.add(a.dst)
            elif a.dst == id:
                res.add(a.src)
        return res

    # --- disposition automatique (ressorts + répulsion) ------------------------
    def disposer(self, k=60.0, iterations=400, graine=3):
        noeuds = list(self.noeuds.values())
        n = len(noeuds)
        if n == 0:
            return
        rnd = random.Random(graine)

        # départ : un secteur du cercle par famille, pour garder les familles groupées
        familles = sorted({nd.famille for nd in noeuds})
        rayon = k * (0.8 + 0.35 * math.sqrt(n))
        for nd in noeuds:
            angle = 2 * math.pi * familles.index(nd.famille) / len(familles) + rnd.uniform(-0.7, 0.7)
            r = rayon * (0.4 + 0.8 * rnd.random())
            nd.x, nd.y = math.cos(angle) * r, math.sin(angle) * r

        index = {nd.id: i for i, nd in enumerate(noeuds)}
        liens = [(index[a.src], index[a.dst], 2.2 if a.genre == "valeur" else 1.0)
                 for a in self.aretes]

        chaleur = k * 1.5
        for _ in range(iterations):
            dx_tot = [0.0] * n
            dy_tot = [0.0] * n
            for i in range(n):
                a = noeuds[i]
                for j in range(i + 1, n):
                    b = noeuds[j]
                    dx, dy = a.x - b.x, a.y - b.y
                    d2 = dx * dx + dy * dy
                    if d2 < 0.01:
                        dx, dy = rnd.uniform(-1, 1), rnd.uniform(-1, 1)
                        d2 = dx * dx + dy * dy + 0.01
                    d = math.sqrt(d2)
                    f = k * k / d
                    fx, fy = dx / d * f, dy / d * f
                    dx_tot[i] += fx
                    dy_tot[i] += fy
                    dx_tot[j] -= fx
                    dy_tot[j] -= fy
            for i, j, poids in liens:
                a, b = noeuds[i], noeuds[j]
                dx, dy = a.x - b.x, a.y - b.y
                d = max(math.hypot(dx, dy), 0.01)
                f = poids * d * d / k
                fx, fy = dx / d * f, dy / d * f
                dx_tot[i] -= fx
                dy_tot[i] -= fy
                dx_tot[j] += fx
                dy_tot[j] += fy
            for i, nd in enumerate(noeuds):
                dx_tot[i] -= 0.22 * nd.x          # gravité vers le centre
                dy_tot[i] -= 0.22 * nd.y
                d = math.hypot(dx_tot[i], dy_tot[i])
                if d > 0:
                    m = min(d, chaleur)
                    nd.x += dx_tot[i] / d * m
                    nd.y += dy_tot[i] / d * m
            chaleur *= 0.985

        self._separer(noeuds)

        cx = sum(nd.x for nd in noeuds) / n
        cy = sum(nd.y for nd in noeuds) / n
        for nd in noeuds:
            nd.x -= cx
            nd.y -= cy

    # --- évite que deux rectangles se chevauchent ----------------------------------
    @staticmethod
    def _separer(noeuds, marge=30.0, passes=120):
        n = len(noeuds)
        for _ in range(passes):
            bouge = False
            for i in range(n):
                a = noeuds[i]
                for j in range(i + 1, n):
                    b = noeuds[j]
                    dx, dy = b.x - a.x, b.y - a.y
                    rec_x = (a.w + b.w) / 2 + marge - abs(dx)
                    rec_y = (a.h + b.h) / 2 + marge - abs(dy)
                    if rec_x <= 0 or rec_y <= 0:
                        continue
                    bouge = True
                    if rec_x < rec_y:                       # on pousse sur l'axe le plus court
                        pas = rec_x / 2 * (1 if dx >= 0 else -1)
                        a.x -= pas
                        b.x += pas
                    else:
                        pas = rec_y / 2 * (1 if dy >= 0 else -1)
                        a.y -= pas
                        b.y += pas
            if not bouge:
                break