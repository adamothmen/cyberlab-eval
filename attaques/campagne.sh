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

# Liste des outils de detection qui tournent (pour campagne.json)
OUTILS_ACTIFS=()

# Verifier que les 2 outils de detection tournent (sinon 0 % trompeur)
if ! pgrep -f "suricata -c" > /dev/null; then
    echo "ERREUR : Suricata ne tourne pas. Lance ./infra/lancer_suricata.sh dans un autre terminal."
    exit 1
fi
OUTILS_ACTIFS+=("suricata")

if ! pgrep -f "/opt/zeek/bin/zeek" > /dev/null; then
    echo "ERREUR : Zeek ne tourne pas. Lance ./infra/lancer_zeek.sh dans un autre terminal."
    exit 1
fi
OUTILS_ACTIFS+=("zeek")


# Wazuh est un service systeme (pas un terminal) : on verifie avec systemctl
if ! systemctl is-active --quiet wazuh-manager; then
    echo "ERREUR : Wazuh ne tourne pas. Lance : sudo systemctl start wazuh-manager"
    exit 1
fi
OUTILS_ACTIFS+=("wazuh")
echo "Suricata, Zeek et Wazuh sont en écoute."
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
DEBUT_ISO=$(date -u +"%Y-%m-%dT%H:%M:%SZ")   # meme instant, format ISO (filtre des alertes Zeek)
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

# Alertes Zeek (notice.log) depuis le debut de la campagne, au format commun D-09
./attaques/extraire_alertes_zeek.sh "$DEBUT_ISO" > donnees_test/alertes_zeek.json

# Fusion Suricata + Zeek dans un seul alertes.json, trie par heure
jq -s 'add | sort_by(.horodatage)' donnees_test/alertes.json donnees_test/alertes_zeek.json > donnees_test/alertes_fusion.json
mv donnees_test/alertes_fusion.json donnees_test/alertes.json
rm donnees_test/alertes_zeek.json

# --- Ranger les fichiers produits dans le dossier daté de la campagne ---
# Les scripts d'attaque et d'extraction écrivent dans un chemin fixe
# (donnees_test/). On déplace les résultats ici, à la fin, sans toucher
# à ces scripts.
mv "$FICHIER_ATTAQUES" "$DOSSIER_CAMPAGNE/attaques.json"
mv donnees_test/alertes.json "$DOSSIER_CAMPAGNE/alertes.json"
# Ecrire la liste des outils actifs (contrat avec la partie B, D-25)
# jq transforme les elements du tableau bash en liste JSON de minuscules.
printf '%s\n' "${OUTILS_ACTIFS[@]}" | jq -R . | jq -s '{outils_actifs: .}' > "$DOSSIER_CAMPAGNE/campagne.json"
echo ""
echo "=================================================="
echo "   CAMPAGNE TERMINÉE"
echo "=================================================="
echo "Attaques : $(jq 'length' "$DOSSIER_CAMPAGNE/attaques.json")"
echo "Alertes  : $(jq 'length' "$DOSSIER_CAMPAGNE/alertes.json")"
echo "  dont Suricata : $(jq '[.[] | select(.outil=="suricata")] | length' "$DOSSIER_CAMPAGNE/alertes.json")"
echo "  dont Zeek     : $(jq '[.[] | select(.outil=="zeek")] | length' "$DOSSIER_CAMPAGNE/alertes.json")"
echo "Résultats de cette campagne : $DOSSIER_CAMPAGNE"
echo "Outils actifs : $(jq -c '.outils_actifs' "$DOSSIER_CAMPAGNE/campagne.json")"
