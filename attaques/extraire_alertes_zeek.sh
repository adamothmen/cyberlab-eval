#!/bin/bash
# Extrait les alertes de Zeek (notice.log) au format commun (D-09)
# et les affiche sur la sortie standard sous forme d'une liste JSON.
#
# Utilisation : ./extraire_alertes_zeek.sh 2026-10-09T09:00:00Z
#   (l'argument = heure de debut de la campagne, format ISO UTC)

# Verifier qu'on a bien recu l'heure de debut
if [ -z "$1" ]; then
    echo "Utilisation : $0 <heure_debut_ISO_UTC>"
    echo "Exemple     : $0 2026-10-09T09:00:00Z"
    exit 1
fi
DEBUT="$1"

# Chemin de notice.log, calcule a partir du dossier du script
# (le script est dans attaques/, donc le projet est le dossier parent)
DOSSIER_SCRIPT="$(cd "$(dirname "$0")" && pwd)"
NOTICE="$DOSSIER_SCRIPT/../logs/zeek/notice.log"

# Si Zeek n'a encore rien ecrit : liste vide
if [ ! -f "$NOTICE" ]; then
    echo "[]"
    exit 0
fi

# -s : lit toutes les lignes et les met dans un seul tableau
# --arg debut : passe l'heure de debut a jq (variable $debut)
# On compare les 19 premiers caracteres (AAAA-MM-JJTHH:MM:SS) :
# au format ISO, l'ordre alphabetique = l'ordre chronologique.
jq -s --arg debut "$DEBUT" '
  [ .[]
    # garder seulement nos notices a nous (CyberLab::...)
    | select((.note // "") | startswith("CyberLab::"))
    # garder seulement celles apres le debut de la campagne
    | select(.ts[0:19] >= $debut[0:19])
    # convertir au format commun
    | {outil: "zeek",
       horodatage: .ts,
       ip_source: .src,
       ip_destination: .dst,
       signature: .note,
       severite: null}
  ]' "$NOTICE"
