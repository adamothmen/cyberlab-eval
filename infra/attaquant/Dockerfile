# Image de l'attaquant du labo CyberLab-Eval
FROM debian:stable-slim

# Installation des outils d'attaque de base
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    nmap \
    curl \
    iputils-ping \
    hydra \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# L'attaquant reste allumé en attendant qu'on lui donne des ordres
CMD ["sleep", "infinity"]
