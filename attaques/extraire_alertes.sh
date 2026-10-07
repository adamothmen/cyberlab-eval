#!/bin/bash
# Extrait les alertes de Suricata (eve.json) vers donnees_test/alertes.json
# au format commun (D-09), lisible par le moteur d'évaluation (Rahma).

EVE="/var/log/suricata/eve.json"
SORTIE="donnees_test/alertes.json"

# Vérifier que le fichier de Suricata existe
if [ ! -f "$EVE" ]; then
    echo "ERREUR : $EVE introuvable. Suricata a-t-il tourné ?"
    exit 1
fi

# Filtrer les alertes et les convertir au format commun
sudo cat "$EVE" \
  | jq -c 'select(.event_type=="alert")
           | {outil:"suricata",
              horodatage:.timestamp,
              ip_source:.src_ip,
              ip_destination:.dest_ip,
              signature:.alert.signature,
              severite:.alert.severity}' \
  | jq -s '.' > "$SORTIE"

NB=$(jq 'length' "$SORTIE")
echo "$NB alerte(s) extraite(s) vers $SORTIE"
