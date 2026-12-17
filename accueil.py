"""
accueil.py
Interface principale (page d'accueil) + visualisation et gestion des frames.
"""

from datetime import datetime
import tkinter as tk
from tkinter import ttk, messagebox

import Baseconnaissances as base
import frames as fr
import theme as th
from reseau import PageReseau


# ---------------------------------------------------------------------------
#  Page d'accueil
# ---------------------------------------------------------------------------

class Accueil(tk.Frame):
    def __init__(self, master):
        super().__init__(master, bg=th.BG)
        self.instances = base.initialiser()
        self.page = None
        self._construire()

    def _construire(self):
        # --- bandeau d'en-tête
        entete = tk.Frame(self, bg=th.SIDEBAR)
        entete.pack(fill="x")
        tk.Label(entete, text="🏥", font=(th.FONT, 40), bg=th.SIDEBAR, fg="white") \
            .pack(pady=(34, 0))
        tk.Label(entete, text="Service des Urgences", font=th.police(28, True),
                 bg=th.SIDEBAR, fg="white").pack(pady=(4, 4))
        tk.Label(entete, text="Représentation des connaissances  ·  Frames  ·  Scripts  ·  Réseau sémantique",
                 font=th.police(11), bg=th.SIDEBAR, fg="#9ca3af").pack(pady=(0, 34))
        tk.Frame(self, bg=th.PRIMAIRE, height=4).pack(fill="x")

        # --- cartes
        zone = tk.Frame(self, bg=th.BG)
        zone.pack(expand=True)

        cartes = tk.Frame(zone, bg=th.BG)
        cartes.pack(pady=(10, 0))
        donnees = [
            ("🗂", "Frames", "Explorer la hiérarchie, créer et modifier des instances.",
             self.ouvrir_frames, th.PRIMAIRE),
            ("🕸", "Réseau sémantique", "Visualiser les relations entre les concepts.",
             self.ouvrir_reseau, "#2563eb"),
            ("📜", "Scripts", "Dérouler le scénario d'une prise en charge.",
             self.bientot, "#7c3aed"),
        ]
        for i, (ico, titre, desc, cmd, accent) in enumerate(donnees):
            carte = th.CarteMenu(cartes, ico, titre, desc, cmd, accent=accent)
            carte.grid(row=0, column=i, padx=12, sticky="n")

        th.BoutonArrondi(zone, "Quitter", self.master.destroy, largeur=200, hauteur=42,
                         couleur=th.SECONDAIRE, survol=th.SECONDAIRE_HOVER,
                         fg=th.TEXTE_DOUX, taille=10).pack(pady=(34, 0))

        tk.Label(self, text="Projet : Frames, scripts et réseaux sémantiques — Service des urgences",
                 font=th.police(9), fg=th.TEXTE_DOUX, bg=th.BG).pack(side="bottom", pady=12)

    def bientot(self):
        messagebox.showinfo("À venir", "Cette partie sera ajoutée dans une prochaine étape.")

    # --- navigation ----------------------------------------------------------
    def ouvrir_frames(self):
        self.pack_forget()
        self.page = PageFrames(self.master, retour=self.revenir)
        self.page.pack(fill="both", expand=True)

    def ouvrir_reseau(self):
        self.pack_forget()
        self.page = PageReseau(self.master, retour=self.revenir)
        self.page.pack(fill="both", expand=True)

    def revenir(self):
        if self.page is not None:
            self.page.destroy()
            self.page = None
        self.pack(fill="both", expand=True)


# ---------------------------------------------------------------------------
#  Page de visualisation des frames (s'affiche dans la fenêtre principale)
# ---------------------------------------------------------------------------

class PageFrames(tk.Frame):
    """Arbre des frames (classes + instances), slots de la frame choisie,
    et boutons pour ajouter / modifier / supprimer des instances."""

    def __init__(self, master, retour):
        super().__init__(master, bg=th.BG)
        self.par_id = {}

        # --- en-tête avec bouton retour
        entete = tk.Frame(self, bg=th.SIDEBAR)
        entete.pack(fill="x")
        th.BoutonRetour(entete, retour).pack(side="left", padx=(16, 8), pady=14)
        tk.Label(entete, text="🗂  Frames du service", font=th.police(16, True),
                 bg=th.SIDEBAR, fg="white").pack(side="left", padx=8)
        self.stats = tk.Label(entete, text="", font=th.police(9), bg=th.SIDEBAR, fg="#9ca3af")
        self.stats.pack(side="right", padx=22)
        tk.Frame(self, bg=th.PRIMAIRE, height=3).pack(fill="x")

        # --- barre d'actions
        barre = ttk.Frame(self)
        barre.pack(fill="x", padx=18, pady=(14, 0))
        ttk.Button(barre, text="＋  Nouvelle instance", style="Primaire.TButton",
                   command=self.ajouter, cursor="hand2").pack(side="left")
        ttk.Button(barre, text="✏  Modifier", command=self.modifier,
                   cursor="hand2").pack(side="left", padx=8)
        ttk.Button(barre, text="🗑  Supprimer", style="Danger.TButton",
                   command=self.supprimer, cursor="hand2").pack(side="left")
        self.statut = tk.Label(barre, text=f"💾  Base : {base.CHEMIN}", font=th.police(9),
                               bg=th.BG, fg=th.TEXTE_DOUX)
        self.statut.pack(side="left", padx=16)
        ttk.Label(barre, text="▣ frame générique    ◆ instance", style="Doux.TLabel") \
            .pack(side="right")

        panneau = ttk.PanedWindow(self, orient="horizontal")
        panneau.pack(fill="both", expand=True, padx=18, pady=14)

        # --- arbre à gauche (carte)
        gauche = tk.Frame(panneau, bg=th.SURFACE, highlightthickness=1,
                          highlightbackground=th.BORDER)
        ttk.Label(gauche, text="Hiérarchie des frames", style="CarteTitre.TLabel") \
            .pack(anchor="w", padx=14, pady=(12, 6))
        self.arbre = ttk.Treeview(gauche, show="tree", selectmode="browse")
        sb_arbre = ttk.Scrollbar(gauche, orient="vertical", command=self.arbre.yview)
        self.arbre.configure(yscrollcommand=sb_arbre.set)
        sb_arbre.pack(side="right", fill="y", padx=(0, 4), pady=(0, 8))
        self.arbre.pack(fill="both", expand=True, padx=(8, 0), pady=(0, 8))
        self.arbre.tag_configure("instance", foreground="#be123c")
        self.arbre.tag_configure("classe", foreground=th.TEXTE)
        panneau.add(gauche, weight=1)

        # --- détail à droite (carte)
        droite = tk.Frame(panneau, bg=th.SURFACE, highlightthickness=1,
                          highlightbackground=th.BORDER)
        tete = tk.Frame(droite, bg=th.SURFACE)
        tete.pack(fill="x", padx=16, pady=(14, 8))
        ligne = tk.Frame(tete, bg=th.SURFACE)
        ligne.pack(fill="x")
        self.titre = tk.Label(ligne, text="Choisis une frame", font=th.police(15, True),
                              bg=th.SURFACE, fg=th.TEXTE)
        self.titre.pack(side="left")
        self.badge = th.Badge(ligne, "")
        self.sous = tk.Label(tete, text="Sélectionne un élément dans la hiérarchie pour voir ses slots.",
                             font=th.police(9), bg=th.SURFACE, fg=th.TEXTE_DOUX)
        self.sous.pack(anchor="w", pady=(2, 0))
        tk.Frame(droite, bg=th.BORDER, height=1).pack(fill="x")

        self.table = ttk.Treeview(droite, columns=("slot", "valeur", "origine"), show="headings",
                                  selectmode="none")
        for col, largeur in (("slot", 170), ("valeur", 300), ("origine", 220)):
            self.table.heading(col, text=col.capitalize(), anchor="w")
            self.table.column(col, width=largeur, anchor="w")
        sb_table = ttk.Scrollbar(droite, orient="vertical", command=self.table.yview)
        self.table.configure(yscrollcommand=sb_table.set)
        sb_table.pack(side="right", fill="y", padx=(0, 4), pady=8)
        self.table.pack(fill="both", expand=True, padx=(8, 0), pady=8)
        self.table.tag_configure("pair", background="#ffffff")
        self.table.tag_configure("impair", background="#f9fafb")
        self.table.tag_configure("propre", foreground=th.SUCCES)
        self.table.tag_configure("heritee", foreground=th.TEXTE_DOUX)
        self.table.tag_configure("defaut", foreground="#2563eb")
        self.table.tag_configure("demon", foreground="#7c3aed")
        panneau.add(droite, weight=3)

        self.rafraichir()
        self.arbre.bind("<<TreeviewSelect>>", self._afficher_slots)

    # --- arbre ---------------------------------------------------------------
    def _reinitialiser_detail(self):
        self.table.delete(*self.table.get_children())
        self.titre.config(text="Choisis une frame")
        self.badge.pack_forget()
        self.sous.config(text="Sélectionne un élément dans la hiérarchie pour voir ses slots.")

    def rafraichir(self, a_selectionner=None):
        self.arbre.delete(*self.arbre.get_children())
        self.par_id.clear()

        def ajouter(frame, parent_id):
            icone = "◆ " if frame.est_instance else "▣ "
            iid = self.arbre.insert(parent_id, "end", text=" " + icone + frame.nom, open=True,
                                    tags=("instance" if frame.est_instance else "classe",))
            self.par_id[iid] = frame
            if frame is a_selectionner:
                self.arbre.selection_set(iid)
                self.arbre.see(iid)
            for enfant in frame.enfants:
                ajouter(enfant, iid)

        for racine in fr.RACINES:
            ajouter(racine, "")
        if a_selectionner is None:
            self._reinitialiser_detail()

        nb_inst = sum(len(r.instances()) for r in fr.RACINES)
        self.stats.config(text=f"{len(fr.FRAMES)} frames  ·  {nb_inst} instances")

    def frame_selectionnee(self):
        selection = self.arbre.selection()
        return self.par_id[selection[0]] if selection else None

    @staticmethod
    def _tag_origine(origine):
        if origine.startswith("valeur"):
            return "propre"
        if origine.startswith("démon"):
            return "demon"
        if origine.startswith("défaut"):
            return "defaut"
        return "heritee"

    def _afficher_slots(self, _event=None):
        frame = self.frame_selectionnee()
        if frame is None:
            return
        slots = frame.tous_les_slots()
        self.titre.config(text=frame.nom)
        if frame.est_instance:
            self.badge.config(text="INSTANCE", bg=th.PRIMAIRE, fg="white")
        else:
            self.badge.config(text="FRAME GÉNÉRIQUE", bg=th.SECONDAIRE, fg=th.TEXTE_DOUX)
        self.badge.pack(side="left", padx=12)
        parent = f"sorte-de : {frame.parent.nom}   ·   " if frame.parent else ""
        self.sous.config(text=f"{parent}{len(slots)} slots")

        self.table.delete(*self.table.get_children())
        for i, nom in enumerate(slots):
            if frame.est_instance:
                valeur, origine = frame.get_avec_origine(nom)
            else:
                # Pour une classe, on n'exécute pas les démons : on montre la définition
                slot, source = frame._trouver_slot(nom)
                if slot.defaut is not None:
                    valeur, origine = slot.defaut, f"défaut ({source.nom})"
                elif slot.si_besoin is not None:
                    valeur, origine = "(calculée)", f"démon si_besoin ({source.nom})"
                else:
                    valeur, origine = "", "vide"
                if source is not frame:
                    origine += " — hérité"
            if isinstance(valeur, bool):
                valeur = "Oui" if valeur else "Non"
            fond = "pair" if i % 2 == 0 else "impair"
            self.table.insert("", "end", values=(nom, fr.afficher_valeur(valeur), origine),
                              tags=(fond, self._tag_origine(origine)))

    # --- actions -------------------------------------------------------------
    def sauver(self):
        """Écrit la base de connaissances (JSON) après chaque changement."""
        try:
            base.sauvegarder()
            self.statut.config(
                text=f"💾  Enregistré à {datetime.now():%H:%M:%S}  ·  {base.CHEMIN}",
                fg=th.SUCCES)
        except Exception as e:   # on affiche toute erreur au lieu de l'avaler
            self.statut.config(text="⚠  Sauvegarde impossible", fg=th.DANGER)
            messagebox.showerror("Base de connaissances",
                                 f"L'instance n'a pas pu être enregistrée dans\n{base.CHEMIN}\n\n{e}",
                                 parent=self.winfo_toplevel())

    def ajouter(self):
        frame = self.frame_selectionnee()
        if frame is None or frame.est_instance:
            messagebox.showwarning("Nouvelle instance",
                                   "Sélectionne d'abord une frame générique (▣), par exemple Medecin.",
                                   parent=self.winfo_toplevel())
            return
        FormulaireInstance(self, frame)

    def modifier(self):
        frame = self.frame_selectionnee()
        if frame is None or not frame.est_instance:
            messagebox.showwarning("Modifier", "Sélectionne d'abord une instance (◆).",
                                   parent=self.winfo_toplevel())
            return
        FormulaireInstance(self, frame.parent, instance=frame)

    def supprimer(self):
        frame = self.frame_selectionnee()
        if frame is None or not frame.est_instance:
            messagebox.showwarning("Supprimer", "Sélectionne d'abord une instance (◆).",
                                   parent=self.winfo_toplevel())
            return
        if messagebox.askyesno("Supprimer", f"Supprimer l'instance {frame.nom} ?",
                               parent=self.winfo_toplevel()):
            frame.supprimer()
            self.sauver()
            self.rafraichir()


# ---------------------------------------------------------------------------
#  Formulaire de création / modification d'une instance
# ---------------------------------------------------------------------------

ICONES_FRAME = {
    "Personne": "👤", "Patient": "🩺", "Medecin": "👨‍⚕️", "Infirmier": "💉",
    "Infirmier_Accueil": "🛎", "Infirmier_Specialise": "💉", "Accompagnant": "🤝",
    "Symptome": "🌡", "Salle": "🚪", "Urgence": "🚨", "UrgenceCardiaque": "❤",
    "Urgence_Respiratoire": "🫁", "UrgenceTraumatique": "🦴",
}


def _joli(nom):
    return nom.replace("_", " ").capitalize()


class FormulaireInstance(tk.Toplevel):
    def __init__(self, page, classe, instance=None):
        super().__init__(page, bg=th.BG)
        self.fenetre_frames = page
        self.classe = classe
        self.instance = instance
        self.champs = {}      # nom du slot -> fonction qui renvoie la valeur saisie (ou None)

        action = "Modifier" if instance else "Nouvelle instance"
        nom_affiche = instance.nom if instance else classe.nom
        self.title(f"{action} — {nom_affiche}")
        self.resizable(False, True)
        self.transient(page.winfo_toplevel())

        # --- en-tête
        entete = tk.Frame(self, bg=th.SIDEBAR)
        entete.pack(fill="x")
        tk.Label(entete, text=ICONES_FRAME.get(classe.nom, "▣"), font=(th.FONT, 26),
                 bg=th.SIDEBAR, fg="white").pack(side="left", padx=(22, 12), pady=14)
        bloc = tk.Frame(entete, bg=th.SIDEBAR)
        bloc.pack(side="left", pady=14)
        tk.Label(bloc, text=f"{action} de {classe.nom}" if not instance else f"Modifier {instance.nom}",
                 font=th.police(14, True), bg=th.SIDEBAR, fg="white").pack(anchor="w")
        tk.Label(bloc, text="Les champs laissés vides prennent la valeur par défaut ou héritée.",
                 font=th.police(9), bg=th.SIDEBAR, fg="#9ca3af").pack(anchor="w")
        tk.Frame(self, bg=th.PRIMAIRE, height=3).pack(fill="x")

        # --- pied : message d'erreur + boutons (toujours visibles)
        pied = tk.Frame(self, bg=th.SURFACE, highlightthickness=1, highlightbackground=th.BORDER)
        pied.pack(side="bottom", fill="x")
        interieur = tk.Frame(pied, bg=th.SURFACE)
        interieur.pack(fill="x", padx=18, pady=12)
        ttk.Button(interieur, text="Annuler", command=self.destroy, cursor="hand2").pack(side="right")
        ttk.Button(interieur, text="Enregistrer", style="Primaire.TButton",
                   command=self.enregistrer, cursor="hand2").pack(side="right", padx=8)
        self.erreur = tk.Label(interieur, text="", font=th.police(9, True), bg=th.SURFACE,
                               fg=th.DANGER, justify="left", wraplength=360)
        self.erreur.pack(side="left")

        # --- zone défilante
        conteneur = tk.Frame(self, bg=th.BG)
        conteneur.pack(fill="both", expand=True)
        canvas = tk.Canvas(conteneur, bg=th.BG, highlightthickness=0, width=640)
        defil = ttk.Scrollbar(conteneur, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=defil.set)
        defil.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        corps = tk.Frame(canvas, bg=th.BG)
        fenetre_id = canvas.create_window((0, 0), window=corps, anchor="nw")
        corps.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda e: canvas.itemconfig(fenetre_id, width=e.width))
        th.activer_molette(canvas)

        # --- carte « identité »
        grille = self._carte(corps, "🏷", "Identité", "Nom unique de l'instance")
        grille_ligne = tk.Frame(grille, bg=th.SURFACE)
        grille_ligne.grid(row=0, column=0, sticky="ew")
        grille.columnconfigure(0, weight=1)
        tk.Label(grille_ligne, text="Nom de l'instance *", font=th.police(10, True),
                 bg=th.SURFACE, fg=th.TEXTE).pack(anchor="w")
        self.nom_var = tk.StringVar(value=instance.nom if instance else self._nom_propose())
        entree_nom = ttk.Entry(grille_ligne, textvariable=self.nom_var)
        entree_nom.pack(fill="x", pady=(4, 0))
        if instance:
            entree_nom.state(["disabled"])

        # --- une carte par frame de la hiérarchie (Personne, Patient, ...)
        sections = {}
        for nom in classe.tous_les_slots():
            _, source = classe._trouver_slot(nom)
            sections.setdefault(source.nom, []).append(nom)

        for source_nom, noms in sections.items():
            herite = source_nom != classe.nom
            sous = f"{len(noms)} champ(s)" + ("  ·  hérité" if herite else "")
            grille = self._carte(corps, ICONES_FRAME.get(source_nom, "▣"),
                                 f"Informations {source_nom}", sous)
            grille.columnconfigure(1, weight=1)
            for ligne, nom in enumerate(noms):
                self._ajouter_ligne(grille, ligne, nom)

        # --- taille de la fenêtre selon le contenu
        self.update_idletasks()
        voulu = (entete.winfo_reqheight() + corps.winfo_reqheight()
                 + pied.winfo_reqheight() + 8)
        hauteur = max(440, min(voulu, self.winfo_screenheight() - 140))
        th.centrer(self, 680, hauteur)
        self.grab_set()
        self.focus_set()

    # --- construction --------------------------------------------------------
    def _carte(self, parent, icone, titre, sous):
        """Crée une carte avec titre, renvoie le frame (grille) où placer les champs."""
        carte = tk.Frame(parent, bg=th.SURFACE, highlightthickness=1,
                         highlightbackground=th.BORDER)
        carte.pack(fill="x", padx=18, pady=(14, 0))
        tete = tk.Frame(carte, bg=th.SURFACE)
        tete.pack(fill="x", padx=18, pady=(14, 10))
        tk.Label(tete, text=icone, font=(th.FONT, 14), bg=th.SELECTION, fg=th.PRIMAIRE,
                 width=3).pack(side="left")
        textes = tk.Frame(tete, bg=th.SURFACE)
        textes.pack(side="left", padx=10)
        tk.Label(textes, text=titre, font=th.police(11, True), bg=th.SURFACE,
                 fg=th.TEXTE).pack(anchor="w")
        tk.Label(textes, text=sous, font=th.police(8), bg=th.SURFACE,
                 fg=th.TEXTE_DOUX).pack(anchor="w")
        tk.Frame(carte, bg=th.BORDER, height=1).pack(fill="x")
        grille = tk.Frame(carte, bg=th.SURFACE)
        grille.pack(fill="x", padx=18, pady=(10, 14))
        return grille

    def _indice(self, nom):
        """Texte d'aide sous le nom du champ (valeur par défaut, démon...)."""
        slot, _ = self.classe._trouver_slot(nom)
        if slot.defaut is not None:
            d = slot.defaut
            if isinstance(d, bool):
                d = "Oui" if d else "Non"
            elif nom == "niveau_gravite":
                d = f"{d} - {fr.NIVEAUX_GRAVITE[d]}"
            else:
                d = fr.afficher_valeur(d)
            return f"Défaut : {d}"
        if slot.si_besoin is not None:
            return "Calculé automatiquement"
        return "Optionnel"

    def _ajouter_ligne(self, grille, ligne, nom):
        etiquette = tk.Frame(grille, bg=th.SURFACE)
        etiquette.grid(row=ligne, column=0, sticky="nw", pady=7, padx=(0, 18))
        tk.Label(etiquette, text=_joli(nom), font=th.police(10, True), bg=th.SURFACE,
                 fg=th.TEXTE).pack(anchor="w")
        tk.Label(etiquette, text=self._indice(nom), font=th.police(8), bg=th.SURFACE,
                 fg=th.TEXTE_DOUX, wraplength=170, justify="left").pack(anchor="w")
        zone = tk.Frame(grille, bg=th.SURFACE)
        zone.grid(row=ligne, column=1, sticky="ew", pady=7)
        zone.columnconfigure(0, weight=1)
        self.champs[nom] = self._creer_champ(zone, nom)

    def _nom_propose(self):
        i = 1
        while fr.trouver_instance(f"{self.classe.nom}_{i}") is not None:
            i += 1
        return f"{self.classe.nom}_{i}"

    def _valeur_propre(self, nom):
        """Valeur remplie directement dans l'instance (pas l'héritée)."""
        if self.instance and nom in self.instance.slots:
            return self.instance.slots[nom].valeur
        return None

    def _creer_champ(self, zone, nom):
        """Crée le widget adapté au slot ; renvoie une fonction qui lit la valeur (None si vide)."""
        actuelle = self._valeur_propre(nom)
        slot, _ = self.classe._trouver_slot(nom)

        # Liste d'instances (ex : symptômes) -> puces à choix multiples
        if nom in fr.LISTES_REFERENCES:
            choix = fr.FRAMES[fr.LISTES_REFERENCES[nom]].instances()
            if not choix:
                tk.Label(zone, text="Aucune instance disponible : crées-en d'abord.",
                         font=th.police(9), bg=th.SURFACE, fg=th.TEXTE_DOUX) \
                    .grid(row=0, column=0, sticky="w")
                return lambda: None
            puces = th.Puces(zone, [(i.nom, i) for i in choix], selection=actuelle or [])
            puces.grid(row=0, column=0, sticky="w")
            return puces.get

        # Référence vers une autre instance (ex : medecin, salle) -> menu déroulant
        if nom in fr.REFERENCES:
            choix = fr.FRAMES[fr.REFERENCES[nom]].instances()
            var = tk.StringVar(value=actuelle.nom if isinstance(actuelle, fr.Frame) else "")
            ttk.Combobox(zone, textvariable=var, state="readonly",
                         values=[""] + [i.nom for i in choix]).grid(row=0, column=0, sticky="ew")
            par_nom = {i.nom: i for i in choix}
            return lambda: par_nom.get(var.get()) if var.get() else None

        # Oui / Non -> sélecteur à trois segments
        if nom in fr.BOOLEENS:
            seg = th.Segmente(zone, [("Par défaut", None, th.GRIS),
                                     ("Oui", True, th.SUCCES),
                                     ("Non", False, th.DANGER)], valeur=actuelle)
            seg.grid(row=0, column=0, sticky="w")
            return seg.get

        # Niveau d'urgence -> pastilles de couleur 1..5
        if nom == "niveau_gravite":
            libelle = tk.Label(zone, text="", font=th.police(9, True), bg=th.SURFACE,
                               fg=th.TEXTE_DOUX)

            def maj(valeur):
                if valeur is None:
                    libelle.config(text="", fg=th.TEXTE_DOUX)
                else:
                    libelle.config(text=fr.NIVEAUX_GRAVITE[valeur], fg=th.NIVEAU_COULEURS[valeur])

            options = [("Défaut", None, th.GRIS)] + \
                      [(str(n), n, th.NIVEAU_COULEURS[n]) for n in fr.NIVEAUX_GRAVITE]
            seg = th.Segmente(zone, options, valeur=actuelle, commande=maj)
            seg.grid(row=0, column=0, sticky="w")
            libelle.grid(row=1, column=0, sticky="w", pady=(4, 0))
            maj(actuelle)
            return seg.get

        # Texte simple (ou liste de textes séparés par des virgules)
        est_liste = nom in fr.LISTES_TEXTE
        if est_liste and isinstance(actuelle, list):
            actuelle = ", ".join(actuelle)
        indice = ""
        if slot.defaut is not None:
            indice = fr.afficher_valeur(slot.defaut)
        elif slot.si_besoin is not None:
            indice = "(calculé automatiquement)"
        entree = th.EntreeIndice(zone, valeur="" if actuelle is None else str(actuelle),
                                 indice=indice)
        entree.grid(row=0, column=0, sticky="ew")
        if est_liste:
            tk.Label(zone, text="Sépare les éléments par des virgules", font=th.police(8),
                     bg=th.SURFACE, fg=th.TEXTE_DOUX).grid(row=1, column=0, sticky="w", pady=(3, 0))

        def lire():
            texte = entree.get().strip()
            if not texte:
                return None
            if est_liste:
                return [t.strip() for t in texte.split(",") if t.strip()]
            return texte
        return lire

    # --- enregistrement ------------------------------------------------------
    def enregistrer(self):
        self.erreur.config(text="")
        valeurs = {nom: lire() for nom, lire in self.champs.items()}
        try:
            if self.instance is None:
                nom_instance = self.nom_var.get().strip().replace(" ", "_")
                if not nom_instance:
                    raise ValueError("Donne un nom à l'instance")
                remplies = {n: v for n, v in valeurs.items() if v is not None}
                inst = self.classe.instancier(nom_instance, **remplies)
            else:
                inst = self.instance
                ancien = {n: s.valeur for n, s in inst.slots.items()}
                try:
                    for nom, v in valeurs.items():
                        if v is None:
                            inst.effacer(nom)
                        else:
                            inst.set(nom, v)
                except Exception:
                    for n, v in ancien.items():   # on remet tout comme avant
                        inst.slots[n].valeur = v
                    raise
        except (ValueError, KeyError) as e:
            self.erreur.config(text="⚠  " + str(e.args[0] if e.args else e))
            return

        page = self.fenetre_frames
        page.sauver()
        self.destroy()
        page.rafraichir(a_selectionner=inst)
        page._afficher_slots()