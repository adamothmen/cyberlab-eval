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

def liste_outils_actifs(donnees):
    """Outils actifs pendant la campagne. Inconnu (None) -> tous les outils (ancien comportement)."""
    actifs = donnees.get("outils_actifs")
    if actifs is None:
        return OUTILS
    return actifs


def par_outil(donnees, fonction):
    """Calcule un indicateur pour chaque outil ; None pour un outil inactif."""
    actifs = liste_outils_actifs(donnees)
    return {o: (fonction(donnees, o) if o in actifs else None) for o in OUTILS}


def calculer_indicateurs(donnees):
    """Regroupe tous les indicateurs dans un seul dictionnaire (utilise par l'API et le rapport)."""
    return {
        "campagne": donnees.get("campagne"),
        "outils_actifs": donnees.get("outils_actifs"),  # liste, ou None = inconnu (D-25)
        "nb_attaques": len(donnees["attaques"]),
        "nb_alertes": len(donnees["alertes"]),
        "taux_detection": {
            "global": taux_detection(donnees),
            "par_outil": par_outil(donnees, taux_detection),
        },
        "mttd_secondes": {
            "global": mttd(donnees),
            "par_outil": par_outil(donnees, mttd),
        },
        "taux_faux_positifs": {
            "global": taux_faux_positifs(donnees),
            "par_outil": par_outil(donnees, taux_faux_positifs),
        },
        "attaques_non_detectees": attaques_non_detectees(donnees),
        "faux_positifs": faux_positifs(donnees),
    }


def afficher(valeur, unite, actif, raison):
    """Texte d'un indicateur par outil : inactif / non calculable / valeur."""
    if not actif:
        return "inactif"
    if valeur is None:
        return f"non calculable ({raison})"
    return f"{valeur} {unite}"


if __name__ == "__main__":
    for nom in lister_campagnes():
        donnees = charger_campagne(nom)
        ind = calculer_indicateurs(donnees)
        actifs = liste_outils_actifs(donnees)

        print(f"========== Campagne : {nom} ==========")
        if ind["outils_actifs"] is None:
            print("Outils actifs : inconnus (tous consideres comme actifs)")
        else:
            print(f"Outils actifs : {', '.join(actifs)}")

        print(f"Taux de detection global : {ind['taux_detection']['global']} %")
        for outil in OUTILS:
            valeur = ind["taux_detection"]["par_outil"][outil]
            print(f"  - {outil} : {afficher(valeur, '%', outil in actifs, 'aucune attaque')}")
        print(f"Attaques non detectees : {ind['attaques_non_detectees']}")

        print(f"\nDelais par attaque : {delais_detection(donnees)}")
        print(f"MTTD global : {ind['mttd_secondes']['global']} s")
        for outil in OUTILS:
            valeur = ind["mttd_secondes"]["par_outil"][outil]
            print(f"  - {outil} : {afficher(valeur, 's', outil in actifs, 'aucune detection')}")

        print(f"\nFaux positifs : {ind['faux_positifs']}")
        print(f"Taux de faux positifs global : {ind['taux_faux_positifs']['global']} %")
        for outil in OUTILS:
            valeur = ind["taux_faux_positifs"]["par_outil"][outil]
            print(f"  - {outil} : {afficher(valeur, '%', outil in actifs, 'aucune alerte')}")
        print()