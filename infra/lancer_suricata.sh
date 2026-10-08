#!/bin/bash
# Lance Suricata en écoute sur l'interface du réseau du labo (infra_labnet).
# Trouve automatiquement le nom de l'interface br-xxxx (qui peut changer).

RESEAU="infra_labnet"
CONFIG="/etc/suricata/suricata.yaml"

# 1. Récupérer l'identifiant du réseau Docker du labo
ID_RESEAU=$(docker network inspect "$RESEAU" --format '{{.Id}}' 2>/dev/null | cut -c1-12)

if [ -z "$ID_RESEAU" ]; then
    echo "ERREUR : le réseau '$RESEAU' n'existe pas."
    echo "Lance d'abord le labo : docker compose -f infra/docker-compose.yml up -d"
    exit 1
fi

# 2. Construire le nom de l'interface
INTERFACE="br-$ID_RESEAU"

# 3. Vérifier que l'interface existe bien sur la VM
if ! ip link show "$INTERFACE" > /dev/null 2>&1; then
    echo "ERREUR : l'interface '$INTERFACE' est introuvable."
    echo "Le labo tourne-t-il ? (docker compose ... ps)"
    exit 1
fi

echo "=================================================="
echo "Réseau labo : $RESEAU"
echo "Interface   : $INTERFACE"
echo "Suricata démarre... (Ctrl+C pour arrêter)"
echo "=================================================="

# 4. Lancer Suricata
sudo suricata -c "$CONFIG" -i "$INTERFACE"
