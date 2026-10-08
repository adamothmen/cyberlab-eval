#!/bin/bash
# Lance une campagne de test : plusieurs attaques espacées, puis extraction des alertes.
# PRÉREQUIS : Suricata doit déjà écouter dans un autre terminal (./infra/lancer_suricata.sh)

# --- Paramètres ---
NB_ATTAQUES=3          # nombre de scans à lancer
PAUSE=30               # secondes entre deux attaques (demande de Rahma : >= 30 s)
FICHIER_ATTAQUES="donnees_test/attaques.json"

echo "=================================================="
echo "   CAMPAGNE DE TEST — CyberLab-Eval"
echo "=================================================="
echo "Attaques prévues : $NB_ATTAQUES (scan de ports)"
echo "Pause entre deux : $PAUSE s"
echo ""
echo "ATTENTION : Suricata doit déjà écouter dans un autre terminal."
echo "Appuie sur Entrée pour commencer, ou Ctrl+C pour annuler."
read

# --- Repartir de données propres ---
echo "[]" > "$FICHIER_ATTAQUES"
sudo truncate -s 0 /var/log/suricata/eve.json
sudo truncate -s 0 /var/log/suricata/fast.log
echo "Anciennes attaques et alertes effacées. Début de la campagne."
echo ""

# --- Préparer le dossier daté de cette campagne ---
# On note l'heure (UTC) juste avant la première attaque : elle sert à nommer
# le dossier, pour garder chaque campagne séparément (plus d'écrasement).
DATE_CAMPAGNE=$(date -u +"%Y%m%d-%H%M%S")
DOSSIER_CAMPAGNE="donnees_test/campagnes/$DATE_CAMPAGNE"
mkdir -p "$DOSSIER_CAMPAGNE"
echo "Dossier de cette campagne : $DOSSIER_CAMPAGNE"
echo ""

# --- Lancer les attaques ---
for i in $(seq 1 "$NB_ATTAQUES"); do
    echo "########## ATTAQUE $i / $NB_ATTAQUES ##########"
    ./attaques/scan_ports.sh

    # Pause entre les attaques, sauf après la dernière
    if [ "$i" -lt "$NB_ATTAQUES" ]; then
        echo ""
        echo ">>> Pause de $PAUSE secondes avant la prochaine attaque..."
        sleep "$PAUSE"
        echo ""
    fi
done

# --- Laisser Suricata finir d'écrire, puis extraire ---
echo ""
echo ">>> Attente de 10 s pour laisser Suricata écrire ses dernières alertes..."
sleep 10

echo ""
echo "########## EXTRACTION DES ALERTES ##########"
./attaques/extraire_alertes.sh

# --- Ranger les fichiers produits dans le dossier daté de la campagne ---
# Les scripts d'attaque et d'extraction écrivent dans un chemin fixe
# (donnees_test/). On déplace les résultats ici, à la fin, sans toucher
# à ces scripts.
mv "$FICHIER_ATTAQUES" "$DOSSIER_CAMPAGNE/attaques.json"
mv donnees_test/alertes.json "$DOSSIER_CAMPAGNE/alertes.json"

echo ""
echo "=================================================="
echo "   CAMPAGNE TERMINÉE"
echo "=================================================="
echo "Attaques : $(jq 'length' "$DOSSIER_CAMPAGNE/attaques.json")"
echo "Alertes  : $(jq 'length' "$DOSSIER_CAMPAGNE/alertes.json")"
echo "Résultats de cette campagne : $DOSSIER_CAMPAGNE"
