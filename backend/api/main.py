"""API CyberLab-Eval - squelette (version 0.1, donnees de test)."""
import json
from pathlib import Path

from fastapi import FastAPI

from fastapi.staticfiles import StaticFiles

from backend.moteur.indicateurs import calculer_indicateurs

# Chemin vers le fichier de fausses donnees
RACINE = Path(__file__).resolve().parents[2]
FICHIER_DONNEES = RACINE / "donnees_test" / "campagne_test.json"

# Creation de l'application
app = FastAPI(title="CyberLab-Eval API", version="0.2")

# Le dashboard (fichiers HTML/CSS/JS) est servi par l'API a l'adresse /dashboard/
app.mount("/dashboard", StaticFiles(directory=RACINE / "dashboard", html=True), name="dashboard")


def charger_donnees():
    """Lit le fichier JSON et le renvoie sous forme de dictionnaire Python."""
    with open(FICHIER_DONNEES, encoding="utf-8") as f:
        return json.load(f)


@app.get("/")
def accueil():
    """Verifie que l'API est en marche."""
    return {"message": "API CyberLab-Eval en marche", "version": "0.2"}


@app.get("/attaques")
def liste_attaques():
    """Renvoie la liste des attaques lancees."""
    return charger_donnees()["attaques"]


@app.get("/alertes")
def liste_alertes(outil: str | None = None):
    """Renvoie les alertes, avec un filtre optionnel par outil."""
    alertes = charger_donnees()["alertes"]
    if outil:
        alertes = [a for a in alertes if a["outil"] == outil]
    return alertes


@app.get("/indicateurs")
def indicateurs():
    """Renvoie tous les indicateurs calcules par le moteur d'evaluation."""
    return calculer_indicateurs(charger_donnees())