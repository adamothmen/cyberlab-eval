// Dashboard CyberLab-Eval - version 0.2
// 1) demande les indicateurs a l'API  2) remplit les cartes  3) dessine les graphiques

const COULEURS = ["#2b6cb0", "#2f855a", "#c05621"]; // suricata, zeek, wazuh

function afficher(valeur, unite) {
  // null (pas de donnees) -> tiret ; sinon : valeur + unite
  return valeur === null ? "—" : valeur + " " + unite;
}

async function chargerIndicateurs() {
  try {
    const reponse = await fetch("/indicateurs");
    if (!reponse.ok) {
      throw new Error("l'API a répondu avec le code " + reponse.status);
    }
    const data = await reponse.json();

    document.getElementById("campagne").textContent = data.campagne;
    document.getElementById("taux-detection").textContent = afficher(data.taux_detection.global, "%");
    document.getElementById("mttd").textContent = afficher(data.mttd_secondes.global, "s");
    document.getElementById("faux-positifs").textContent = afficher(data.taux_faux_positifs.global, "%");
    document.getElementById("non-detectees").textContent =
      data.attaques_non_detectees.length + " / " + data.nb_attaques;

    // NOUVEAU : une seule fonction, appelee 3 fois avec des parametres differents
    dessinerGraphique("graphique-detection", data.taux_detection.par_outil, "Taux de détection (%)", 100);
    dessinerGraphique("graphique-mttd", data.mttd_secondes.par_outil, "MTTD (s)", null);
    dessinerGraphique("graphique-faux-positifs", data.taux_faux_positifs.par_outil, "Faux positifs (%)", 100);
  } catch (erreur) {
    document.getElementById("erreur").textContent =
      "Impossible de charger les indicateurs : " + erreur.message;
  }
}

// NOUVEAU : fonction generale (avant, elle ne dessinait que le taux de detection)
function dessinerGraphique(idCanvas, parOutil, titre, maximum) {
  const axeY = { beginAtZero: true };
  if (maximum !== null) {
    axeY.max = maximum; // pour les pourcentages : axe fixe de 0 a 100
  }

  new Chart(document.getElementById(idCanvas), {
    type: "bar",
    data: {
      labels: Object.keys(parOutil),
      datasets: [{
        label: titre,
        data: Object.values(parOutil),
        backgroundColor: COULEURS,
      }],
    },
    options: {
      scales: { y: axeY },
      plugins: { legend: { display: false } },
    },
  });
}

chargerIndicateurs();