#!/bin/bash
# Lance Zeek en ecoute sur l'interface du reseau du labo (infra_labnet).
# Trouve automatiquement le nom de l'interface br-xxxx (qui peut changer),
# comme le fait lancer_suricata.sh.
# Les logs de Zeek sont ecrits dans le dossier logs/zeek du projet.

# --- 0. Calculer les chemins a partir de l'emplacement de ce script ---
# DOSSIER_SCRIPT = dossier ou se trouve ce fichier (infra/)
# DOSSIER_PROJET = dossier parent (racine du projet cyberlab-eval)
# Comme ca, le script marche depuis n'importe quel dossier.
DOSSIER_SCRIPT="$(cd "$(dirname "$0")" && pwd)"
DOSSIER_PROJET="$(dirname "$DOSSIER_SCRIPT")"

RESEAU="infra_labnet"
ZEEK="/opt/zeek/bin/zeek"
SCRIPT_ZEEK="$DOSSIER_SCRIPT/zeek/cyberlab.zeek"
DOSSIER_LOGS="$DOSSIER_PROJET/logs/zeek"

# --- 1. Recuperer l'identifiant du reseau Docker du labo ---
# On garde seulement les 12 premiers caracteres de l'identifiant.
ID_RESEAU=$(docker network inspect "$RESEAU" --format '{{.Id}}' 2>/dev/null | cut -c1-12)

if [ -z "$ID_RESEAU" ]; then
    echo "ERREUR : le reseau '$RESEAU' n'existe pas (le labo n'est pas lance)."
    echo "Lance d'abord le labo : docker compose -f infra/docker-compose.yml up -d"
    exit 1
fi

# --- 2. Construire le nom de l'interface ---
# Docker nomme l'interface du reseau : br- + les 12 premiers caracteres de l'ID.
INTERFACE="br-$ID_RESEAU"

# --- 3. Verifier que l'interface existe bien sur la VM ---
if ! ip link show "$INTERFACE" > /dev/null 2>&1; then
    echo "ERREUR : l'interface '$INTERFACE' est introuvable."
    echo "Le labo tourne-t-il ? (docker compose -f infra/docker-compose.yml ps)"
    exit 1
fi

# --- 4. Verifier que le script de detection Zeek existe ---
if [ ! -f "$SCRIPT_ZEEK" ]; then
    echo "ERREUR : le script Zeek '$SCRIPT_ZEEK' est introuvable."
    exit 1
fi

# --- 5. Creer le dossier des logs (si besoin) et se placer dedans ---
# Zeek ecrit ses fichiers .log dans le dossier courant,
# donc on se place dans logs/zeek avant de le lancer.
mkdir -p "$DOSSIER_LOGS"
cd "$DOSSIER_LOGS" || exit 1

echo "=================================================="
echo "Reseau labo  : $RESEAU"
echo "Interface    : $INTERFACE"
echo "Script Zeek  : $SCRIPT_ZEEK"
echo "Logs dans    : $DOSSIER_LOGS"
echo "Zeek demarre... (Ctrl+C pour arreter)"
echo "=================================================="

# --- 6. Lancer Zeek ---
# -i <interface> : ecouter le trafic sur cette interface
# -C             : ignorer les erreurs de checksum (frequentes avec Docker)
# local          : charger la configuration locale standard de Zeek
# $SCRIPT_ZEEK   : notre script de detection de scan
sudo "$ZEEK" -i "$INTERFACE" -C local "$SCRIPT_ZEEK"
