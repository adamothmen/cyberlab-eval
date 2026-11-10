"""Base SQLite : remplir la base avec les indicateurs des campagnes reelles."""
from datetime import datetime, timezone

from backend.base.base_donnees import connecter, reinitialiser_base
from backend.moteur.correlation import charger_campagne, lister_campagnes
from backend.moteur.indicateurs import calculer_indicateurs, liste_outils_actifs

# Donnees fictives : pas dans l'historique (D-19)
CAMPAGNES_EXCLUES = {"test"}


def scenario_campagne(donnees):
    """Scenario d'une campagne = scenarios de ses attaques. Plusieurs -> 'a + b' (tries)."""
    return " + ".join(sorted({a["scenario"] for a in donnees["attaques"]}))


def enregistrer_campagne(connexion, ind, scenario):
    """Ecrit (ou remplace) une campagne et ses lignes d'outils. ind = resultat de calculer_indicateurs()."""
    date_calcul = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    with connexion:  # transaction : tout est enregistre, ou rien
        # 1. Supprimer l'ancienne version (ses lignes d'outils partent avec : ON DELETE CASCADE)
        connexion.execute("DELETE FROM campagnes WHERE nom = ?", (ind["campagne"],))

        # 2. Inserer la ligne de la campagne (valeurs globales + scenario)
        curseur = connexion.execute(
            """INSERT INTO campagnes
               (nom, scenario, nb_attaques, nb_alertes, taux_detection, mttd_secondes,
                taux_faux_positifs, nb_non_detectees, date_calcul)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                ind["campagne"],
                scenario,
                ind["nb_attaques"],
                ind["nb_alertes"],
                ind["taux_detection"]["global"],
                ind["mttd_secondes"]["global"],
                ind["taux_faux_positifs"]["global"],
                len(ind["attaques_non_detectees"]),
                date_calcul,
            ),
        )
        campagne_id = curseur.lastrowid  # numero donne par SQLite a cette campagne

        # 3. Une ligne seulement pour les outils actifs (pas de ligne = outil inactif, D-25)
        for outil in liste_outils_actifs(ind):
            connexion.execute(
                """INSERT INTO indicateurs_outil
                   (campagne_id, outil, taux_detection, mttd_secondes, taux_faux_positifs)
                   VALUES (?, ?, ?, ?, ?)""",
                (
                    campagne_id,
                    outil,
                    ind["taux_detection"]["par_outil"][outil],
                    ind["mttd_secondes"]["par_outil"][outil],
                    ind["taux_faux_positifs"]["par_outil"][outil],
                ),
            )


def remplir_base():
    """Reconstruit ENTIEREMENT la base a partir des JSON. Renvoie le nombre de campagnes."""
    reinitialiser_base()  # tables supprimees puis recreees : schema a jour, aucune campagne fantome
    connexion = connecter()
    noms = [nom for nom in lister_campagnes() if nom not in CAMPAGNES_EXCLUES]
    for nom in noms:
        donnees = charger_campagne(nom)
        indicateurs = calculer_indicateurs(donnees)
        enregistrer_campagne(connexion, indicateurs, scenario_campagne(donnees))
        print(f"Enregistree : {nom}")
    connexion.close()
    return len(noms)


if __name__ == "__main__":
    remplir_base()

    # Verification : relire ce qui est dans la base
    connexion = connecter()
    print("\n--- Table campagnes ---")
    for ligne in connexion.execute(
        "SELECT nom, scenario, taux_detection, mttd_secondes, taux_faux_positifs, nb_non_detectees "
        "FROM campagnes ORDER BY nom"
    ):
        print(ligne)
    nb_lignes_outils = connexion.execute("SELECT COUNT(*) FROM indicateurs_outil").fetchone()[0]
    print(f"\nLignes dans indicateurs_outil : {nb_lignes_outils}")
    connexion.close()