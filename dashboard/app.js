// Dashboard CyberLab-Eval - version 0.8
// 1) liste des campagnes  2) indicateurs de la campagne choisie  3) cartes + graphiques
// 4) evolution par scenario  5) mise a jour sans redemarrer le serveur

const COULEURS = ["#2b6cb0", "#2f855a", "#c05621"]; // suricata, zeek, wazuh
const OUTILS = ["suricata", "zeek", "wazuh"];       // meme ordre que COULEURS
const NOMS_SCENARIOS = {
  scan_ports: "Scan de ports",
  brute_force_ssh: "Force brute SSH",
  injection_sql: "Injection SQL (web)", // NOUVEAU (D-30)
};

let graphiques = [];          // graphiques par outil (a detruire avant de redessiner)
let historique = [];          // toutes les campagnes enregistrees
let graphiquesEvolution = []; // courbes d'evolution (a detruire avant de redessiner)
let dernieresCampagnes = "";           // derniere liste de campagnes connue (en texte, pour comparer)
const INTERVALLE_SECONDES = 15;        // frequence de verification de l'actualisation automatique

function afficher(valeur, unite) { // (inchangée)
  // null (pas de donnees) -> tiret ; sinon : valeur + unite
  return valeur === null ? "—" : valeur + " " + unite;
}

// MODIFIE : vide puis remplit la liste ; garde la campagne choisie si elle existe encore.
// Les ecouteurs ne sont plus ajoutes ici (voir initialiser()).
async function chargerCampagnes() {
  try {
    const reponse = await fetch("/campagnes");
    if (!reponse.ok) {
      throw new Error("l'API a répondu avec le code " + reponse.status);
    }
    const campagnes = await reponse.json();
    dernieresCampagnes = JSON.stringify(campagnes); // memoriser pour l'actualisation automatique

    const liste = document.getElementById("choix-campagne");
    const choixActuel = liste.value; // "" au tout premier chargement
    liste.replaceChildren();         // vider la liste avant de la remplir (pas de doublons)
    for (const nom of campagnes) {
      const option = document.createElement("option");
      option.value = nom;
      option.textContent = nom;
      liste.appendChild(option);
    }
    // Garder le choix de l'utilisateur ; sinon la 1re (= la plus recente)
    if (campagnes.includes(choixActuel)) {
      liste.value = choixActuel;
    }
    await chargerIndicateurs(liste.value);
  } catch (erreur) {
    document.getElementById("erreur").textContent =
      "Impossible de charger les campagnes : " + erreur.message;
  }
}

async function chargerIndicateurs(campagne) { // (inchangée)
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

function etiquetteOutil(outil, valeur, actifs) { // (inchangée)
  // Nom affiche sous la barre : distingue inactif / pas de donnees / valeur (meme 0)
  if (!actifs.includes(outil)) {
    return outil + " (inactif)";
  }
  if (valeur === null) {
    return outil + " (pas de données)";
  }
  return outil;
}

function dessinerGraphique(idCanvas, parOutil, titre, maximum, actifs) { // (inchangée)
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

// ===== Historique : evolution par scenario =====

function formaterNom(nom) { // (inchangée)
  // "20261008-142340" -> "08/10 14:23" (jour/mois heure:minute, en UTC)
  return `${nom.slice(6, 8)}/${nom.slice(4, 6)} ${nom.slice(9, 11)}:${nom.slice(11, 13)}`;
}

// MODIFIE : vide puis remplit la liste des scenarios ; garde le scenario choisi s'il existe encore
async function chargerHistorique() {
  try {
    const reponse = await fetch("/historique");
    if (!reponse.ok) {
      throw new Error(`Erreur API /historique : ${reponse.status}`);
    }
    historique = await reponse.json(); // deja trie de la plus ancienne a la plus recente

    const scenarios = [...new Set(historique.map((c) => c.scenario))].sort();
    const liste = document.getElementById("choix-scenario");
    const choixActuel = liste.value;
    liste.replaceChildren();
    for (const scenario of scenarios) {
      const option = document.createElement("option");
      option.value = scenario;
      option.textContent = NOMS_SCENARIOS[scenario] ?? scenario; // nom lisible si connu
      liste.appendChild(option);
    }
    if (scenarios.includes(choixActuel)) {
      liste.value = choixActuel;
    }
    dessinerEvolution(liste.value);
  } catch (erreur) {
    document.getElementById("erreur").textContent = erreur.message;
  }
}

// MODIFIE : message quand aucune campagne du scenario n'a de MTTD
function dessinerEvolution(scenario) {
  // On ne compare que des campagnes du MEME scenario
  const campagnes = historique.filter((c) => c.scenario === scenario);
  const etiquettes = campagnes.map((c) => formaterNom(c.nom));

  const aucuneDetection = campagnes.length > 0 && campagnes.every((c) => c.mttd_secondes === null);
  document.getElementById("message-evolution").textContent = aucuneDetection
    ? "Aucune détection pour ce scénario : aucun outil n'a d'alerte, donc pas de MTTD."
    : "";

  graphiquesEvolution.forEach((g) => g.destroy());
  graphiquesEvolution = [
    dessinerCourbesOutils("evolution-detection", campagnes, etiquettes,
      "taux_detection", "Taux de détection (%)", 100),
    dessinerCourbesOutils("evolution-mttd", campagnes, etiquettes,
      "mttd_secondes", "MTTD (secondes)"),
  ];
}

function dessinerCourbesOutils(idCanvas, campagnes, etiquettes, indicateur, titre, maximum) { // (inchangée)
  // Une courbe par outil. Outil inactif (absent de par_outil) -> null -> trou dans la courbe
  const series = OUTILS.map((outil, i) => ({
    label: outil,
    data: campagnes.map((c) => c.par_outil[outil]?.[indicateur] ?? null),
    borderColor: COULEURS[i],
    backgroundColor: COULEURS[i],
  }));
  // Courbe globale (defense complete : 1re alerte de n'importe quel outil), en pointilles
  series.push({
    label: "global",
    data: campagnes.map((c) => c[indicateur]),
    borderColor: "#4a5568",
    backgroundColor: "#4a5568",
    borderDash: [6, 4],
  });

  const options = {
    plugins: { title: { display: true, text: titre } }, // legende affichee (plusieurs courbes)
    scales: { y: { beginAtZero: true } },                 // axe a partir de 0 : pas d'exageration
  };
  if (maximum !== undefined) {
    options.scales.y.max = maximum;
  }
  return new Chart(document.getElementById(idCanvas), {
    type: "line",
    data: {
      labels: etiquettes,
      // On ne dessine pas une courbe qui n'a aucun point
      datasets: series.filter((s) => s.data.some((v) => v !== null)),
    },
    options: options,
  });
}

// ===== Mise a jour sans redemarrer le serveur =====

// NOUVEAU : reconstruit l'historique (POST), puis recharge toute la page de donnees
async function mettreAJour() {
  const bouton = document.getElementById("bouton-maj");
  const etat = document.getElementById("etat-maj");
  bouton.disabled = true; // eviter deux reconstructions en meme temps (double clic)
  etat.textContent = "Mise à jour…";
  try {
    const reponse = await fetch("/reconstruire", { method: "POST" });
    const resultat = await reponse.json();
    if (!reponse.ok) {
      throw new Error(resultat.detail ?? "code " + reponse.status);
    }
    await chargerCampagnes();
    await chargerHistorique();
    etat.textContent =
      `À jour : ${resultat.campagnes_enregistrees} campagne(s) dans l'historique (${new Date().toLocaleTimeString()})`;
  } catch (erreur) {
    etat.textContent = "Échec de la mise à jour : " + erreur.message;
  } finally {
    bouton.disabled = false; // toujours reactiver le bouton, succes ou echec
  }
}

// NOUVEAU : appelee toutes les 15 s ; ne met a jour QUE si la liste des campagnes a change
async function verifierNouveautes() {
  if (!document.getElementById("auto-maj").checked) {
    return; // case decochee : on ne fait rien
  }
  if (document.getElementById("bouton-maj").disabled) {
    return; // une mise a jour est deja en cours : on attend le prochain tour
  }
  try {
    const reponse = await fetch("/campagnes"); // simple lecture (GET)
    if (!reponse.ok) {
      return;
    }
    const campagnes = await reponse.json();
    if (JSON.stringify(campagnes) !== dernieresCampagnes) {
      // Changement detecte : on affichera la campagne la plus recente
      document.getElementById("choix-campagne").value = "";
      await mettreAJour();
    }
  } catch (erreur) {
    // Serveur arrete ou injoignable : on reessaiera au prochain tour, sans message
  }
}

// NOUVEAU : ce qui ne doit etre fait qu'UNE fois (les ecouteurs), puis le 1er chargement
function initialiser() {
  const listeCampagnes = document.getElementById("choix-campagne");
  listeCampagnes.addEventListener("change", () => chargerIndicateurs(listeCampagnes.value));

  const listeScenarios = document.getElementById("choix-scenario");
  listeScenarios.addEventListener("change", () => dessinerEvolution(listeScenarios.value));

  document.getElementById("bouton-maj").addEventListener("click", mettreAJour);

  chargerCampagnes();
  chargerHistorique();
  setInterval(verifierNouveautes, INTERVALLE_SECONDES * 1000); // lance UNE seule fois
}

initialiser();