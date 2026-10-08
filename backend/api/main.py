"""API CyberLab-Eval (version 0.4 : choix de la campagne)."""
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles

from backend.moteur.correlation import RACINE, charger_campagne, lister_campagnes
from backend.moteur.indicateurs import calculer_indicateurs

# Campagne utilisee quand on n'en precise pas
CAMPAGNE_PAR_DEFAUT = "test"

app = FastAPI(title="CyberLab-Eval API", version="0.5")

# Le dashboard (fichiers HTML/CSS/JS) est servi par l'API a l'adresse /dashboard/
app.mount("/dashboard", StaticFiles(directory=RACINE / "dashboard", html=True), name="dashboard")


def charger_donnees(campagne):
    """Lit la campagne demandee, ou renvoie une erreur 404 si elle n'existe pas."""
    if campagne not in lister_campagnes():
        raise HTTPException(status_code=404, detail=f"Campagne inconnue : {campagne}")
    return charger_campagne(campagne)


@app.get("/")
def accueil():
    """Verifie que l'API est en marche."""
    return {"message": "API CyberLab-Eval en marche", "version": "0.5"}


@app.get("/campagnes")
def liste_campagnes():
    """Renvoie la liste des campagnes disponibles."""
    return list(lister_campagnes())


@app.get("/attaques")
def liste_attaques(campagne: str = CAMPAGNE_PAR_DEFAUT):
    """Renvoie la liste des attaques lancees."""
    return charger_donnees(campagne)["attaques"]


@app.get("/alertes")
def liste_alertes(campagne: str = CAMPAGNE_PAR_DEFAUT, outil: str | None = None):
    """Renvoie les alertes, avec un filtre optionnel par outil."""
    alertes = charger_donnees(campagne)["alertes"]
    if outil:
        alertes = [a for a in alertes if a["outil"] == outil]
    return alertes


@app.get("/indicateurs")
def indicateurs(campagne: str = CAMPAGNE_PAR_DEFAUT):
    """Renvoie tous les indicateurs calcules par le moteur d'evaluation."""
    return calculer_indicateurs(charger_donnees(campagne))