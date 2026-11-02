# Cible SSH volontairement vulnérable (labo isolé uniquement)
FROM debian:stable-slim

# Installer le serveur SSH
RUN apt-get update && \
    apt-get install -y --no-install-recommends openssh-server && \
    rm -rf /var/lib/apt/lists/*

# Créer un utilisateur de test avec un mot de passe FAIBLE (exprès, pour le labo)
RUN useradd -m -s /bin/bash victime && \
    echo "victime:password123" | chpasswd && \
    mkdir -p /var/run/sshd

# Autoriser la connexion par mot de passe
RUN sed -i 's/#PermitRootLogin.*/PermitRootLogin no/' /etc/ssh/sshd_config && \
    sed -i 's/#PasswordAuthentication.*/PasswordAuthentication yes/' /etc/ssh/sshd_config

# Démarrer le serveur SSH au lancement du conteneur
# -e : ecrire les logs sur la sortie standard (pour que Docker/Wazuh les voient)
CMD ["/usr/sbin/sshd", "-D", "-e"]
