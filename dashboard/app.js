// Dashboard CyberLab-Eval - version 0.6
// 1) liste des campagnes  2) indicateurs de la campagne choisie  3) cartes + graphiques

const COULEURS = ["#2b6cb0", "#2f855a", "#c05621"]; // suricata, zeek, wazuh

// Les graphiques deja dessines (pour pouvoir les effacer avant de redessiner)
let graphiques = [];

function afficher(valeur, unite) {
  // null (pas de donnees) -> tiret ; sinon : valeur + unite
  return valeur === null ? "—" : valeur + " " + unite;
}

async function chargerCampagnes() {
  try {
    const reponse = await fetch("/campagnes");
    if (!reponse.ok) {
      throw new Error("l'API a répondu avec le code " + reponse.status);
    }
    const campagnes = await reponse.json();

    const liste = document.getElementById("choix-campagne");
    for (const nom of campagnes) {
      const option = document.createElement("option");
      option.value = nom;
      option.textContent = nom;
      liste.appendChild(option);
    }

    // Quand on choisit une autre campagne : on recharge les indicateurs
    liste.addEventListener("change", () => chargerIndicateurs(liste.value));

    chargerIndicateurs(liste.value);
  } catch (erreur) {
    document.getElementById("erreur").textContent =
      "Impossible de charger les campagnes : " + erreur.message;
  }
}

async function chargerIndicateurs(campagne) {
  document.getElementById("lien-rapport").href = "/rapport?campagne=" + encodeURIComponent(campagne);
  document.getElementById("erreur").textContent = "";
  try {
    const reponse = await fetch("/indicateurs?campagne=" + encodeURIComponent(campagne));
    if (!reponse.ok) {
      throw new Error("l'API a répondu avec le code " + reponse.status);
    }
    const data = await reponse.json();
    // Outils actifs (D-25). null = inconnu -> tous les outils consideres comme actifs
    const actifs = data.outils_actifs ?? Object.keys(data.taux_detection.par_outil);
    document.getElementById("outils-actifs").textContent =
      data.outils_actifs === null
        ? "Outils actifs : inconnus (tous considérés comme actifs)"
        : "Outils actifs : " + (data.outils_actifs.join(", ") || "aucun");

    document.getElementById("taux-detection").textContent = afficher(data.taux_detection.global, "%");
    document.getElementById("mttd").textContent = afficher(data.mttd_secondes.global, "s");
    document.getElementById("faux-positifs").textContent = afficher(data.taux_faux_positifs.global, "%");
    document.getElementById("non-detectees").textContent =
      data.attaques_non_detectees.length + " / " + data.nb_attaques;

    // Effacer les anciens graphiques avant d'en dessiner de nouveaux
    graphiques.forEach((g) => g.destroy());
    graphiques = [
      dessinerGraphique("graphique-detection", data.taux_detection.par_outil, "Taux de détection (%)", 100, actifs),
      dessinerGraphique("graphique-mttd", data.mttd_secondes.par_outil, "MTTD (s)", null, actifs),
      dessinerGraphique("graphique-faux-positifs", data.taux_faux_positifs.par_outil, "Faux positifs (%)", 100, actifs),
    ];
  } catch (erreur) {
    document.getElementById("erreur").textContent =
      "Impossible de charger les indicateurs : " + erreur.message;
  }
}

function etiquetteOutil(outil, valeur, actifs) {
  // Nom affiche sous la barre : distingue inactif / pas de donnees / valeur (meme 0)
  if (!actifs.includes(outil)) {
    return outil + " (inactif)";
  }
  if (valeur === null) {
    return outil + " (pas de données)";
  }
  return outil;
}

function dessinerGraphique(idCanvas, parOutil, titre, maximum, actifs) {
  const axeY = { beginAtZero: true };
  if (maximum !== null) {
    axeY.max = maximum; // pour les pourcentages : axe fixe de 0 a 100
  }

  return new Chart(document.getElementById(idCanvas), {
    type: "bar",
    data: {
      labels: Object.keys(parOutil).map((outil) => etiquetteOutil(outil, parOutil[outil], actifs)),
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

// ===== Historique : evolution d'une campagne a l'autre =====

function formaterNom(nom) {
  // "20261008-142340" -> "08/10 14:23" (jour/mois heure:minute, en UTC)
  return `${nom.slice(6, 8)}/${nom.slice(4, 6)} ${nom.slice(9, 11)}:${nom.slice(11, 13)}`;
}

function dessinerCourbe(idCanvas, etiquettes, valeurs, titre, maximum) {
  const options = {
    plugins: {
      title: { display: true, text: titre },
      legend: { display: false },
    },
    scales: { y: { beginAtZero: true } }, // axe a partir de 0 : ne pas exagerer les variations
  };
  if (maximum !== undefined) {
    options.scales.y.max = maximum; // 100 pour les pourcentages
  }
  return new Chart(document.getElementById(idCanvas), {
    type: "line",
    data: {
      labels: etiquettes,
      datasets: [{ data: valeurs, borderColor: "#4a5568", backgroundColor: "#4a5568" }],
    },
    options: options,
  });
}

async function chargerHistorique() {
  try {
    const reponse = await fetch("/historique");
    if (!reponse.ok) {
      throw new Error(`Erreur API /historique : ${reponse.status}`);
    }
    const historique = await reponse.json(); // deja trie de la plus ancienne a la plus recente

    const etiquettes = historique.map((c) => formaterNom(c.nom));
    dessinerCourbe("evolution-detection", etiquettes,
      historique.map((c) => c.taux_detection), "Taux de détection global (%)", 100);
    dessinerCourbe("evolution-mttd", etiquettes,
      historique.map((c) => c.mttd_secondes), "MTTD global (secondes)");
  } catch (erreur) {
    document.getElementById("erreur").textContent = erreur.message;
  }
}


chargerCampagnes();

chargerHistorique();