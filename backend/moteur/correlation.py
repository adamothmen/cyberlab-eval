"""Moteur d'evaluation - etape 1 : correlation des alertes avec les attaques."""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
DOSSIER_DONNEES = RACINE / "donnees_test"

DOSSIER_CAMPAGNES = DOSSIER_DONNEES / "campagnes"  # une campagne du labo = un dossier (D-18)
DOSSIER_TEST = DOSSIER_DONNEES / "scenario_test"      # nos donnees de test (faux positif + non detectee)


def lister_campagnes():
    """Cherche les campagnes disponibles : {nom: dossier}, la plus recente en premier."""
    campagnes = {}
    if DOSSIER_CAMPAGNES.is_dir():
        # sorted(..., reverse=True) : les noms AAAAMMJJ-HHMMSS se trient comme des dates
        for dossier in sorted(DOSSIER_CAMPAGNES.iterdir(), reverse=True):
            # Une campagne valide contient les DEUX fichiers
            if (dossier / "attaques.json").is_file() and (dossier / "alertes.json").is_file():
                campagnes[dossier.name] = dossier
    campagnes["test"] = DOSSIER_TEST
    return campagnes

# Une alerte doit arriver au plus tard X secondes apres le debut de l'attaque
FENETRE_SECONDES = 120


def lire_heure(texte):
    """Transforme '2026-10-07T13:16:21+0000' en objet datetime (toujours en UTC)."""
    heure = datetime.fromisoformat(texte)
    if heure.tzinfo is None:
        # Heure ecrite sans fuseau : on considere qu'elle est en UTC (decision D-12)
        heure = heure.replace(tzinfo=timezone.utc)
    return heure


def charger_campagne(nom):
    """Lit attaques.json + alertes.json d'une campagne et numerote les alertes (AL-1, AL-2...)."""
    dossier = lister_campagnes()[nom]
    with open(dossier / "attaques.json", encoding="utf-8") as f:
        attaques = json.load(f)
    with open(dossier / "alertes.json", encoding="utf-8") as f:
        alertes = json.load(f)

    for numero, alerte in enumerate(alertes, start=1):
        alerte["id"] = f"AL-{numero}"

    # Outils de detection actifs pendant la campagne (fichier campagne.json, D-25).
    # Fichier absent (ancien format) -> None = inconnu.
    outils_actifs = None
    fichier_campagne = dossier / "campagne.json"
    if fichier_campagne.is_file():
        with open(fichier_campagne, encoding="utf-8") as f:
            outils_actifs = json.load(f)["outils_actifs"]

    return {
        "campagne": nom,
        "attaques": attaques,
        "alertes": alertes,
        "outils_actifs": outils_actifs,
    }


def correspond(alerte, attaque):
    """Renvoie True si l'alerte peut etre reliee a cette attaque."""
    # Regle 1 : memes machines
    if alerte.get("ip_destination") is None:
        # Outil hote (Wazuh lit le log de la cible) : seule l'IP de l'attaquant est connue (D-27)
        if alerte["ip_source"] != attaque["ip_source"]:
            return False
    else:
        # Outil reseau (Suricata, Zeek) : attaquant <-> cible, dans un sens ou dans l'autre
        ips_alerte = {alerte["ip_source"], alerte["ip_destination"]}
        ips_attaque = {attaque["ip_source"], attaque["ip_cible"]}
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
                # Toutes les attaques possibles pour cette alerte (regles 1 et 2)
        candidates = [a for a in donnees["attaques"] if correspond(alerte, a)]

        attaque_trouvee = None
        if candidates:
            # Regle 3 (D-15) : la plus recente deja commencee
            plus_recente = max(candidates, key=lambda a: lire_heure(a["debut"]))
            attaque_trouvee = plus_recente["id_attaque"]
        resultats.append({
            "alerte": alerte["id"],
            "outil": alerte["outil"],
            "horodatage": alerte["horodatage"],
            "attaque": attaque_trouvee,
        })
    return resultats


if __name__ == "__main__":
    for nom in lister_campagnes():
        donnees = charger_campagne(nom)
        print(f"=== Campagne : {donnees['campagne']} ===")
        for r in correler(donnees):
            lien = r["attaque"] or "AUCUNE (faux positif ?)"
            print(f"{r['alerte']} ({r['outil']}) -> {lien}")
        print()