#!/bin/bash
# Le reseau du labo (10.10.0.0/24) ne doit pas joindre le SSH de la VM (D-32).
# Relancable sans risque : la regle n'est ajoutee que si elle n'existe pas deja.
if ! sudo iptables -C INPUT -s 10.10.0.0/24 -p tcp --dport 22 -j REJECT 2>/dev/null; then
  sudo iptables -I INPUT -s 10.10.0.0/24 -p tcp --dport 22 -j REJECT
  echo "Regle ajoutee."
else
  echo "Regle deja presente."
fi
sudo iptables -L INPUT -n --line-numbers | head -3
