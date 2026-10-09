# CyberLab-Eval - Point d'entree Zeek : reglages + toutes nos regles.
# C'est ce fichier que lancer_zeek.sh donne a Zeek.

# --- Reglages : logs en JSON, heures au format ISO 8601 (UTC) ---
redef LogAscii::use_json = T;
redef LogAscii::json_timestamps = JSON::TS_ISO8601;

# --- Nos regles de detection (D-22) ---
@load ./detect-scan.zeek
@load ./detect-ssh.zeek
