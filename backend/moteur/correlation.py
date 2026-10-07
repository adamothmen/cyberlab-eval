"""Moteur d'evaluation - etape 1 : correlation des alertes avec les attaques."""
import json
from datetime import datetime, timedelta
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
FICHIER_DONNEES = RACINE / "donnees_test" / "campagne_test.json"

# Une alerte doit arriver au plus tard X secondes apres le debut de l'attaque
FENETRE_SECONDES = 120


def lire_heure(texte):
    """Transforme '2026-10-05T10:00:04' en objet datetime (pour faire des calculs)."""
    return datetime.fromisoformat(texte)


def correspond(alerte, attaque, attaquant):
    """Renvoie True si l'alerte peut etre reliee a cette attaque."""
    # Regle 1 : memes machines (attaquant <-> cible), dans un sens ou dans l'autre
    ips_alerte = {alerte["ip_source"], alerte["ip_destination"]}
    ips_attaque = {attaquant, attaque["cible"]}
    if ips_alerte != ips_attaque:
        return False

    # Regle 2 : l'alerte arrive pendant la fenetre de temps de l'attaque
    debut = lire_heure(attaque["debut"])
    heure_alerte = lire_heure(alerte["horodatage"])
    fin_fenetre = debut + timedelta(seconds=FENETRE_SECONDES)
    return debut <= heure_alerte <= fin_fenetre


def correler(donnees):
    """Associe chaque alerte a une attaque, ou a None si aucune ne correspond."""
    resultats = []
    for alerte in donnees["alertes"]:
        attaque_trouvee = None
        for attaque in donnees["attaques"]:
            if correspond(alerte, attaque, donnees["attaquant"]):
                attaque_trouvee = attaque["id"]
                break
        resultats.append({
            "alerte": alerte["id"],
            "outil": alerte["outil"],
            "horodatage": alerte["horodatage"],
            "attaque": attaque_trouvee,
        })
    return resultats


if __name__ == "__main__":
    with open(FICHIER_DONNEES, encoding="utf-8") as f:
        donnees = json.load(f)

    for r in correler(donnees):
        lien = r["attaque"] or "AUCUNE (faux positif ?)"
        print(f"{r['alerte']} ({r['outil']}) -> {lien}")