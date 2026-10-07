// Dashboard CyberLab-Eval - version 0.1
// 1) demande les indicateurs a l'API  2) remplit les cartes  3) dessine le graphique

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

    dessinerGraphique(data.taux_detection.par_outil);
  } catch (erreur) {
    document.getElementById("erreur").textContent =
      "Impossible de charger les indicateurs : " + erreur.message;
  }
}

function dessinerGraphique(parOutil) {
  new Chart(document.getElementById("graphique-detection"), {
    type: "bar",
    data: {
      labels: Object.keys(parOutil),
      datasets: [{
        label: "Taux de détection (%)",
        data: Object.values(parOutil),
        backgroundColor: ["#2b6cb0", "#2f855a", "#c05621"],
      }],
    },
    options: {
      scales: { y: { beginAtZero: true, max: 100 } },
      plugins: { legend: { display: false } },
    },
  });
}

chargerIndicateurs();