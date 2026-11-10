"""Rapport automatique : un rapport HTML par campagne (modele Jinja2)."""
from datetime import datetime, timezone
from pathlib import Path
from backend.moteur.indicateurs import OUTILS, calculer_indicateurs, delais_detection, liste_outils_actifs

from jinja2 import Environment, FileSystemLoader

from backend.moteur.correlation import (
    FENETRE_SECONDES, RACINE, charger_campagne, correler, lire_heure, lister_campagnes,
)
from backend.moteur.indicateurs import OUTILS, calculer_indicateurs, delais_detection

DOSSIER_MODELE = Path(__file__).resolve().parent  # le modele est a cote de ce fichier
DOSSIER_RAPPORTS = RACINE / "rapports"            # fichiers generes (ignores par Git)


def formater_heure(texte):
    """'2026-10-08T14:23:40Z' -> '08/10/2026 14:23:40' (UTC)."""
    return lire_heure(texte).strftime("%d/%m/%Y %H:%M:%S")


# autoescape=True : les caracteres dangereux (< > & ") sont neutralises -> protection XSS
environnement = Environment(loader=FileSystemLoader(DOSSIER_MODELE), autoescape=True)
environnement.filters["heure"] = formater_heure  # utilisable dans le modele : {{ x | heure }}


def preparer_rapport(nom):
    """Rassemble tout ce que le rapport affiche (aucun nouveau calcul d'indicateur)."""
    donnees = charger_campagne(nom)
    indicateurs = calculer_indicateurs(donnees)
    correlation = correler(donnees)
    delais = delais_detection(donnees)  # {id_attaque: secondes}, attaques detectees seulement

    # Une ligne par attaque : detectee ? par quels outils ? en combien de temps ?
    attaques = []
    for attaque in donnees["attaques"]:
        outils = sorted({r["outil"] for r in correlation if r["attaque"] == attaque["id_attaque"]})
        delai = delais.get(attaque["id_attaque"])  # None si non detectee
        attaques.append({
            "id": attaque["id_attaque"],
            "scenario": attaque["scenario"],
            "outil_attaque": attaque["outil"],
            "cible": attaque["ip_cible"],
            "debut": attaque["debut"],
            "detectee": len(outils) > 0,
            "delai": None if delai is None else round(delai, 2),
            "outils": ", ".join(outils),
        })

    # Faux positifs : alertes reliees a aucune attaque (regle officielle : correler)
    ids_faux_positifs = {r["alerte"] for r in correlation if r["attaque"] is None}
    faux_positifs = [a for a in donnees["alertes"] if a["id"] in ids_faux_positifs]

    return {
        "campagne": nom,
        "date_generation": datetime.now(timezone.utc).strftime("%d/%m/%Y %H:%M:%S"),
        "debut": min((a["debut"] for a in donnees["attaques"]), key=lire_heure),
        "fin": max((a["fin"] for a in donnees["attaques"]), key=lire_heure),
        "ind": indicateurs,
        "outils": OUTILS,
        "actifs": liste_outils_actifs(donnees),
        "attaques": attaques,
        "faux_positifs": faux_positifs,
        "fenetre": FENETRE_SECONDES,
    }


def construire_html(nom):
    """Remplit le modele avec les donnees de la campagne et renvoie le texte HTML."""
    modele = environnement.get_template("modele_rapport.html")
    return modele.render(**preparer_rapport(nom))  # ** : chaque cle devient une variable du modele


def generer_rapport(nom):
    """Ecrit le rapport dans rapports/rapport-<nom>.html et renvoie son chemin."""
    DOSSIER_RAPPORTS.mkdir(exist_ok=True)
    chemin = DOSSIER_RAPPORTS / f"rapport-{nom}.html"
    chemin.write_text(construire_html(nom), encoding="utf-8")
    return chemin


if __name__ == "__main__":
    for nom in lister_campagnes():
        print(f"Rapport cree : {generer_rapport(nom)}")