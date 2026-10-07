"""Moteur d'evaluation - etape 2 : taux de detection."""
import json

from backend.moteur.correlation import FICHIER_DONNEES, correler

OUTILS = ["suricata", "zeek", "wazuh"]


def attaques_detectees(donnees, outil=None):
    """Renvoie l'ensemble des attaques detectees (par un outil precis, ou par n'importe lequel)."""
    detectees = set()
    for r in correler(donnees):
        if r["attaque"] is None:
            continue  # alerte non reliee (faux positif) : on l'ignore ici
        if outil is None or r["outil"] == outil:
            detectees.add(r["attaque"])
    return detectees


def taux_detection(donnees, outil=None):
    """Pourcentage d'attaques detectees."""
    total = len(donnees["attaques"])
    if total == 0:
        return 0.0
    return round(100 * len(attaques_detectees(donnees, outil)) / total, 1)


def attaques_non_detectees(donnees):
    """Liste des attaques qui n'ont declenche aucune alerte."""
    detectees = attaques_detectees(donnees)
    return [a["id"] for a in donnees["attaques"] if a["id"] not in detectees]


if __name__ == "__main__":
    with open(FICHIER_DONNEES, encoding="utf-8") as f:
        donnees = json.load(f)

    print(f"Taux de detection global : {taux_detection(donnees)} %")
    for outil in OUTILS:
        print(f"  - {outil} : {taux_detection(donnees, outil)} %")
    print(f"Attaques non detectees : {attaques_non_detectees(donnees)}")