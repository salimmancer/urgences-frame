"""
theme.py
Palette, styles ttk et petits widgets personnalisés pour une interface moderne.
"""

import tkinter as tk
from tkinter import ttk

# ---------------------------------------------------------------------------
#  Palette
# ---------------------------------------------------------------------------
BG = "#f5f7fb"            # fond général
SURFACE = "#ffffff"       # cartes / panneaux
SIDEBAR = "#111827"       # bandeau sombre
BORDER = "#e5e7eb"
TEXTE = "#1f2937"
TEXTE_DOUX = "#6b7280"
PRIMAIRE = "#e11d48"      # rose-rouge médical
PRIMAIRE_HOVER = "#be123c"
SECONDAIRE = "#eef0f5"
SECONDAIRE_HOVER = "#e0e4ec"
DANGER = "#dc2626"
SUCCES = "#16a34a"
SELECTION = "#ffe4e9"

FONT = "Segoe UI"


def police(taille=10, gras=False):
    return (FONT, taille, "bold" if gras else "normal")


# ---------------------------------------------------------------------------
#  Styles ttk
# ---------------------------------------------------------------------------
def appliquer_styles(root):
    style = ttk.Style(root)
    style.theme_use("clam")

    style.configure(".", font=police(10), background=BG, foreground=TEXTE)
    style.configure("TFrame", background=BG)
    style.configure("Carte.TFrame", background=SURFACE)
    style.configure("TLabel", background=BG, foreground=TEXTE)
    style.configure("Carte.TLabel", background=SURFACE, foreground=TEXTE)
    style.configure("Doux.TLabel", background=BG, foreground=TEXTE_DOUX, font=police(9))
    style.configure("CarteDoux.TLabel", background=SURFACE, foreground=TEXTE_DOUX, font=police(9))
    style.configure("Titre.TLabel", background=BG, font=police(16, True))
    style.configure("CarteTitre.TLabel", background=SURFACE, font=police(12, True))

    # Boutons
    style.configure("TButton", padding=(14, 8), relief="flat", borderwidth=0,
                    background=SECONDAIRE, foreground=TEXTE, font=police(10, True))
    style.map("TButton", background=[("active", SECONDAIRE_HOVER)])
    style.configure("Primaire.TButton", background=PRIMAIRE, foreground="white")
    style.map("Primaire.TButton", background=[("active", PRIMAIRE_HOVER)])
    style.configure("Danger.TButton", background="#fee2e2", foreground=DANGER)
    style.map("Danger.TButton", background=[("active", "#fecaca")])

    # Champs
    style.configure("TEntry", padding=7, fieldbackground=SURFACE, bordercolor=BORDER,
                    lightcolor=BORDER, darkcolor=BORDER)
    style.map("TEntry", bordercolor=[("focus", PRIMAIRE)], lightcolor=[("focus", PRIMAIRE)],
              darkcolor=[("focus", PRIMAIRE)])
    style.configure("TCombobox", padding=7, fieldbackground=SURFACE, background=SURFACE,
                    bordercolor=BORDER, arrowcolor=TEXTE_DOUX)
    style.map("TCombobox", fieldbackground=[("readonly", SURFACE)],
              bordercolor=[("focus", PRIMAIRE)])

    # Tableaux / arbres
    style.configure("Treeview", background=SURFACE, fieldbackground=SURFACE,
                    foreground=TEXTE, rowheight=32, borderwidth=0, font=police(10))
    style.map("Treeview", background=[("selected", SELECTION)],
              foreground=[("selected", PRIMAIRE_HOVER)])
    style.configure("Treeview.Heading", background=SECONDAIRE, foreground=TEXTE_DOUX,
                    font=police(9, True), relief="flat", padding=(10, 8))
    style.map("Treeview.Heading", background=[("active", SECONDAIRE_HOVER)])
    style.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])

    # Barres de défilement fines
    style.configure("Vertical.TScrollbar", background=SECONDAIRE, troughcolor=SURFACE,
                    bordercolor=SURFACE, arrowcolor=SURFACE, relief="flat", width=10)
    style.map("Vertical.TScrollbar", background=[("active", SECONDAIRE_HOVER)])

    style.configure("TPanedwindow", background=BG)
    style.configure("Sash", sashthickness=8, background=BG)
    return style


# ---------------------------------------------------------------------------
#  Widgets personnalisés
# ---------------------------------------------------------------------------
def _rect_arrondi(canvas, x1, y1, x2, y2, r, **kw):
    pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
           x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return canvas.create_polygon(pts, smooth=True, **kw)


class BoutonArrondi(tk.Canvas):
    """Bouton à coins arrondis avec effet de survol."""

    def __init__(self, parent, texte, commande, largeur=300, hauteur=48,
                 couleur=PRIMAIRE, survol=PRIMAIRE_HOVER, fg="white",
                 fond_parent=BG, taille=11):
        super().__init__(parent, width=largeur, height=hauteur, bg=fond_parent,
                         highlightthickness=0, cursor="hand2")
        self.commande, self.couleur, self.survol = commande, couleur, survol
        self.forme = _rect_arrondi(self, 1, 1, largeur - 1, hauteur - 1, 14, fill=couleur, outline="")
        self.create_text(largeur / 2, hauteur / 2, text=texte, fill=fg, font=police(taille, True))
        self.bind("<Enter>", lambda e: self.itemconfig(self.forme, fill=self.survol))
        self.bind("<Leave>", lambda e: self.itemconfig(self.forme, fill=self.couleur))
        self.bind("<Button-1>", lambda e: self.commande())


class CarteMenu(tk.Frame):
    """Carte cliquable (icône + titre + description) avec survol."""

    def __init__(self, parent, icone, titre, description, commande, accent=PRIMAIRE):
        super().__init__(parent, bg=SURFACE, highlightthickness=1,
                         highlightbackground=BORDER, cursor="hand2", padx=22, pady=20)
        self.commande = commande
        self.accent = accent
        self.widgets = []

        pastille = tk.Label(self, text=icone, font=(FONT, 22), bg=SELECTION, fg=accent,
                            width=3, height=1)
        pastille.pack(anchor="w")
        t = tk.Label(self, text=titre, font=police(13, True), bg=SURFACE, fg=TEXTE)
        t.pack(anchor="w", pady=(14, 2))
        d = tk.Label(self, text=description, font=police(9), bg=SURFACE, fg=TEXTE_DOUX,
                     justify="left", wraplength=190)
        d.pack(anchor="w")
        self.widgets = [pastille, t, d]

        for w in [self] + self.widgets:
            w.bind("<Enter>", self._entrer)
            w.bind("<Leave>", self._sortir)
            w.bind("<Button-1>", lambda e: self.commande())

    def _entrer(self, _e=None):
        self.config(highlightbackground=self.accent, highlightthickness=2)

    def _sortir(self, _e=None):
        # ne repasse à l'état normal que si la souris a vraiment quitté la carte
        x, y = self.winfo_pointerxy()
        sous = self.winfo_containing(x, y)
        if sous is not None and (sous is self or sous in self.widgets):
            return
        self.config(highlightbackground=BORDER, highlightthickness=1)


def centrer(fenetre, largeur, hauteur):
    fenetre.update_idletasks()
    x = (fenetre.winfo_screenwidth() - largeur) // 2
    y = (fenetre.winfo_screenheight() - hauteur) // 2
    fenetre.geometry(f"{largeur}x{hauteur}+{x}+{y}")


# ---------------------------------------------------------------------------
#  Widgets du formulaire de saisie
# ---------------------------------------------------------------------------
NIVEAU_COULEURS = {1: "#dc2626", 2: "#ea580c", 3: "#d97706", 4: "#65a30d", 5: "#16a34a"}
GRIS = "#9ca3af"


class BoutonRetour(tk.Label):
    """Lien-bouton « ← Retour » pour les en-têtes sombres."""

    def __init__(self, parent, commande, texte="←  Retour à l'accueil"):
        super().__init__(parent, text=texte, font=police(10, True), bg="#1f2937", fg="white",
                         padx=14, pady=7, cursor="hand2")
        self.bind("<Enter>", lambda e: self.config(bg=PRIMAIRE))
        self.bind("<Leave>", lambda e: self.config(bg="#1f2937"))
        self.bind("<Button-1>", lambda e: commande())


class Badge(tk.Label):
    def __init__(self, parent, texte, fond=SECONDAIRE, fg=TEXTE_DOUX, fond_parent=None):
        super().__init__(parent, text=texte, font=police(8, True), bg=fond, fg=fg,
                         padx=8, pady=2)


class Segmente(tk.Frame):
    """Sélecteur à segments (ex : Par défaut / Oui / Non). options = [(texte, valeur, couleur)]."""

    def __init__(self, parent, options, valeur=None, commande=None, fond=SURFACE):
        super().__init__(parent, bg=SECONDAIRE, padx=3, pady=3)
        self.valeur = valeur
        self.commande = commande
        self.boutons = []
        for texte, val, couleur in options:
            b = tk.Label(self, text=texte, font=police(9, True), padx=12, pady=5, cursor="hand2")
            b.pack(side="left", padx=1)
            b.bind("<Button-1>", lambda e, v=val: self.choisir(v))
            self.boutons.append((b, val, couleur))
        self._maj()

    def choisir(self, valeur):
        self.valeur = valeur
        self._maj()
        if self.commande:
            self.commande(valeur)

    def _maj(self):
        for b, val, couleur in self.boutons:
            actif = (val is None and self.valeur is None) or \
                    (val is not None and self.valeur is not None and val == self.valeur
                     and type(val) is type(self.valeur))
            b.config(bg=couleur if actif else SECONDAIRE, fg="white" if actif else TEXTE_DOUX)

    def get(self):
        return self.valeur


class Puces(tk.Frame):
    """Choix multiple sous forme de puces cliquables. choix = [(texte, objet)]."""

    def __init__(self, parent, choix, selection=(), couleur=PRIMAIRE, colonnes=3):
        super().__init__(parent, bg=SURFACE)
        self.couleur = couleur
        self.items = []   # [label, objet, actif]
        for i, (texte, objet) in enumerate(choix):
            lab = tk.Label(self, text=texte, font=police(9), padx=10, pady=5, cursor="hand2",
                           highlightthickness=1)
            lab.grid(row=i // colonnes, column=i % colonnes, sticky="w", padx=(0, 6), pady=3)
            item = [lab, objet, objet in selection]
            lab.bind("<Button-1>", lambda e, it=item: self._basculer(it))
            self.items.append(item)
            self._peindre(item)

    def _peindre(self, item):
        lab, _, actif = item
        if actif:
            lab.config(bg=self.couleur, fg="white", highlightbackground=self.couleur,
                       text="✓ " + lab.cget("text").lstrip("✓ "))
        else:
            lab.config(bg=SURFACE, fg=TEXTE, highlightbackground=BORDER,
                       text=lab.cget("text").lstrip("✓ "))

    def _basculer(self, item):
        item[2] = not item[2]
        self._peindre(item)

    def get(self):
        choisis = [obj for _, obj, actif in self.items if actif]
        return choisis or None


class EntreeIndice(ttk.Entry):
    """Champ texte qui affiche en gris la valeur par défaut tant qu'il est vide."""

    def __init__(self, parent, valeur="", indice="", width=38):
        self._var = tk.StringVar()
        super().__init__(parent, textvariable=self._var, width=width)
        self._indice = indice
        self._vide = False
        self.bind("<FocusIn>", self._entrer)
        self.bind("<FocusOut>", self._sortir)
        if valeur:
            self._var.set(valeur)
        else:
            self._montrer_indice()

    def _montrer_indice(self):
        if self._indice:
            self._vide = True
            self._var.set(self._indice)
            self.configure(foreground=GRIS)

    def _entrer(self, _e=None):
        if self._vide:
            self._vide = False
            self._var.set("")
            self.configure(foreground=TEXTE)

    def _sortir(self, _e=None):
        if not self._var.get().strip():
            self._montrer_indice()

    def get(self):
        return "" if self._vide else self._var.get()


def activer_molette(canvas):
    """Fait défiler le canvas à la molette quand la souris est dessus."""
    def roue(ev):
        if ev.num == 4:
            canvas.yview_scroll(-1, "units")
        elif ev.num == 5:
            canvas.yview_scroll(1, "units")
        else:
            canvas.yview_scroll(int(-ev.delta / 120), "units")

    def entrer(_e):
        canvas.bind_all("<MouseWheel>", roue)
        canvas.bind_all("<Button-4>", roue)
        canvas.bind_all("<Button-5>", roue)

    def sortir(_e):
        for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            canvas.unbind_all(seq)

    canvas.bind("<Enter>", entrer)
    canvas.bind("<Leave>", sortir)