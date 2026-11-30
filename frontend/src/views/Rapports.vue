
<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { apiGet, ApiError } from '@/utils/scripts/api'

interface LigneVente {
  id: number
  produit: number
  produit_nom: string
  produit_reference: string
  quantite: number
  prix_unitaire: string | number
  sous_total: string | number
}

interface Vente {
  id: number
  client: string
  date_vente: string
  montant_total: string | number
  paiement: string
  statut: string
  lignes: LigneVente[]
}

interface StatistiquesRapport {
  nombre_ventes: number
  chiffre_affaires: string | number
  nombre_clients: number
  nombre_produits: number
  quantite_stock: number
  total_entrees_stock: number
  total_sorties_stock: number
}

interface RapportDonnees {
  ventes: Vente[]
  produits: unknown[]
  mouvements_stock: unknown[]
  statistiques: StatistiquesRapport
}

const ventes = ref<Vente[]>([])
const statistiquesRapport = ref<StatistiquesRapport>({
  nombre_ventes: 0,
  chiffre_affaires: 0,
  nombre_clients: 0,
  nombre_produits: 0,
  quantite_stock: 0,
  total_entrees_stock: 0,
  total_sorties_stock: 0
})

const chargement = ref(false)
const erreur = ref('')
const derniereActualisation = ref('')
const periode = ref('mois')

const formaterMontant = (montant: string | number) => {
  return Number(montant || 0).toLocaleString('fr-FR', {
    maximumFractionDigits: 0
  }) + ' FCFA'
}

const formaterDate = (date: string) => {
  if (!date) return '-'

  return new Date(date + 'T00:00:00').toLocaleDateString('fr-FR', {
    day: '2-digit',
    month: 'long',
    year: 'numeric'
  })
}

const ventesFiltrees = computed(() => {
  const maintenant = new Date()

  return ventes.value.filter(vente => {
    const dateVente = new Date(vente.date_vente + 'T00:00:00')

    if (periode.value === 'tout') return true

    if (periode.value === 'jour') {
      return dateVente.toDateString() === maintenant.toDateString()
    }

    if (periode.value === 'semaine') {
      const debut = new Date(maintenant)
      debut.setDate(maintenant.getDate() - 6)
      debut.setHours(0, 0, 0, 0)

      return dateVente >= debut && dateVente <= maintenant
    }

    if (periode.value === 'mois') {
      return dateVente.getMonth() === maintenant.getMonth()
        && dateVente.getFullYear() === maintenant.getFullYear()
    }

    if (periode.value === 'annee') {
      return dateVente.getFullYear() === maintenant.getFullYear()
    }

    return true
  })
})

const ventesPayees = computed(() =>
  ventesFiltrees.value.filter(v => v.statut === 'Payée')
)

const chiffreAffaires = computed(() =>
  ventesPayees.value.reduce(
    (total, vente) => total + Number(vente.montant_total || 0),
    0
  )
)

const nombreVentes = computed(() => ventesFiltrees.value.length)

const panierMoyen = computed(() => {
  if (ventesPayees.value.length === 0) return 0
  return chiffreAffaires.value / ventesPayees.value.length
})

const quantiteVendue = computed(() =>
  ventesPayees.value.reduce((total, vente) => {
    return total + (vente.lignes || []).reduce(
      (somme, ligne) => somme + Number(ligne.quantite || 0),
      0
    )
  }, 0)
)

const ventesEnAttente = computed(() =>
  ventesFiltrees.value.filter(v => v.statut === 'En attente').length
)

const ventesAnnulees = computed(() =>
  ventesFiltrees.value.filter(v => v.statut === 'Annulée').length
)

const ventesParJour = computed(() => {
  const jours = []

  for (let i = 6; i >= 0; i--) {
    const date = new Date()
    date.setDate(date.getDate() - i)

    const dateISO = [
      date.getFullYear(),
      String(date.getMonth() + 1).padStart(2, '0'),
      String(date.getDate()).padStart(2, '0')
    ].join('-')

    const montant = ventesPayees.value
      .filter(v => v.date_vente === dateISO)
      .reduce((total, v) => total + Number(v.montant_total || 0), 0)

    jours.push({
      nom: date.toLocaleDateString('fr-FR', { weekday: 'short' }),
      montant
    })
  }

  return jours
})

const maximumJournalier = computed(() =>
  Math.max(...ventesParJour.value.map(j => j.montant), 1)
)

const paiements = computed(() => {
  const modes = ['Espèces', 'Orange Money', 'MTN Money', 'Wave', 'Virement bancaire']

  return modes.map(mode => ({
    nom: mode,
    total: ventesPayees.value
      .filter(v => v.paiement === mode)
      .reduce((total, v) => total + Number(v.montant_total || 0), 0)
  }))
})

const maximumPaiement = computed(() =>
  Math.max(...paiements.value.map(p => p.total), 1)
)

const ventesRecentes = computed(() =>
  [...ventesFiltrees.value]
    .sort((a, b) =>
      new Date(b.date_vente).getTime() - new Date(a.date_vente).getTime()
    )
    .slice(0, 8)
)

async function chargerRapport() {
  chargement.value = true
  erreur.value = ''

  try {
    const resultat = await apiGet<RapportDonnees>('/rapports-donnees/')

    ventes.value = Array.isArray(resultat.ventes)
      ? resultat.ventes
      : []

    if (resultat.statistiques) {
      statistiquesRapport.value = resultat.statistiques
    }

    derniereActualisation.value = new Date().toLocaleTimeString('fr-FR')
  } catch (err) {
    console.error('Erreur chargement rapport :', err)

    if (err instanceof ApiError) {
      erreur.value = `Erreur ${err.status} : impossible de charger les rapports.`
    } else {
      erreur.value = 'Impossible de contacter le serveur.'
    }
  } finally {
    chargement.value = false
  }
}

function imprimerRapport() {
  window.print()
}

onMounted(chargerRapport)
</script>

<template>
  <main class="content">
    <header class="heading">
      <div>
        <h1>Rapports et statistiques</h1>
        <p>Analysez les performances de votre activité commerciale.</p>
      </div>

      <div class="header-actions">
        <select v-model="periode" class="period-select">
          <option value="jour">Aujourd'hui</option>
          <option value="semaine">Cette semaine</option>
          <option value="mois">Ce mois-ci</option>
          <option value="annee">Cette année</option>
          <option value="tout">Toute la période</option>
        </select>

        <button class="btn-refresh" @click="chargerRapport" :disabled="chargement">
          ↻ Actualiser
        </button>

        <button class="btn-print" @click="imprimerRapport">
          Imprimer
        </button>
      </div>
    </header>

    <div v-if="erreur" class="error-message">
      {{ erreur }}
      <button @click="chargerRapport">Réessayer</button>
    </div>

    <div v-if="chargement" class="loading">
      Chargement des rapports...
    </div>

    <template v-else>
      <div class="update-info" v-if="derniereActualisation">
        Dernière actualisation : {{ derniereActualisation }}
      </div>

      <section class="stats-grid">
        <article class="stat-card">
          <div class="stat-icon blue">💰</div>
          <div>
            <p>Chiffre d'affaires</p>
            <h2>{{ formaterMontant(chiffreAffaires) }}</h2>
            <small>Ventes payées</small>
          </div>
        </article>

        <article class="stat-card">
          <div class="stat-icon purple">🛒</div>
          <div>
            <p>Nombre de ventes</p>
            <h2>{{ nombreVentes }}</h2>
            <small>Toutes les ventes</small>
          </div>
        </article>

        <article class="stat-card">
          <div class="stat-icon green">📊</div>
          <div>
            <p>Panier moyen</p>
            <h2>{{ formaterMontant(panierMoyen) }}</h2>
            <small>Ventes payées</small>
          </div>
        </article>

        <article class="stat-card">
          <div class="stat-icon orange">📦</div>
          <div>
            <p>Quantité vendue</p>
            <h2>{{ quantiteVendue }}</h2>
            <small>Produits vendus</small>
          </div>
        </article>
      </section>

      <section class="stats-grid">
        <article class="stat-card">
          <div class="stat-icon purple">🏷️</div>
          <div>
            <p>Produits enregistrés</p>
            <h2>{{ statistiquesRapport.nombre_produits }}</h2>
            <small>Catalogue des produits</small>
          </div>
        </article>

        <article class="stat-card">
          <div class="stat-icon green">📦</div>
          <div>
            <p>Quantité en stock</p>
            <h2>{{ statistiquesRapport.quantite_stock }}</h2>
            <small>Stock actuel</small>
          </div>
        </article>

        <article class="stat-card">
          <div class="stat-icon blue">👥</div>
          <div>
            <p>Clients enregistrés</p>
            <h2>{{ statistiquesRapport.nombre_clients }}</h2>
            <small>Clients ayant effectué une vente</small>
          </div>
        </article>

        <article class="stat-card">
          <div class="stat-icon orange">↗</div>
          <div>
            <p>Entrées de stock</p>
            <h2>{{ statistiquesRapport.total_entrees_stock }}</h2>
            <small>Quantités entrées</small>
          </div>
        </article>
      </section>

      <section class="status-grid">
        <article class="status-card">
          <span class="status-dot paid"></span>
          <div>
            <p>Ventes payées</p>
            <h3>{{ ventesPayees.length }}</h3>
          </div>
        </article>

        <article class="status-card">
          <span class="status-dot pending"></span>
          <div>
            <p>Ventes en attente</p>
            <h3>{{ ventesEnAttente }}</h3>
          </div>
        </article>

        <article class="status-card">
          <span class="status-dot cancelled"></span>
          <div>
            <p>Ventes annulées</p>
            <h3>{{ ventesAnnulees }}</h3>
          </div>
        </article>
      </section>

      <section class="charts-grid">
        <article class="panel">
          <div class="panel-heading">
            <div>
              <h2>Évolution du chiffre d'affaires</h2>
              <p>Les sept derniers jours</p>
            </div>
          </div>

          <div class="chart">
            <div
              v-for="jour in ventesParJour"
              :key="jour.nom"
              class="chart-column"
            >
              <span class="chart-value">
                {{ jour.montant.toLocaleString('fr-FR') }}
              </span>
              <div class="bar-container">
                <div
                  class="bar"
                  :style="{
                    height: (jour.montant / maximumJournalier * 100) + '%'
                  }"
                ></div>
              </div>
              <span class="chart-label">{{ jour.nom }}</span>
            </div>
          </div>
        </article>

        <article class="panel">
          <div class="panel-heading">
            <div>
              <h2>Modes de paiement</h2>
              <p>Répartition des ventes payées</p>
            </div>
          </div>

          <div class="payment-list">
            <div
              v-for="paiement in paiements"
              :key="paiement.nom"
              class="payment-item"
            >
              <div class="payment-info">
                <span>{{ paiement.nom }}</span>
                <strong>{{ formaterMontant(paiement.total) }}</strong>
              </div>

              <div class="progress-track">
                <div
                  class="progress-bar"
                  :style="{
                    width: (paiement.total / maximumPaiement * 100) + '%'
                  }"
                ></div>
              </div>
            </div>
          </div>
        </article>
      </section>

      <section class="panel stock-panel">
        <div class="panel-heading">
          <div>
            <h2>Mouvements de stock</h2>
            <p>Vue globale des mouvements enregistrés</p>
          </div>
        </div>

        <div class="stock-summary">
          <div>
            <span>Entrées de stock</span>
            <strong class="text-green">
              {{ statistiquesRapport.total_entrees_stock }}
            </strong>
          </div>

          <div>
            <span>Sorties de stock</span>
            <strong class="text-red">
              {{ statistiquesRapport.total_sorties_stock }}
            </strong>
          </div>

          <div>
            <span>Stock actuel</span>
            <strong>{{ statistiquesRapport.quantite_stock }}</strong>
          </div>
        </div>
      </section>

      <section class="panel table-panel">
        <div class="panel-heading">
          <div>
            <h2>Dernières ventes</h2>
            <p>Historique des ventes de votre activité</p>
          </div>
          <span class="count-badge">{{ ventesRecentes.length }} ventes</span>
        </div>

        <div class="table-wrapper">
          <table>
            <thead>
              <tr>
                <th>Référence</th>
                <th>Client</th>
                <th>Date</th>
                <th>Montant</th>
                <th>Paiement</th>
                <th>Statut</th>
              </tr>
            </thead>

            <tbody>
              <tr v-for="vente in ventesRecentes" :key="vente.id">
                <td>#{{ vente.id }}</td>
                <td>{{ vente.client }}</td>
                <td>{{ formaterDate(vente.date_vente) }}</td>
                <td class="amount">
                  {{ formaterMontant(vente.montant_total) }}
                </td>
                <td>{{ vente.paiement }}</td>
                <td>
                  <span
                    class="status-badge"
                    :class="{
                      'badge-paid': vente.statut === 'Payée',
                      'badge-pending': vente.statut === 'En attente',
                      'badge-cancelled': vente.statut === 'Annulée'
                    }"
                  >
                    {{ vente.statut }}
                  </span>
                </td>
              </tr>

              <tr v-if="ventesRecentes.length === 0">
                <td colspan="6" class="empty">
                  Aucune vente trouvée pour cette période.
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
    </template>
  </main>
</template>

<style scoped>
.content {
  padding: 25px;
  background: #edf1f8;
  min-height: 100vh;
  color: #17243c;
  font-family: Roboto, Arial, sans-serif;
}

.heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  flex-wrap: wrap;
  margin-bottom: 15px;
}

.heading h1 {
  font-size: 26px;
  margin: 0 0 7px;
  font-weight: 700;
}

.heading p,
.panel-heading p {
  margin: 0;
  color: #8290a5;
  font-size: 13px;
}

.header-actions {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}

.period-select,
.btn-refresh,
.btn-print {
  padding: 11px 15px;
  border: 1px solid #dce3ed;
  border-radius: 8px;
  background: white;
  color: #263b59;
  cursor: pointer;
  font-size: 13px;
}

.btn-refresh {
  background: #0875ff;
  color: white;
  border: none;
}

.btn-print {
  background: #17243c;
  color: white;
  border: none;
}

button:disabled {
  opacity: .6;
  cursor: not-allowed;
}

.update-info {
  text-align: right;
  color: #8491a5;
  font-size: 11px;
  margin: 10px 0;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
  margin-bottom: 18px;
}

.stat-card {
  display: flex;
  align-items: center;
  gap: 15px;
  padding: 20px;
  background: white;
  border-radius: 12px;
  box-shadow: 0 3px 12px rgba(25, 45, 75, .04);
  min-width: 0;
}

.stat-icon {
  width: 45px;
  height: 45px;
  flex-shrink: 0;
  display: grid;
  place-items: center;
  border-radius: 12px;
  font-size: 21px;
}

.blue {
  background: #e5f0ff;
}

.purple {
  background: #f0eaff;
}

.green {
  background: #e3f8ee;
}

.orange {
  background: #fff0df;
}

.stat-card p {
  margin: 0 0 7px;
  font-size: 12px;
  color: #8290a5;
}

.stat-card h2 {
  margin: 0 0 5px;
  font-size: 20px;
  overflow-wrap: anywhere;
}

.stat-card small {
  color: #a0aabc;
  font-size: 11px;
}

.status-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 15px;
  margin-bottom: 20px;
}

.status-card {
  background: white;
  border-radius: 10px;
  padding: 17px;
  display: flex;
  align-items: center;
  gap: 12px;
}

.status-card p {
  color: #8491a5;
  font-size: 12px;
  margin: 0 0 5px;
}

.status-card h3 {
  margin: 0;
  font-size: 20px;
}

.status-dot {
  width: 11px;
  height: 11px;
  border-radius: 50%;
}

.paid {
  background: #16b978;
}

.pending {
  background: #f5a623;
}

.cancelled {
  background: #ed5c5c;
}

.charts-grid {
  display: grid;
  grid-template-columns: 1.4fr 1fr;
  gap: 18px;
  margin-bottom: 20px;
}

.panel {
  background: white;
  padding: 22px;
  border-radius: 12px;
  box-shadow: 0 3px 12px rgba(25, 45, 75, .04);
  margin-bottom: 20px;
  min-width: 0;
}

.panel-heading {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  margin-bottom: 22px;
}

.panel-heading h2 {
  margin: 0 0 6px;
  font-size: 16px;
}

.chart {
  display: flex;
  align-items: flex-end;
  justify-content: space-around;
  gap: 12px;
  height: 210px;
  padding-top: 15px;
}

.chart-column {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: flex-end;
  height: 100%;
  flex: 1;
  min-width: 0;
}

.chart-value {
  font-size: 10px;
  color: #8190a5;
  margin-bottom: 7px;
  white-space: nowrap;
}

.bar-container {
  width: 65%;
  height: 140px;
  background: #f0f4fa;
  border-radius: 6px 6px 0 0;
  display: flex;
  align-items: flex-end;
  overflow: hidden;
}

.bar {
  width: 100%;
  min-height: 2px;
  background: #0875ff;
  border-radius: 6px 6px 0 0;
  transition: height .3s ease;
}

.chart-label {
  margin-top: 9px;
  font-size: 11px;
  color: #8290a5;
}

.payment-list {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.payment-info {
  display: flex;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 8px;
  font-size: 12px;
}

.payment-info span {
  color: #63738b;
}

.payment-info strong {
  font-size: 11px;
}

.progress-track {
  height: 8px;
  background: #edf1f7;
  border-radius: 10px;
  overflow: hidden;
}

.progress-bar {
  height: 100%;
  background: #0875ff;
  border-radius: 10px;
  transition: width .3s ease;
}

.stock-summary {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 15px;
}

.stock-summary div {
  padding: 15px;
  border-radius: 8px;
  background: #f6f8fc;
  display: flex;
  flex-direction: column;
  gap: 9px;
}

.stock-summary span {
  color: #8491a5;
  font-size: 12px;
}

.stock-summary strong {
  font-size: 21px;
}

.text-green {
  color: #16a66c;
}

.text-red {
  color: #e05252;
}

.table-panel {
  margin-top: 20px;
}

.count-badge {
  background: #e9f2ff;
  color: #0875ff;
  padding: 7px 10px;
  border-radius: 20px;
  font-size: 11px;
}

.table-wrapper {
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
  min-width: 700px;
}

th {
  text-align: left;
  background: #f6f8fc;
  color: #8290a5;
  font-size: 11px;
  font-weight: 600;
  padding: 13px;
}

td {
  padding: 14px 13px;
  border-bottom: 1px solid #edf1f6;
  font-size: 12px;
  color: #465770;
}

.amount {
  font-weight: 700;
  color: #17243c;
}

.status-badge {
  display: inline-block;
  padding: 6px 9px;
  border-radius: 20px;
  font-size: 10px;
  font-weight: 600;
}

.badge-paid {
  background: #e3f8ee;
  color: #139b65;
}

.badge-pending {
  background: #fff3dc;
  color: #d48b16;
}

.badge-cancelled {
  background: #ffe8e8;
  color: #d64c4c;
}

.empty {
  text-align: center;
  padding: 30px;
  color: #9aa5b5;
}

.loading {
  padding: 50px;
  text-align: center;
  color: #8290a5;
  background: white;
  border-radius: 12px;
}

.error-message {
  padding: 15px;
  margin: 15px 0;
  background: #ffe8e8;
  color: #c43c3c;
  border-radius: 8px;
}

.error-message button {
  margin-left: 10px;
  border: none;
  background: #c43c3c;
  color: white;
  padding: 7px 12px;
  border-radius: 5px;
  cursor: pointer;
}

@media (max-width: 1100px) {
  .stats-grid {
    grid-template-columns: repeat(2, 1fr);
  }

  .charts-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 650px) {
  .content {
    padding: 15px;
  }

  .heading {
    align-items: flex-start;
  }

  .header-actions {
    width: 100%;
  }

  .period-select,
  .btn-refresh,
  .btn-print {
    flex: 1;
  }

  .stats-grid {
    grid-template-columns: 1fr;
  }

  .status-grid {
    grid-template-columns: 1fr;
  }

  .stock-summary {
    grid-template-columns: 1fr;
  }

  .panel {
    padding: 15px;
  }
}

@media print {
  .header-actions,
  .update-info {
    display: none;
  }

  .content {
    background: white;
    padding: 0;
  }

  .panel,
  .stat-card,
  .status-card {
    box-shadow: none;
    border: 1px solid #ddd;
    break-inside: avoid;
  }
}
</style>
