"""
frames.py
Définition des frames du service des urgences.

Hiérarchie (lien "sorte-de" / AKO) :

    Personne
     ├── Accompagnant
     ├── Patient
     ├── Medecin
     └── Infirmier
          ├── Infirmier_Accueil
          └── Infirmier_Specialise
    Symptome
    Salle
    Urgence
     ├── Urgence_Respiratoire
     ├── UrgenceCardiaque
     └── UrgenceTraumatique

Chaque frame possède des slots. Un slot peut avoir :
  - une valeur       (remplie dans une instance)
  - une valeur par défaut
  - un démon "si_besoin"  (calcule la valeur quand on la demande et qu'elle est vide)
  - un démon "si_ajout"   (vérifie / réagit quand on remplit le slot)
Les slots sont hérités des frames parentes.
"""

from datetime import datetime


# ---------------------------------------------------------------------------
#  Classes de base
# ---------------------------------------------------------------------------

class Slot:
    def __init__(self, nom, defaut=None, si_besoin=None, si_ajout=None):
        self.nom = nom
        self.valeur = None
        self.defaut = defaut
        self.si_besoin = si_besoin   # fonction(frame) -> valeur
        self.si_ajout = si_ajout     # fonction(frame, valeur) -> valeur validée


class Frame:
    def __init__(self, nom, parent=None, est_instance=False):
        self.nom = nom
        self.parent = parent
        self.est_instance = est_instance
        self.slots = {}
        self.enfants = []
        if parent is not None:
            parent.enfants.append(self)

    # --- définition ---------------------------------------------------------
    def definir_slot(self, nom, defaut=None, si_besoin=None, si_ajout=None):
        self.slots[nom] = Slot(nom, defaut, si_besoin, si_ajout)
        return self

    # --- recherche d'un slot dans la hiérarchie ------------------------------
    def _trouver_slot(self, nom):
        frame = self
        while frame is not None:
            if nom in frame.slots:
                return frame.slots[nom], frame
            frame = frame.parent
        return None, None

    def tous_les_slots(self):
        """Noms de tous les slots (propres + hérités), du plus général au plus précis."""
        chaine = []
        frame = self
        while frame is not None:
            chaine.insert(0, frame)
            frame = frame.parent
        noms = []
        for f in chaine:
            for n in f.slots:
                if n not in noms:
                    noms.append(n)
        return noms

    # --- lecture -------------------------------------------------------------
    def get_avec_origine(self, nom):
        """Renvoie (valeur, origine) en suivant l'ordre :
        valeur propre -> valeur héritée -> défaut -> démon si_besoin."""
        frame = self
        while frame is not None:
            slot = frame.slots.get(nom)
            if slot is not None and slot.valeur is not None:
                origine = "valeur" if frame is self else f"héritée de {frame.nom}"
                return slot.valeur, origine
            frame = frame.parent

        frame = self
        while frame is not None:
            slot = frame.slots.get(nom)
            if slot is not None and slot.defaut is not None:
                return slot.defaut, f"défaut ({frame.nom})"
            frame = frame.parent

        frame = self
        while frame is not None:
            slot = frame.slots.get(nom)
            if slot is not None and slot.si_besoin is not None:
                valeur = slot.si_besoin(self)
                self.set(nom, valeur)
                return valeur, f"démon si_besoin ({frame.nom})"
            frame = frame.parent

        return None, "vide"

    def get(self, nom):
        return self.get_avec_origine(nom)[0]

    # --- écriture ------------------------------------------------------------
    def set(self, nom, valeur):
        slot_def, _ = self._trouver_slot(nom)
        if slot_def is None:
            raise KeyError(f"Le slot '{nom}' n'existe pas dans la frame {self.nom}")
        if slot_def.si_ajout is not None:
            valeur = slot_def.si_ajout(self, valeur)
        if nom not in self.slots:
            self.slots[nom] = Slot(nom)
        self.slots[nom].valeur = valeur

    def effacer(self, nom):
        """Vide la valeur propre d'un slot (on retombe alors sur l'héritage / le défaut)."""
        if nom in self.slots:
            self.slots[nom].valeur = None

    # --- instanciation -------------------------------------------------------
    def instancier(self, nom_instance, **valeurs):
        if trouver_instance(nom_instance) is not None or nom_instance in FRAMES:
            raise ValueError(f"Le nom '{nom_instance}' existe déjà")
        inst = Frame(nom_instance, parent=self, est_instance=True)
        try:
            for nom, val in valeurs.items():
                inst.set(nom, val)
        except Exception:
            self.enfants.remove(inst)   # on annule la création si une valeur est refusée
            raise
        return inst

    def supprimer(self):
        """Supprime une instance de la hiérarchie."""
        if not self.est_instance:
            raise ValueError("On ne supprime que des instances, pas les frames génériques")
        self.parent.enfants.remove(self)

    def instances(self):
        """Toutes les instances de cette frame et de ses sous-frames."""
        resultat = []
        for enfant in self.enfants:
            if enfant.est_instance:
                resultat.append(enfant)
            else:
                resultat.extend(enfant.instances())
        return resultat

    def est_un(self, nom_frame):
        frame = self
        while frame is not None:
            if frame.nom == nom_frame:
                return True
            frame = frame.parent
        return False

    def __repr__(self):
        return f"<Frame {self.nom}>"

    def __str__(self):
        lignes = [f"{'Instance' if self.est_instance else 'Frame'} : {self.nom}"]
        if self.parent:
            lignes.append(f"  sorte-de : {self.parent.nom}")
        for n in self.tous_les_slots():
            v, o = self.get_avec_origine(n)
            lignes.append(f"  {n:<24} = {afficher_valeur(v)}   [{o}]")
        return "\n".join(lignes)


def afficher_valeur(v):
    """Affichage lisible d'une valeur de slot (une frame affiche son nom)."""
    if isinstance(v, bool):
        return "Oui" if v else "Non"
    if isinstance(v, Frame):
        return v.nom
    if isinstance(v, (list, tuple)):
        return ", ".join(afficher_valeur(x) for x in v)
    return "" if v is None else str(v)


# ---------------------------------------------------------------------------
#  Démons
# ---------------------------------------------------------------------------

def demon_date_actuelle(frame):
    """si_besoin : si la date n'est pas renseignée, on prend maintenant."""
    return datetime.now().strftime("%d/%m/%Y %H:%M")


def _borne(libelle, mini, maxi):
    """Fabrique un démon si_ajout qui vérifie qu'un entier est entre mini et maxi."""
    def verifier(frame, valeur):
        try:
            valeur = int(valeur)
        except (TypeError, ValueError):
            raise ValueError(f"{libelle} : entre un nombre entier")
        if not mini <= valeur <= maxi:
            raise ValueError(f"{libelle} doit être entre {mini} et {maxi}")
        return valeur
    return verifier


verifier_age = _borne("Âge", 0, 120)
verifier_intensite = _borne("L'intensité", 0, 10)
verifier_niveau = _borne("Le niveau de gravité", 1, 5)
verifier_capacite = _borne("La capacité", 1, 50)
verifier_frequence_cardiaque = _borne("La fréquence cardiaque", 20, 300)
verifier_frequence_respiratoire = _borne("La fréquence respiratoire", 4, 80)
verifier_saturation = _borne("La saturation en oxygène", 0, 100)


NIVEAUX_GRAVITE = {
    1: "Vital immédiat",
    2: "Très urgent",
    3: "Urgent",
    4: "Peu urgent",
    5: "Non urgent",
}


# ---------------------------------------------------------------------------
#  Frames génériques (classes)
# ---------------------------------------------------------------------------

# --- Personnes
Personne = Frame("Personne")
Personne.definir_slot("nom")
Personne.definir_slot("prenom")
Personne.definir_slot("age", si_ajout=verifier_age)
Personne.definir_slot("telephone")
Personne.definir_slot("sexe")

Accompagnant = Frame("Accompagnant", parent=Personne)

Patient = Frame("Patient", parent=Personne)
Patient.definir_slot("groupe_sanguin")
Patient.definir_slot("symptome")          # liste d'instances de Symptome
Patient.definir_slot("accompagnant")      # instance d'Accompagnant

Medecin = Frame("Medecin", parent=Personne)
Medecin.definir_slot("matricule")
Medecin.definir_slot("specialite", defaut="Médecine d'urgence")
Medecin.definir_slot("grade")
Medecin.definir_slot("disponibilite", defaut=True)
Medecin.definir_slot("service_affectation", defaut="Urgences")

Infirmier = Frame("Infirmier", parent=Personne)
Infirmier.definir_slot("matricule")
Infirmier.definir_slot("grade")
Infirmier.definir_slot("disponibilite", defaut=True)

Infirmier_Accueil = Frame("Infirmier_Accueil", parent=Infirmier)
Infirmier_Accueil.definir_slot("zone_accueil", defaut="Triage")

Infirmier_Specialise = Frame("Infirmier_Specialise", parent=Infirmier)
Infirmier_Specialise.definir_slot("specialite")
Infirmier_Specialise.definir_slot("service_affectation", defaut="Urgences")
Infirmier_Specialise.definir_slot("medecin_responsable")   # instance de Medecin

# --- Symptôme
Symptome = Frame("Symptome")
Symptome.definir_slot("nom")
Symptome.definir_slot("description")
Symptome.definir_slot("intensite", si_ajout=verifier_intensite)
Symptome.definir_slot("duree")
Symptome.definir_slot("date_apparition", si_besoin=demon_date_actuelle)

# --- Salle
Salle = Frame("Salle")
Salle.definir_slot("numero")
Salle.definir_slot("type_salle", defaut="Box d'examen")   # Déchocage, Box, Observation...
Salle.definir_slot("capacite", defaut=1, si_ajout=verifier_capacite)
Salle.definir_slot("disponibilite", defaut=True)

# --- Urgences
Urgence = Frame("Urgence")
Urgence.definir_slot("patient")
Urgence.definir_slot("medecin")
Urgence.definir_slot("infirmiers")        # liste d'instances d'Infirmier
Urgence.definir_slot("salle")
Urgence.definir_slot("niveau_gravite", defaut=3, si_ajout=verifier_niveau)
Urgence.definir_slot("traitement", defaut="Examen clinique")

Urgence_Respiratoire = Frame("Urgence_Respiratoire", parent=Urgence)
Urgence_Respiratoire.definir_slot("niveau_gravite", defaut=2, si_ajout=verifier_niveau)
Urgence_Respiratoire.definir_slot("traitement", defaut="Oxygénothérapie + aérosol")
Urgence_Respiratoire.definir_slot("frequence_respiratoire", si_ajout=verifier_frequence_respiratoire)
Urgence_Respiratoire.definir_slot("saturation_oxygene", si_ajout=verifier_saturation)
Urgence_Respiratoire.definir_slot("difficulte_respiratoire")

UrgenceCardiaque = Frame("UrgenceCardiaque", parent=Urgence)
UrgenceCardiaque.definir_slot("niveau_gravite", defaut=1, si_ajout=verifier_niveau)
UrgenceCardiaque.definir_slot("traitement", defaut="Aspirine + surveillance scope")
UrgenceCardiaque.definir_slot("frequence_cardiaque", si_ajout=verifier_frequence_cardiaque)
UrgenceCardiaque.definir_slot("tension_arterielle")
UrgenceCardiaque.definir_slot("douleur_thoracique")

UrgenceTraumatique = Frame("UrgenceTraumatique", parent=Urgence)
UrgenceTraumatique.definir_slot("niveau_gravite", defaut=2, si_ajout=verifier_niveau)
UrgenceTraumatique.definir_slot("traitement", defaut="Immobilisation + antalgiques")
UrgenceTraumatique.definir_slot("type_traumatisme")
UrgenceTraumatique.definir_slot("localisation_blessure")
UrgenceTraumatique.definir_slot("gravite_blessure")


# Registre de toutes les frames génériques
FRAMES = {f.nom: f for f in [
    Personne, Accompagnant, Patient, Medecin, Infirmier,
    Infirmier_Accueil, Infirmier_Specialise,
    Symptome, Salle,
    Urgence, Urgence_Respiratoire, UrgenceCardiaque, UrgenceTraumatique,
]}

RACINES = [Personne, Symptome, Salle, Urgence]

# Slots dont la valeur est une autre frame (instance) : slot -> frame attendue
REFERENCES = {
    "patient": "Patient",
    "medecin": "Medecin",
    "salle": "Salle",
    "accompagnant": "Accompagnant",
    "medecin_responsable": "Medecin",
}
# Slots qui contiennent une liste d'instances
LISTES_REFERENCES = {
    "symptome": "Symptome",
    "infirmiers": "Infirmier",
}
# Slots qui contiennent une liste de textes (saisie séparée par des virgules)
LISTES_TEXTE = []
# Slots oui / non
BOOLEENS = ["disponibilite", "difficulte_respiratoire", "douleur_thoracique"]


def trouver_instance(nom):
    for racine in RACINES:
        for inst in racine.instances():
            if inst.nom == nom:
                return inst
    return None


# ---------------------------------------------------------------------------
#  Instances d'exemple
# ---------------------------------------------------------------------------

def creer_exemples():
    """Crée quelques instances pour tester et pour l'affichage."""
    salle_1 = Salle.instancier("Salle_1", numero=1, type_salle="Déchocage", capacite=2)
    salle_3 = Salle.instancier("Salle_3", numero=3)

    dr_benali = Medecin.instancier(
        "Dr_Benali", nom="Benali", prenom="Karim", age=45, sexe="M",
        telephone="0550 12 34 56", matricule="M-1024",
        specialite="Cardiologie", grade="Praticien hospitalier")

    inf_rahmani = Infirmier_Accueil.instancier(
        "Inf_Rahmani", nom="Rahmani", prenom="Sara", age=28, sexe="F",
        matricule="I-2201", grade="Infirmière", zone_accueil="Triage")

    inf_saidi = Infirmier_Specialise.instancier(
        "Inf_Saidi", nom="Saidi", prenom="Amina", age=32, sexe="F",
        matricule="I-2310", grade="Infirmière principale",
        specialite="Cardiologie", medecin_responsable=dr_benali)

    douleur = Symptome.instancier(
        "Douleur_thoracique_1", nom="Douleur thoracique",
        description="Douleur serrante irradiant vers le bras gauche",
        intensite=8, duree="30 min")

    accomp = Accompagnant.instancier(
        "Accomp_Mansouri", nom="Mansouri", prenom="Leila", age=29, sexe="F",
        telephone="0661 98 76 54")

    patient = Patient.instancier(
        "Patient_Mansouri", nom="Mansouri", prenom="Ahmed", age=58, sexe="M",
        groupe_sanguin="A+", symptome=[douleur], accompagnant=accomp)

    urgence = UrgenceCardiaque.instancier(
        "Urgence_1", patient=patient, medecin=dr_benali,
        infirmiers=[inf_saidi, inf_rahmani], salle=salle_1,
        frequence_cardiaque=118, tension_arterielle="160/95", douleur_thoracique=True)

    return [salle_1, salle_3, dr_benali, inf_rahmani, inf_saidi,
            douleur, accomp, patient, urgence]


if __name__ == "__main__":
    for inst in creer_exemples():
        print(inst)
        print()