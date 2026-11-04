#!/bin/bash
# Extrait les alertes de Wazuh (alerts.json) au format commun (D-09)
# et les affiche sur la sortie standard sous forme d'une liste JSON.
#
# Utilisation : ./extraire_alertes_wazuh.sh 2026-11-04T20:00:00Z
#   (l'argument = heure de debut de la campagne, format ISO UTC)

# Verifier qu'on a bien recu l'heure de debut
if [ -z "$1" ]; then
    echo "Utilisation : $0 <heure_debut_ISO_UTC>"
    echo "Exemple     : $0 2026-11-04T20:00:00Z"
    exit 1
fi
DEBUT="$1"

# Fichier des alertes de Wazuh (protege : il faut sudo pour le lire)
ALERTES="/var/ossec/logs/alerts/alerts.json"

# Si le fichier n'existe pas ou est vide : liste vide
# (test -s = "le fichier existe et n'est pas vide" ; avec sudo car il est protege)
if ! sudo test -s "$ALERTES"; then
    echo "[]"
    exit 0
fi

# -s : lit toutes les lignes et les met dans un seul tableau
# --arg debut : passe l'heure de debut a jq (variable $debut)
# On compare les 19 premiers caracteres (AAAA-MM-JJTHH:MM:SS) :
# au format ISO, l'ordre alphabetique = l'ordre chronologique.
sudo cat "$ALERTES" | jq -R 'fromjson? // empty' | jq -s --arg debut "$DEBUT" '
  [ .[]
    # garder seulement la regle 5763 (force brute SSH)
    | select(.rule.id == "5763")
    # garder seulement celles apres le debut de la campagne
    | select(.timestamp[0:19] >= $debut[0:19])
    # convertir au format commun
    | {outil: "wazuh",
       horodatage: .timestamp,
       ip_source: .data.srcip,
       ip_destination: null,
       signature: .rule.description,
       severite: .rule.level}
  ]'
