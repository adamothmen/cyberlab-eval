# CyberLab-Eval - Regle Zeek : detection de force brute SSH (D-22)
# Alerte quand une IP accumule au moins 5 echecs d'authentification SSH
# vers une meme cible en moins de 60 secondes.

@load base/frameworks/notice
@load base/protocols/ssh

module CyberLab;

export {
    # Nouveau type d'alerte : apparaitra comme "CyberLab::Brute_Force_SSH"
    redef enum Notice::Type += { Brute_Force_SSH };

    # Nombre d'echecs pour declencher l'alerte
    const seuil_echecs_ssh = 5 &redef;
}

# Pour chaque couple (attaquant, cible) : nombre d'echecs SSH.
# Chaque entree est effacee 60 s apres sa creation (= fenetre de temps).
global echecs_ssh: table[addr, addr] of count &create_expire=60sec &default=0;

# Evenement : une tentative d'authentification SSH a eu lieu
event ssh_auth_attempted(c: connection, authenticated: bool)
    {
    # On ne compte que les ECHECS
    if ( authenticated )
        return;

    local attaquant = c$id$orig_h;
    local cible = c$id$resp_h;

    # Un echec de plus pour ce couple
    echecs_ssh[attaquant, cible] += 1;

    # Seuil atteint EXACTEMENT maintenant -> une seule alerte par fenetre
    if ( echecs_ssh[attaquant, cible] == seuil_echecs_ssh )
        NOTICE([$note=Brute_Force_SSH,
                $msg=fmt("Force brute SSH : %s a echoue %d fois sur %s",
                         attaquant, seuil_echecs_ssh, cible),
                $src=attaquant,
                $dst=cible]);
    }
