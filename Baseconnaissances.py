"""
base_connaissances.py
Base de connaissances du service des urgences, stockée dans un fichier JSON.

Chaque instance saisie dans l'interface est enregistrée automatiquement dans
`base_connaissances.json` (à côté de ce fichier) et rechargée au démarrage.

Format du fichier :

    {
      "version": 1,
      "date_modification": "2026-12-16T11:02:31",
      "frames": { "Patient": {"parent": "Personne", "slots": {...}}, ... },
      "instances": [
        {"nom": "Patient_Mansouri", "frame": "Patient",
         "slots": {"nom": "Mansouri", "age": 58,
                   "symptome": [{"$ref": "Douleur_thoracique_1"}],
                   "accompagnant": {"$ref": "Accomp_Mansouri"}}}
      ]
    }

- "frames"    : description des frames (parent, slots, valeurs par défaut). Informatif :
                la structure vient de frames.py, elle n'est pas relue.
- "instances" : seulement les valeurs réellement saisies. Les valeurs par défaut et
                héritées ne sont pas copiées (elles restent calculées par les frames).
- {"$ref": nom} : lien vers une autre instance (médecin, salle, symptômes...).
"""

import json
import os
from datetime import datetime

import frames as fr

NOM_FICHIER = "base_connaissances.json"
CHEMIN = os.path.join(os.path.dirname(os.path.abspath(__file__)), NOM_FICHIER)
VERSION = 1


# ---------------------------------------------------------------------------
#  Écriture
# ---------------------------------------------------------------------------

def _toutes_les_instances():
    resultat = []
    for racine in fr.RACINES:
        resultat.extend(racine.instances())
    return resultat


def _encoder(valeur):
    """Frame -> {"$ref": nom} ; liste -> liste encodée ; le reste tel quel."""
    if isinstance(valeur, fr.Frame):
        if valeur.est_instance and fr.trouver_instance(valeur.nom) is None:
            return None                      # instance supprimée : on ne garde pas le lien
        return {"$ref": valeur.nom}
    if isinstance(valeur, (list, tuple)):
        return [x for x in (_encoder(v) for v in valeur) if x is not None]
    return valeur


def _schema():
    return {
        nom: {
            "parent": frame.parent.nom if frame.parent else None,
            "slots": {
                n: {"defaut": s.defaut,
                    "si_besoin": s.si_besoin is not None,
                    "si_ajout": s.si_ajout is not None}
                for n, s in frame.slots.items()
            },
        }
        for nom, frame in fr.FRAMES.items()
    }


def _instance_en_dict(inst):
    slots = {}
    for nom, slot in inst.slots.items():
        if slot.valeur is None:
            continue
        valeur = _encoder(slot.valeur)
        if valeur is not None:
            slots[nom] = valeur
    return {"nom": inst.nom, "frame": inst.parent.nom, "slots": slots}


def sauvegarder(chemin=None):
    """Écrit toute la base dans le fichier JSON (écriture atomique)."""
    chemin = chemin or CHEMIN
    donnees = {
        "version": VERSION,
        "date_modification": datetime.now().isoformat(timespec="seconds"),
        "frames": _schema(),
        "instances": [_instance_en_dict(i) for i in _toutes_les_instances()],
    }
    temporaire = chemin + ".tmp"
    with open(temporaire, "w", encoding="utf-8") as f:
        json.dump(donnees, f, ensure_ascii=False, indent=2)
    os.replace(temporaire, chemin)      # le fichier n'est jamais à moitié écrit


# ---------------------------------------------------------------------------
#  Lecture
# ---------------------------------------------------------------------------

def _contient_ref(valeur):
    if isinstance(valeur, dict):
        return "$ref" in valeur
    if isinstance(valeur, list):
        return any(_contient_ref(v) for v in valeur)
    return False


def _decoder(valeur, creees):
    if isinstance(valeur, dict) and "$ref" in valeur:
        return creees.get(valeur["$ref"])
    if isinstance(valeur, list):
        return [x for x in (_decoder(v, creees) for v in valeur) if x is not None]
    return valeur


def charger(chemin=None):
    """Recrée les instances du fichier. Renvoie (instances, liste_d_erreurs)."""
    chemin = chemin or CHEMIN
    with open(chemin, encoding="utf-8") as f:
        donnees = json.load(f)

    erreurs = []
    creees = {}
    a_lier = []

    # 1re passe : on crée toutes les instances avec leurs valeurs simples
    for enr in donnees.get("instances", []):
        try:
            classe = fr.FRAMES[enr["frame"]]
            slots = enr.get("slots", {})
            simples = {n: v for n, v in slots.items() if not _contient_ref(v)}
            liens = {n: v for n, v in slots.items() if _contient_ref(v)}
            inst = classe.instancier(enr["nom"], **simples)
            creees[enr["nom"]] = inst
            a_lier.append((inst, liens))
        except (KeyError, ValueError, TypeError) as e:
            erreurs.append(f"{enr.get('nom', '?')} : {e}")

    # 2e passe : on relie les instances entre elles
    for inst, liens in a_lier:
        for nom, brut in liens.items():
            try:
                valeur = _decoder(brut, creees)
                if valeur is not None and valeur != []:
                    inst.set(nom, valeur)
            except (KeyError, ValueError, TypeError) as e:
                erreurs.append(f"{inst.nom}.{nom} : {e}")

    return list(creees.values()), erreurs


def initialiser(chemin=None):
    """Au démarrage : charge la base si elle existe, sinon la crée avec les exemples."""
    chemin = chemin or CHEMIN
    if os.path.exists(chemin):
        try:
            instances, erreurs = charger(chemin)
            for e in erreurs:
                print("[base de connaissances] ignoré :", e)
            return instances
        except (json.JSONDecodeError, OSError) as e:
            copie = chemin + ".invalide"
            os.replace(chemin, copie)
            print(f"[base de connaissances] fichier illisible ({e}), copie gardée dans {copie}")
    instances = fr.creer_exemples()
    sauvegarder(chemin)
    return instances