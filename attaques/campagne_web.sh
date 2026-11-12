#!/bin/bash
# Campagne de test : une injection SQL (attaque web), puis extraction des alertes (Suricata + Zeek + Wazuh).
# PREREQUIS : Suricata (./infra/lancer_suricata.sh) et Zeek (./infra/lancer_zeek.sh) dans 2 terminaux ;
#             Wazuh tourne en service (sudo systemctl start wazuh-manager).

# --- Parametres ---
FICHIER_ATTAQUES="donnees_test/attaques.json"

echo "=================================================="
echo "   CAMPAGNE DE TEST — CyberLab-Eval"
echo "   Scenario : INJECTION SQL (attaque web)"
echo "=================================================="
echo "Attaque prevue : 1 (injection SQL)"
echo ""

# Liste des outils de detection qui tournent (pour campagne.json)
OUTILS_ACTIFS=()

# Verifier que les 3 outils de detection tournent (sinon 0 % trompeur)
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

echo "Suricata, Zeek et Wazuh sont en ecoute."
echo "Appuie sur Entree pour commencer, ou Ctrl+C pour annuler."
read

# --- Repartir de donnees propres ---
echo "[]" > "$FICHIER_ATTAQUES"
sudo truncate -s 0 /var/log/suricata/eve.json
sudo truncate -s 0 /var/log/suricata/fast.log
echo "Anciennes attaques et alertes effacees. Debut de la campagne."
echo ""

# --- Preparer le dossier date de cette campagne ---
DATE_CAMPAGNE=$(date -u +"%Y%m%d-%H%M%S")
DEBUT_ISO=$(date -u +"%Y-%m-%dT%H:%M:%SZ")   # meme instant, format ISO (filtre Zeek + Wazuh)
DOSSIER_CAMPAGNE="donnees_test/campagnes/$DATE_CAMPAGNE"
mkdir -p "$DOSSIER_CAMPAGNE"
echo "Dossier de cette campagne : $DOSSIER_CAMPAGNE"
echo ""

# --- Lancer l'attaque ---
echo "########## INJECTION SQL (attaque web) ##########"
./attaques/attaque_web.sh

# --- Laisser les outils finir d'ecrire, puis extraire ---
echo ""
echo ">>> Attente de 10 s pour laisser les outils ecrire leurs dernieres alertes..."
sleep 10

echo ""
echo "########## EXTRACTION DES ALERTES ##########"
./attaques/extraire_alertes.sh

# Alertes Zeek (notice.log) depuis le debut de la campagne, format D-09
./attaques/extraire_alertes_zeek.sh "$DEBUT_ISO" > donnees_test/alertes_zeek.json

# Alertes Wazuh (alerts.json, regle 5763) depuis le debut de la campagne, format D-09
./attaques/extraire_alertes_wazuh.sh "$DEBUT_ISO" > donnees_test/alertes_wazuh.json

# Fusion Suricata + Zeek + Wazuh dans un seul alertes.json, trie par heure
jq -s 'add | sort_by(.horodatage)' donnees_test/alertes.json donnees_test/alertes_zeek.json donnees_test/alertes_wazuh.json > donnees_test/alertes_fusion.json
mv donnees_test/alertes_fusion.json donnees_test/alertes.json
rm donnees_test/alertes_zeek.json donnees_test/alertes_wazuh.json

# --- Ranger les fichiers produits dans le dossier date ---
mv "$FICHIER_ATTAQUES" "$DOSSIER_CAMPAGNE/attaques.json"
mv donnees_test/alertes.json "$DOSSIER_CAMPAGNE/alertes.json"

# Ecrire la liste des outils actifs (contrat avec la partie B, D-25)
printf '%s\n' "${OUTILS_ACTIFS[@]}" | jq -R . | jq -s '{outils_actifs: .}' > "$DOSSIER_CAMPAGNE/campagne.json"

echo ""
echo "=================================================="
echo "   CAMPAGNE TERMINEE"
echo "=================================================="
echo "Attaques : $(jq 'length' "$DOSSIER_CAMPAGNE/attaques.json")"
echo "Alertes  : $(jq 'length' "$DOSSIER_CAMPAGNE/alertes.json")"
echo "  dont Suricata : $(jq '[.[] | select(.outil=="suricata")] | length' "$DOSSIER_CAMPAGNE/alertes.json")"
echo "  dont Zeek     : $(jq '[.[] | select(.outil=="zeek")] | length' "$DOSSIER_CAMPAGNE/alertes.json")"
echo "  dont Wazuh    : $(jq '[.[] | select(.outil=="wazuh")] | length' "$DOSSIER_CAMPAGNE/alertes.json")"
echo "Resultats de cette campagne : $DOSSIER_CAMPAGNE"
echo "Outils actifs : $(jq -c '.outils_actifs' "$DOSSIER_CAMPAGNE/campagne.json")"
