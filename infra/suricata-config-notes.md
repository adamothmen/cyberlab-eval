# Configuration Suricata — CyberLab-Eval

Suricata 7.0.3, installé dans la VM (pas dans Docker).
Copie complète de la config : `infra/suricata.yaml`.

## Nos modifications par rapport à la config par défaut

| Réglage | Valeur | Pourquoi |
|---|---|---|
| `HOME_NET` | `[10.10.0.0/24]` | le réseau du labo à surveiller |
| `eve-log` → `use-utc` | `yes` + VM en UTC | horodatages en UTC → MTTD juste |
| Service automatique | désactivé (`systemctl disable`) | on lance Suricata manuellement sur la bonne interface |

## Comment lancer Suricata
./infra/lancer_suricata.sh
Le script trouve automatiquement l'interface du réseau Docker (`br-xxxx`, qui peut changer).

## Fichiers produits par Suricata (dans /var/log/suricata/)
- `eve.json` : tous les événements au format JSON (sert au moteur, après filtrage).
- `fast.log` : résumé lisible des alertes.

## Règles
- Jeu de règles : Emerging Threats Open (~53 000 règles), via `suricata-update`.
