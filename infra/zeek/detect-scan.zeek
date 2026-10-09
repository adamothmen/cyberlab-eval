# CyberLab-Eval - Regle Zeek : detection de scan de ports (D-22)
# Alerte quand une IP touche au moins 20 ports FERMES differents
# d'une meme cible en moins de 20 secondes.

@load base/frameworks/notice

module CyberLab;

export {
    # Nouveau type d'alerte : il apparaitra comme "CyberLab::Scan_Ports"
    redef enum Notice::Type += { Scan_Ports };

    # Nombre de ports fermes differents pour declencher l'alerte
    const seuil_ports = 20 &redef;
}

# Pour chaque couple (attaquant, cible) : la liste des ports fermes touches.
# Chaque entree est effacee 20 s apres sa creation (= fenetre de temps).
global ports_refuses: table[addr, addr] of set[port] &create_expire=20sec;

# Evenement : une connexion a ete refusee (port ferme -> etat REJ)
event connection_rejected(c: connection)
    {
    local attaquant = c$id$orig_h;
    local cible = c$id$resp_h;
    local port_vise = c$id$resp_p;

    # Premiere connexion refusee pour ce couple : on cree une liste vide
    if ( [attaquant, cible] !in ports_refuses )
        ports_refuses[attaquant, cible] = set();

    # On ajoute le port (un set ne garde pas les doublons)
    add ports_refuses[attaquant, cible][port_vise];

    # Seuil atteint EXACTEMENT maintenant -> une seule alerte par fenetre
    if ( |ports_refuses[attaquant, cible]| == seuil_ports )
        NOTICE([$note=Scan_Ports,
                $msg=fmt("Scan de ports : %s a touche %d ports fermes de %s",
                         attaquant, seuil_ports, cible),
                $src=attaquant,
                $dst=cible]);
    }
