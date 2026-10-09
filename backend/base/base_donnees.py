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

def lire_historique():
    """Renvoie les campagnes enregistrees, de la plus ancienne a la plus recente."""
    creer_tables()  # si la base n'existe pas encore : tables vides, pas d'erreur
    connexion = connecter()
    connexion.row_factory = sqlite3.Row  # garder le nom des colonnes
    lignes = connexion.execute(
        "SELECT nom, nb_attaques, nb_alertes, taux_detection, mttd_secondes, "
        "taux_faux_positifs, nb_non_detectees, date_calcul "
        "FROM campagnes ORDER BY nom"
    ).fetchall()
    connexion.close()
    return [dict(ligne) for ligne in lignes]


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