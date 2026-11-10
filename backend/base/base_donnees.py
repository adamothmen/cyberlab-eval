"""Base SQLite - etape 1 : creation des tables (historique des campagnes)."""
import sqlite3

from backend.moteur.correlation import RACINE

# Le fichier de la base (ignore par Git grace a la regle *.db)
CHEMIN_BASE = RACINE / "backend" / "base" / "cyberlab.db"

# Le schema : le plan des 2 tables, ecrit en SQL
SCHEMA = """
CREATE TABLE IF NOT EXISTS campagnes (
    id                 INTEGER PRIMARY KEY,
    nom                TEXT    NOT NULL UNIQUE,
    scenario           TEXT    NOT NULL,
    nb_attaques        INTEGER NOT NULL,
    nb_alertes         INTEGER NOT NULL,
    taux_detection     REAL,
    mttd_secondes      REAL,
    taux_faux_positifs REAL,
    nb_non_detectees   INTEGER NOT NULL,
    date_calcul        TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS indicateurs_outil (
    id                 INTEGER PRIMARY KEY,
    campagne_id        INTEGER NOT NULL REFERENCES campagnes(id) ON DELETE CASCADE,
    outil              TEXT    NOT NULL,
    taux_detection     REAL,
    mttd_secondes      REAL,
    taux_faux_positifs REAL,
    UNIQUE (campagne_id, outil)
);
"""


def connecter():
    """Ouvre la base. Active TOUJOURS la verification des cles etrangeres."""
    connexion = sqlite3.connect(CHEMIN_BASE)
    connexion.execute("PRAGMA foreign_keys = ON")  # desactive par defaut dans SQLite
    return connexion


def creer_tables():
    """Cree les tables si elles n'existent pas encore (on peut relancer sans risque)."""
    connexion = connecter()
    connexion.executescript(SCHEMA)  # executescript : plusieurs ordres SQL d'un coup
    connexion.commit()               # commit : enregistre vraiment les changements
    connexion.close()

def reinitialiser_base():
    """Supprime les 2 tables puis les recree vides (la base est reconstruite a partir des JSON)."""
    connexion = connecter()
    # D'abord la table "enfant" (elle depend de campagnes par sa cle etrangere), puis le "parent"
    connexion.executescript(
        "DROP TABLE IF EXISTS indicateurs_outil;"
        "DROP TABLE IF EXISTS campagnes;"
    )
    connexion.executescript(SCHEMA)  # recree les tables avec le schema ACTUEL
    connexion.commit()
    connexion.close()

def lire_historique():
    """Campagnes enregistrees (plus ancienne -> plus recente), avec leurs valeurs par outil actif."""
    creer_tables()  # si la base n'existe pas encore : tables vides, pas d'erreur
    connexion = connecter()
    connexion.row_factory = sqlite3.Row  # garder le nom des colonnes
    campagnes = connexion.execute(
        "SELECT id, nom, scenario, nb_attaques, nb_alertes, taux_detection, mttd_secondes, "
        "taux_faux_positifs, nb_non_detectees, date_calcul "
        "FROM campagnes ORDER BY nom"
    ).fetchall()
    lignes_outils = connexion.execute(
        "SELECT campagne_id, outil, taux_detection, mttd_secondes, taux_faux_positifs "
        "FROM indicateurs_outil"
    ).fetchall()
    connexion.close()

    # Ranger les lignes d'outils par campagne : {campagne_id: {outil: {indicateurs}}}
    par_campagne = {}
    for ligne in lignes_outils:
        outils = par_campagne.setdefault(ligne["campagne_id"], {})
        outils[ligne["outil"]] = {
            "taux_detection": ligne["taux_detection"],
            "mttd_secondes": ligne["mttd_secondes"],
            "taux_faux_positifs": ligne["taux_faux_positifs"],
        }

    historique = []
    for ligne in campagnes:
        campagne = dict(ligne)
        identifiant = campagne.pop("id")  # numero interne de la base : inutile pour le dashboard
        campagne["par_outil"] = par_campagne.get(identifiant, {})  # outil absent = inactif
        historique.append(campagne)
    return historique

if __name__ == "__main__":
    creer_tables()

    # Verification : liste des tables presentes dans la base
    connexion = connecter()
    tables = connexion.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name"
    ).fetchall()
    connexion.close()

    print(f"Base : {CHEMIN_BASE}")
    for (nom,) in tables:
        print(f"- table {nom}")