"""API CyberLab-Eval (version 0.3 : lit le format officiel attaques.json + alertes.json)."""
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from backend.moteur.correlation import RACINE, charger_campagne
from backend.moteur.indicateurs import calculer_indicateurs

# Campagne affichee par l'API (pour l'instant : nos donnees de test)
CAMPAGNE = "test"

app = FastAPI(title="CyberLab-Eval API", version="0.3")

# Le dashboard (fichiers HTML/CSS/JS) est servi par l'API a l'adresse /dashboard/
app.mount("/dashboard", StaticFiles(directory=RACINE / "dashboard", html=True), name="dashboard")


def charger_donnees():
    """Lit la campagne choisie (attaques + alertes numerotees)."""
    return charger_campagne(CAMPAGNE)


@app.get("/")
def accueil():
    """Verifie que l'API est en marche."""
    return {"message": "API CyberLab-Eval en marche", "version": "0.3"}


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