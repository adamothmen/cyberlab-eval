"""Moteur d'evaluation - etape 2 : taux de detection et MTTD."""


from backend.moteur.correlation import charger_campagne, correler, lire_heure, lister_campagnes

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
    return [a["id_attaque"] for a in donnees["attaques"] if a["id_attaque"] not in detectees]


# NOUVEAU
def delais_detection(donnees, outil=None):
    """Pour chaque attaque detectee : secondes entre son debut et sa PREMIERE alerte."""
    debuts = {a["id_attaque"]: lire_heure(a["debut"]) for a in donnees["attaques"]}
    delais = {}
    for r in correler(donnees):
        if r["attaque"] is None:
            continue
        if outil is not None and r["outil"] != outil:
            continue
        delai = (lire_heure(r["horodatage"]) - debuts[r["attaque"]]).total_seconds()
        # On garde seulement le plus petit delai (= la premiere alerte)
        if r["attaque"] not in delais or delai < delais[r["attaque"]]:
            delais[r["attaque"]] = delai
    return delais


# NOUVEAU
def mttd(donnees, outil=None):
    """Temps moyen de detection en secondes, ou None si aucune attaque detectee."""
    delais = delais_detection(donnees, outil)
    if not delais:
        return None
    return round(sum(delais.values()) / len(delais), 1)

def faux_positifs(donnees, outil=None):
    """Liste des alertes qui ne sont reliees a aucune attaque."""
    return [
        r["alerte"] for r in correler(donnees)
        if r["attaque"] is None and (outil is None or r["outil"] == outil)
    ]


def taux_faux_positifs(donnees, outil=None):
    """Pourcentage d'alertes qui sont des faux positifs, ou None si aucune alerte."""
    alertes = [r for r in correler(donnees) if outil is None or r["outil"] == outil]
    if not alertes:
        return None
    return round(100 * len(faux_positifs(donnees, outil)) / len(alertes), 1)


def calculer_indicateurs(donnees):
    """Regroupe tous les indicateurs dans un seul dictionnaire (utilise par l'API et le rapport)."""
    return {
        "campagne": donnees.get("campagne"),
        "nb_attaques": len(donnees["attaques"]),
        "nb_alertes": len(donnees["alertes"]),
        "taux_detection": {
            "global": taux_detection(donnees),
            "par_outil": {o: taux_detection(donnees, o) for o in OUTILS},
        },
        "mttd_secondes": {
            "global": mttd(donnees),
            "par_outil": {o: mttd(donnees, o) for o in OUTILS},
        },
        "taux_faux_positifs": {
            "global": taux_faux_positifs(donnees),
            "par_outil": {o: taux_faux_positifs(donnees, o) for o in OUTILS},
        },
        "attaques_non_detectees": attaques_non_detectees(donnees),
        "faux_positifs": faux_positifs(donnees),
    }


if __name__ == "__main__":
     for nom in lister_campagnes():
        donnees = charger_campagne(nom)
        print(f"========== Campagne : {nom} ==========")
        print(f"Taux de detection global : {taux_detection(donnees)} %")
        for outil in OUTILS:
            print(f"  - {outil} : {taux_detection(donnees, outil)} %")
        print(f"Attaques non detectees : {attaques_non_detectees(donnees)}")

        print(f"\nDelais par attaque : {delais_detection(donnees)}")
        print(f"MTTD global : {mttd(donnees)} s")
        for outil in OUTILS:
            valeur = mttd(donnees, outil)
            texte = f"{valeur} s" if valeur is not None else "non calculable (aucune detection)"
            print(f"  - {outil} : {texte}")

        print(f"\nFaux positifs : {faux_positifs(donnees)}")
        print(f"Taux de faux positifs global : {taux_faux_positifs(donnees)} %")
        for outil in OUTILS:
            valeur = taux_faux_positifs(donnees, outil)
            texte = f"{valeur} %" if valeur is not None else "non calculable (aucune alerte)"
            print(f"  - {outil} : {texte}")
        print()