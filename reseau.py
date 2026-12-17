"""
reseau.py
Page « Réseau sémantique » : dessine le graphe des frames et des instances saisies.

  - glisser un nœud : le déplacer          - glisser le fond : se déplacer
  - molette : zoom                         - survol / clic : met en avant les liens du nœud
"""

import tkinter as tk
from tkinter import ttk, font as tkfont

import frames as fr
import theme as th
from graphe import Graphe

COULEURS = {"Personne": "#2563eb", "Symptome": "#d97706", "Salle": "#16a34a", "Urgence": "#e11d48"}
GRIS = "#9ca3af"
ARDOISE = "#475569"


class PageReseau(tk.Frame):
    def __init__(self, master, retour):
        super().__init__(master, bg=th.BG)
        self.graphe = None
        self.zoom, self.ox, self.oy = 1.0, 0.0, 0.0
        self.survol = None
        self.selection = None
        self._glisse = None
        self.var_frames = tk.BooleanVar(value=True)
        self.var_etiquettes = tk.BooleanVar(value=True)
        self.var_attributs = tk.BooleanVar(value=False)

        # --- en-tête
        entete = tk.Frame(self, bg=th.SIDEBAR)
        entete.pack(fill="x")
        th.BoutonRetour(entete, retour).pack(side="left", padx=(16, 8), pady=14)
        tk.Label(entete, text="🕸  Réseau sémantique", font=th.police(16, True),
                 bg=th.SIDEBAR, fg="white").pack(side="left", padx=8)
        self.stats = tk.Label(entete, text="", font=th.police(9), bg=th.SIDEBAR, fg="#9ca3af")
        self.stats.pack(side="right", padx=22)
        tk.Frame(self, bg=th.PRIMAIRE, height=3).pack(fill="x")

        # --- barre d'options
        barre = ttk.Frame(self)
        barre.pack(fill="x", padx=18, pady=(14, 0))
        ttk.Button(barre, text="↻  Actualiser", style="Primaire.TButton", cursor="hand2",
                   command=self.actualiser).pack(side="left")
        ttk.Button(barre, text="⤢  Ajuster", cursor="hand2",
                   command=self.ajuster_et_dessiner).pack(side="left", padx=8)
        ttk.Checkbutton(barre, text="Frames (est-un / sorte-de)", variable=self.var_frames,
                        command=self.actualiser).pack(side="left", padx=(14, 0))
        ttk.Checkbutton(barre, text="Attributs", variable=self.var_attributs,
                        command=self.actualiser).pack(side="left", padx=(14, 0))
        ttk.Checkbutton(barre, text="Étiquettes", variable=self.var_etiquettes,
                        command=self.dessiner).pack(side="left", padx=(14, 0))

        # --- corps : canvas à gauche, détails à droite
        corps = tk.Frame(self, bg=th.BG)
        corps.pack(fill="both", expand=True, padx=18, pady=14)

        droite = tk.Frame(corps, bg=th.SURFACE, highlightthickness=1,
                          highlightbackground=th.BORDER, width=300)
        droite.pack(side="right", fill="y", padx=(14, 0))
        droite.pack_propagate(False)
        self.detail = tk.Frame(droite, bg=th.SURFACE)
        self.detail.pack(fill="both", expand=True, padx=16, pady=14)
        self._legende(droite)

        carte = tk.Frame(corps, bg=th.SURFACE, highlightthickness=1, highlightbackground=th.BORDER)
        carte.pack(side="left", fill="both", expand=True)
        self.canvas = tk.Canvas(carte, bg=th.SURFACE, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)

        c = self.canvas
        c.bind("<Button-1>", self._clic)
        c.bind("<B1-Motion>", self._deplacer)
        c.bind("<ButtonRelease-1>", self._relacher)
        c.bind("<Motion>", self._survoler)
        c.bind("<Leave>", self._quitter)
        c.bind("<MouseWheel>", self._molette)
        c.bind("<Button-4>", self._molette)
        c.bind("<Button-5>", self._molette)
        c.bind("<Configure>", lambda e: self.dessiner())

        self.after(80, self.actualiser)   # on attend que le canvas ait sa taille

    # ------------------------------------------------------------------ données
    def actualiser(self):
        """Relit la base de connaissances et recalcule le réseau."""
        self.graphe = Graphe(self.var_frames.get(), self.var_attributs.get())
        police = tkfont.Font(root=self, family=th.FONT, size=10, weight="bold")
        self.graphe.mesurer(police.measure)
        self.graphe.disposer()
        self.selection = self.survol = None
        nb_inst = sum(1 for n in self.graphe.noeuds.values() if n.genre == "instance")
        nb_rel = sum(1 for a in self.graphe.aretes if a.genre == "relation")
        self.stats.config(text=f"{nb_inst} instances  ·  {nb_rel} relations")
        self.ajuster()
        self._maj_details()
        self.dessiner()

    # ------------------------------------------------------------------ vue
    def _taille(self):
        return max(self.canvas.winfo_width(), 500), max(self.canvas.winfo_height(), 350)

    def ajuster(self):
        noeuds = list(self.graphe.noeuds.values())
        largeur, hauteur = self._taille()
        if not noeuds:
            self.zoom, self.ox, self.oy = 1.0, largeur / 2, hauteur / 2
            return
        x1 = min(n.x - n.w / 2 for n in noeuds)
        x2 = max(n.x + n.w / 2 for n in noeuds)
        y1 = min(n.y - n.h / 2 for n in noeuds)
        y2 = max(n.y + n.h / 2 for n in noeuds)
        self.zoom = max(0.3, min(1.4, (largeur - 80) / max(x2 - x1, 1), (hauteur - 80) / max(y2 - y1, 1)))
        self.ox = largeur / 2 - (x1 + x2) / 2 * self.zoom
        self.oy = hauteur / 2 - (y1 + y2) / 2 * self.zoom

    def ajuster_et_dessiner(self):
        if self.graphe is not None:
            self.ajuster()
            self.dessiner()

    def _ecran(self, x, y):
        return x * self.zoom + self.ox, y * self.zoom + self.oy

    def _modele(self, sx, sy):
        return (sx - self.ox) / self.zoom, (sy - self.oy) / self.zoom

    def _noeud_en(self, sx, sy):
        x, y = self._modele(sx, sy)
        for nd in reversed(list(self.graphe.noeuds.values())):
            if abs(x - nd.x) <= nd.w / 2 and abs(y - nd.y) <= nd.h / 2:
                return nd
        return None

    # ------------------------------------------------------------------ dessin
    @staticmethod
    def _distance_bord(demi_l, demi_h, dx, dy):
        tx = demi_l / abs(dx) if dx else float("inf")
        ty = demi_h / abs(dy) if dy else float("inf")
        return min(tx, ty)

    def _segment(self, a, b):
        """Segment entre les bords des deux rectangles (None si ils se touchent)."""
        ax, ay = self._ecran(a.x, a.y)
        bx, by = self._ecran(b.x, b.y)
        dx, dy = bx - ax, by - ay
        if dx == 0 and dy == 0:
            return None
        ta = self._distance_bord(a.w * self.zoom / 2, a.h * self.zoom / 2, dx, dy)
        tb = self._distance_bord(b.w * self.zoom / 2, b.h * self.zoom / 2, dx, dy)
        if ta + tb >= 1:
            return None
        return ax + dx * ta, ay + dy * ta, bx - dx * tb, by - dy * tb

    def dessiner(self):
        c = self.canvas
        c.delete("all")
        g = self.graphe
        largeur, hauteur = c.winfo_width(), c.winfo_height()
        if g is None:
            return
        if not g.noeuds:
            c.create_text(largeur / 2, hauteur / 2, font=th.police(12), fill=th.TEXTE_DOUX,
                          text="La base est vide : ajoute des instances dans « Frames ».")
            return

        focus = self.survol or self.selection
        proches = g.voisins(focus) if focus else None
        z = self.zoom
        police_noeud = (th.FONT, max(7, round(10 * z)), "bold")
        police_valeur = (th.FONT, max(7, round(9 * z)))
        police_lien = (th.FONT, max(6, round(8 * z)), "bold")

        # --- liens
        for a in g.aretes:
            seg = self._segment(g.noeuds[a.src], g.noeuds[a.dst])
            if seg is None:
                continue
            actif = focus is None or focus in (a.src, a.dst)
            if a.genre == "relation":
                couleur, epaisseur, tirets, texte = ARDOISE, 1.8, None, ARDOISE
            elif a.genre == "sorte_de":
                couleur, epaisseur, tirets, texte = "#6b7280", 1.6, None, "#6b7280"
            elif a.genre == "est_un":
                couleur, epaisseur, tirets, texte = GRIS, 1.2, (5, 4), GRIS
            else:
                couleur, epaisseur, tirets, texte = "#94a3b8", 1.2, None, "#64748b"
            if not actif:
                couleur, texte = "#e5e7eb", None
            elif focus is not None:
                epaisseur += 0.8
            c.create_line(*seg, fill=couleur, width=epaisseur, dash=tirets,
                          arrow=tk.LAST, arrowshape=(9, 11, 4))
            if texte and a.label and self.var_etiquettes.get():
                mx, my = (seg[0] + seg[2]) / 2, (seg[1] + seg[3]) / 2
                t = c.create_text(mx, my, text=a.label, font=police_lien, fill=texte)
                x1, y1, x2, y2 = c.bbox(t)
                fond = c.create_rectangle(x1 - 3, y1 - 1, x2 + 3, y2 + 1, fill=th.SURFACE, outline="")
                c.tag_lower(fond, t)

        # --- nœuds
        for nd in g.noeuds.values():
            x, y = self._ecran(nd.x, nd.y)
            demi_l, demi_h = nd.w * z / 2, nd.h * z / 2
            couleur = COULEURS.get(nd.famille, GRIS)
            if nd.genre == "instance":
                fond, texte, contour, epaisseur = couleur, "white", couleur, 1
            elif nd.genre == "frame":
                fond, texte, contour, epaisseur = th.SURFACE, couleur, couleur, 2
            else:
                fond, texte, contour, epaisseur = "#f1f5f9", "#475569", "#cbd5e1", 1
            if proches is not None and nd.id not in proches:
                fond, texte, contour = "#f3f4f6", "#c4c8d0", "#e5e7eb"
            if nd.id == self.selection:
                contour, epaisseur = "#111827", 3
            th._rect_arrondi(c, x - demi_l, y - demi_h, x + demi_l, y + demi_h,
                             min(demi_h, 14 * z), fill=fond, outline=contour, width=epaisseur)
            c.create_text(x, y, text=nd.label, fill=texte,
                          font=police_valeur if nd.genre == "valeur" else police_noeud)

    # ------------------------------------------------------------------ souris
    def _clic(self, e):
        if self.graphe is None:
            return
        nd = self._noeud_en(e.x, e.y)
        if nd is not None:
            x, y = self._modele(e.x, e.y)
            self._glisse = ("noeud", nd, nd.x - x, nd.y - y)
            self.selection = nd.id
        else:
            self._glisse = ("fond", e.x, e.y, self.ox, self.oy)
            self.selection = None
        self._maj_details()
        self.dessiner()

    def _deplacer(self, e):
        if not self._glisse:
            return
        if self._glisse[0] == "noeud":
            _, nd, ddx, ddy = self._glisse
            x, y = self._modele(e.x, e.y)
            nd.x, nd.y = x + ddx, y + ddy
        else:
            _, sx, sy, ox, oy = self._glisse
            self.ox, self.oy = ox + e.x - sx, oy + e.y - sy
        self.dessiner()

    def _relacher(self, _e):
        self._glisse = None

    def _survoler(self, e):
        if self._glisse or self.graphe is None:
            return
        nd = self._noeud_en(e.x, e.y)
        nid = nd.id if nd else None
        if nid != self.survol:
            self.survol = nid
            self.canvas.config(cursor="hand2" if nd else "")
            self.dessiner()

    def _quitter(self, _e):
        if self.survol is not None:
            self.survol = None
            self.dessiner()

    def _molette(self, e):
        if self.graphe is None:
            return
        haut = e.num == 4 or getattr(e, "delta", 0) > 0
        nouveau = max(0.2, min(3.0, self.zoom * (1.12 if haut else 1 / 1.12)))
        x, y = self._modele(e.x, e.y)           # zoom centré sur le curseur
        self.zoom = nouveau
        self.ox, self.oy = e.x - x * nouveau, e.y - y * nouveau
        self.dessiner()

    # ------------------------------------------------------------------ panneau de droite
    def _ligne(self, parent, gauche, droite):
        ligne = tk.Frame(parent, bg=th.SURFACE)
        ligne.pack(fill="x", pady=2)
        tk.Label(ligne, text=gauche, font=th.police(9), bg=th.SURFACE, fg=th.TEXTE_DOUX,
                 anchor="w", width=14, justify="left").pack(side="left", anchor="n")
        tk.Label(ligne, text=droite, font=th.police(9, True), bg=th.SURFACE, fg=th.TEXTE,
                 anchor="w", justify="left", wraplength=150).pack(side="left", anchor="n")

    def _titre_section(self, texte):
        tk.Label(self.detail, text=texte.upper(), font=th.police(8, True), bg=th.SURFACE,
                 fg=th.TEXTE_DOUX, anchor="w").pack(fill="x", pady=(12, 3))

    def _maj_details(self):
        for w in self.detail.winfo_children():
            w.destroy()
        nd = self.graphe.noeuds.get(self.selection) if (self.graphe and self.selection) else None
        if nd is None:
            tk.Label(self.detail, text="Détails", font=th.police(13, True), bg=th.SURFACE,
                     fg=th.TEXTE).pack(anchor="w")
            tk.Label(self.detail, bg=th.SURFACE, fg=th.TEXTE_DOUX, font=th.police(9),
                     justify="left", wraplength=260,
                     text="Clique sur un nœud pour voir ses informations et ses relations.\n\n"
                          "Glisse un nœud pour le déplacer, le fond pour te déplacer, "
                          "et utilise la molette pour zoomer.").pack(anchor="w", pady=(8, 0))
            return

        couleur = COULEURS.get(nd.famille, GRIS)
        genre = {"instance": "INSTANCE", "frame": "FRAME GÉNÉRIQUE", "valeur": "VALEUR"}[nd.genre]
        th.Badge(self.detail, genre, fond=couleur, fg="white").pack(anchor="w")
        titre = nd.objet.nom if nd.objet else nd.label
        tk.Label(self.detail, text=titre, font=th.police(14, True), bg=th.SURFACE, fg=th.TEXTE,
                 wraplength=260, justify="left").pack(anchor="w", pady=(6, 0))

        if nd.genre == "instance":
            inst = nd.objet
            tk.Label(self.detail, text=f"Frame : {inst.parent.nom}", font=th.police(9),
                     bg=th.SURFACE, fg=th.TEXTE_DOUX).pack(anchor="w")
            self._titre_section("Informations saisies")
            vides = True
            for nom, slot in inst.slots.items():
                if slot.valeur is not None:
                    self._ligne(self.detail, nom, fr.afficher_valeur(slot.valeur))
                    vides = False
            if vides:
                tk.Label(self.detail, text="Aucune valeur saisie", font=th.police(9),
                         bg=th.SURFACE, fg=th.TEXTE_DOUX).pack(anchor="w")
        elif nd.genre == "frame":
            frame = nd.objet
            if frame.parent:
                tk.Label(self.detail, text=f"sorte-de : {frame.parent.nom}", font=th.police(9),
                         bg=th.SURFACE, fg=th.TEXTE_DOUX).pack(anchor="w")
            self._titre_section("Contenu")
            self._ligne(self.detail, "Instances", str(len(frame.instances())))
            sous = [e.nom for e in frame.enfants if not e.est_instance]
            if sous:
                self._ligne(self.detail, "Sous-frames", ", ".join(sous))
            self._ligne(self.detail, "Slots", ", ".join(frame.tous_les_slots()))
        else:
            for a in self.graphe.aretes:
                if a.dst == nd.id:
                    tk.Label(self.detail, text=f"Valeur du slot « {a.label} » de {a.src}",
                             font=th.police(9), bg=th.SURFACE, fg=th.TEXTE_DOUX,
                             wraplength=260, justify="left").pack(anchor="w")

        sortantes = [a for a in self.graphe.aretes if a.src == nd.id and a.genre == "relation"]
        entrantes = [a for a in self.graphe.aretes if a.dst == nd.id and a.genre == "relation"]
        if sortantes or entrantes:
            self._titre_section("Relations")
            for a in sortantes:
                self._ligne(self.detail, f"→ {a.label}", a.dst)
            for a in entrantes:
                self._ligne(self.detail, f"← {a.label}", a.src)

    def _legende(self, parent):
        boite = tk.Frame(parent, bg=th.SURFACE)
        boite.pack(side="bottom", fill="x", padx=16, pady=(0, 14), before=self.detail)
        tk.Frame(parent, bg=th.BORDER, height=1).pack(side="bottom", fill="x", before=boite)
        tk.Label(boite, text="LÉGENDE", font=th.police(8, True), bg=th.SURFACE,
                 fg=th.TEXTE_DOUX).grid(row=0, column=0, columnspan=2, sticky="w", pady=(10, 4))
        familles = (("Personnes", "Personne"), ("Urgences", "Urgence"),
                    ("Salles", "Salle"), ("Symptômes", "Symptome"))
        for i, (nom, cle) in enumerate(familles):
            ligne = tk.Frame(boite, bg=th.SURFACE)
            ligne.grid(row=1 + i // 2, column=i % 2, sticky="w", padx=(0, 18))
            tk.Label(ligne, text="●", fg=COULEURS[cle], bg=th.SURFACE).pack(side="left")
            tk.Label(ligne, text=nom, font=th.police(9), bg=th.SURFACE,
                     fg=th.TEXTE_DOUX).pack(side="left", padx=(3, 0))
        tk.Label(boite, text="━▶ relation    ━ ━▶ est-un    ━▶ sorte-de", font=th.police(8),
                 bg=th.SURFACE, fg=th.TEXTE_DOUX).grid(row=3, column=0, columnspan=2,
                                                       sticky="w", pady=(8, 0))