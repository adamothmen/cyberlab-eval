"""API CyberLab-Eval (version 0.9 : choix de la campagne)."""
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles

from backend.moteur.correlation import RACINE, charger_campagne, lister_campagnes
from backend.moteur.indicateurs import calculer_indicateurs

from backend.base.base_donnees import lire_historique

from contextlib import asynccontextmanager

from backend.base.remplir import remplir_base

from fastapi.responses import HTMLResponse

from backend.rapport.generer import construire_html

# Campagne utilisee quand on n'en precise pas
CAMPAGNE_PAR_DEFAUT = "test"

@asynccontextmanager
async def lifespan(app):
    """Au demarrage : reconstruit l'historique (base SQLite) a partir des JSON (D-19)."""
    try:
        nb = remplir_base()
        print(f"Historique reconstruit : {nb} campagne(s) dans la base")
    except Exception as erreur:
        # L'API doit demarrer meme si une campagne pose probleme
        print(f"ATTENTION : historique non reconstruit ({erreur})")
    yield  # <- ici, le serveur tourne et repond aux requetes

app = FastAPI(title="CyberLab-Eval API", version="0.9" , lifespan=lifespan)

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
    return {"message": "API CyberLab-Eval en marche", "version": "0.7"}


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

@app.get("/historique")
def historique():
    """Indicateurs globaux de toutes les campagnes enregistrees dans la base (ordre chronologique)."""
    return lire_historique()

@app.get("/rapport", response_class=HTMLResponse)
def rapport(campagne: str = CAMPAGNE_PAR_DEFAUT):
    """Rapport HTML de la campagne, affiche dans le navigateur (aucun fichier ecrit)."""
    charger_donnees(campagne)  # liste blanche : erreur 404 si la campagne n'existe pas
    return construire_html(campagne)

@app.post("/reconstruire")
def reconstruire():
    """Reconstruit l'historique (base SQLite) a partir des JSON, sans redemarrer le serveur (D-22)."""
    try:
        nb = remplir_base()
    except Exception as erreur:
        # Le dashboard pourra afficher ce message au lieu d'une erreur 500 muette
        raise HTTPException(status_code=500, detail=f"Reconstruction impossible : {erreur}")
    return {"campagnes_enregistrees": nb}