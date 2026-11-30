
<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { apiGet } from '@/utils/scripts/api'

const router = useRouter()

type Periode = 'jour' | 'semaine' | 'mois' | 'trimestre' | 'annee'

interface LigneVente {
  id: number
  produit?: number
  produit_nom?: string
  quantite: number
  prix_unitaire?: string | number
  sous_total?: string | number
}

interface Vente {
  id: number
  client: string
  date_vente?: string
  date?: string
  montant_total?: string | number
  montant?: string | number
  paiement: string
  statut: string
  lignes?: LigneVente[]
}

interface Produit {
  id: number
  nom: string
  reference?: string
  categorie?: string
  quantite?: number
  stock_actuel?: number
  seuil_alerte?: number
  prix_vente?: string | number
  actif?: boolean
}

interface Statistiques {
  nombre_ventes?: number
  chiffre_affaires?: string | number
  nombre_clients?: number
  nombre_produits?: number
  quantite_stock?: number
  total_entrees_stock?: number
  total_sorties_stock?: number
}

interface RapportDonnees {
  ventes?: Vente[]
  produits?: Produit[]
  mouvements_stock?: unknown[]
  statistiques?: Statistiques
}

const chargement = ref(false)
const erreur = ref('')
const periode = ref<Periode>('mois')

const ventes = ref<Vente[]>([])
const produits = ref<Produit[]>([])
const statistiquesServeur = ref<Statistiques>({})

const derniereActualisation = ref('')

function nombre(valeur: unknown): number {
  const resultat = Number(valeur ?? 0)
  return Number.isFinite(resultat) ? resultat : 0
}

function montantVente(vente: Vente): number {
  return nombre(vente.montant_total ?? vente.montant)
}

function dateVente(vente: Vente): Date | null {
  const valeur = vente.date_vente ?? vente.date
  if (!valeur) return null

  const date = new Date(valeur)
  return Number.isNaN(date.getTime()) ? null : date
}

function estPayee(vente: Vente): boolean {
  return vente.statut?.toLowerCase() === 'payée'
    || vente.statut?.toLowerCase() === 'payee'
}

function estEnAttente(vente: Vente): boolean {
  return vente.statut?.toLowerCase() === 'en attente'
}

function estAnnulee(vente: Vente): boolean {
  return vente.statut?.toLowerCase() === 'annulée'
    || vente.statut?.toLowerCase() === 'annulee'
}

function debutSemaine(date: Date): Date {
  const resultat = new Date(date)
  const jour = resultat.getDay()
  resultat.setDate(resultat.getDate() - (jour === 0 ? 6 : jour - 1))
  resultat.setHours(0, 0, 0, 0)
  return resultat
}

function debutPeriode(date: Date, type: Periode): Date {
  const resultat = new Date(date)
  resultat.setHours(0, 0, 0, 0)

  switch (type) {
    case 'jour':
      return resultat

    case 'semaine':
      return debutSemaine(resultat)

    case 'mois':
      resultat.setDate(1)
      return resultat

    case 'trimestre':
      resultat.setMonth(Math.floor(resultat.getMonth() / 3) * 3, 1)
      return resultat

    case 'annee':
      resultat.setMonth(0, 1)
      return resultat
  }
}

const ventesFiltrees = computed(() => {
  const maintenant = new Date()
  const debut = debutPeriode(maintenant, periode.value)

  return ventes.value.filter(vente => {
    const date = dateVente(vente)
    return date !== null && date >= debut && date <= maintenant
  })
})

const chiffreAffaires = computed(() =>
  ventesFiltrees.value
    .filter(estPayee)
    .reduce((total, vente) => total + montantVente(vente), 0)
)

const nombreVentes = computed(() => ventesFiltrees.value.length)

const ventesPayees = computed(() =>
  ventesFiltrees.value.filter(estPayee).length
)

const ventesEnAttente = computed(() =>
  ventesFiltrees.value.filter(estEnAttente).length
)

const ventesAnnulees = computed(() =>
  ventesFiltrees.value.filter(estAnnulee).length
)

const panierMoyen = computed(() => {
  return ventesPayees.value > 0
    ? chiffreAffaires.value / ventesPayees.value
    : 0
})

const quantiteVendue = computed(() =>
  ventesFiltrees.value.reduce((total, vente) => {
    return total + (vente.lignes ?? []).reduce(
      (somme, ligne) => somme + nombre(ligne.quantite),
      0
    )
  }, 0)
)

const nombreClients = computed(() => {
  const clients = new Set(
    ventesFiltrees.value
      .map(vente => vente.client?.trim().toLowerCase())
      .filter(client => client && client !== 'client anonyme')
  )

  return clients.size || nombre(statistiquesServeur.value.nombre_clients)
})

const quantiteStock = computed(() =>
  produits.value.reduce((total, produit) => {
    return total + nombre(produit.quantite ?? produit.stock_actuel)
  }, 0)
)

const produitsEnAlerte = computed(() =>
  produits.value.filter(produit => {
    const stock = nombre(produit.quantite ?? produit.stock_actuel)
    const seuil = nombre(produit.seuil_alerte ?? 5)
    return stock <= seuil
  })
)

const produitsEnRupture = computed(() =>
  produitsEnAlerte.value.filter(produit =>
    nombre(produit.quantite ?? produit.stock_actuel) <= 0
  )
)

const ventesRecentes = computed(() =>
  [...ventes.value]
    .sort((a, b) => {
      return (dateVente(b)?.getTime() ?? 0) -
        (dateVente(a)?.getTime() ?? 0)
    })
    .slice(0, 6)
)

const donneesGraphique = computed(() => {
  const aujourdHui = new Date()
  const jours = []

  for (let i = 6; i >= 0; i--) {
    const date = new Date(aujourdHui)
    date.setDate(date.getDate() - i)
    date.setHours(0, 0, 0, 0)

    const lendemain = new Date(date)
    lendemain.setDate(lendemain.getDate() + 1)

    const total = ventes.value
      .filter(vente => {
        const dateV = dateVente(vente)
        return dateV !== null &&
          dateV >= date &&
          dateV < lendemain &&
          estPayee(vente)
      })
      .reduce((somme, vente) => somme + montantVente(vente), 0)

    jours.push({
      nom: date.toLocaleDateString('fr-FR', { weekday: 'short' }),
      montant: total
    })
  }

  return jours
})

const maximumGraphique = computed(() =>
  Math.max(...donneesGraphique.value.map(jour => jour.montant), 1)
)

function hauteurBarre(montant: number): string {
  return `${Math.max((montant / maximumGraphique.value) * 100, 3)}%`
}

function formaterMontant(valeur: number): string {
  return new Intl.NumberFormat('fr-FR', {
    maximumFractionDigits: 0
  }).format(valeur) + ' FCFA'
}

function formaterDate(valeur?: string): string {
  if (!valeur) return 'Date inconnue'

  const date = new Date(valeur)
  if (Number.isNaN(date.getTime())) return 'Date inconnue'

  return date.toLocaleDateString('fr-FR', {
    day: '2-digit',
    month: 'short',
    year: 'numeric'
  })
}

function obtenirDate(vente: Vente): string {
  return formaterDate(vente.date_vente ?? vente.date)
}

function allerVers(chemin: string) {
  router.push(chemin)
}

async function chargerDonnees() {
  chargement.value = true
  erreur.value = ''

  try {
    const resultat = await apiGet<RapportDonnees>('/rapports-donnees/')

    ventes.value = Array.isArray(resultat.ventes)
      ? resultat.ventes
      : []

    produits.value = Array.isArray(resultat.produits)
      ? resultat.produits
      : []

    statistiquesServeur.value = resultat.statistiques ?? {}

    derniereActualisation.value = new Date().toLocaleTimeString('fr-FR', {
      hour: '2-digit',
      minute: '2-digit'
    })
  } catch (e: unknown) {
    console.error('Erreur tableau de bord :', e)
    erreur.value = e instanceof Error
      ? e.message
      : 'Impossible de récupérer les données du tableau de bord.'
  } finally {
    chargement.value = false
  }
}

onMounted(chargerDonnees)
</script>

<template>
  <main class="content">

    <header class="heading">
      <div>
        <h1>Tableau de bord</h1>
        <p>Vue d'ensemble de votre activité commerciale</p>
        <small v-if="derniereActualisation">
          Dernière actualisation : {{ derniereActualisation }}
        </small>
      </div>

      <div class="heading-actions">
        <select v-model="periode" class="period-select">
          <option value="jour">Aujourd'hui</option>
          <option value="semaine">Cette semaine</option>
          <option value="mois">Ce mois-ci</option>
          <option value="trimestre">Ce trimestre</option>
          <option value="annee">Cette année</option>
        </select>

        <button
          class="refresh-btn"
          :disabled="chargement"
          @click="chargerDonnees"
        >
          <span>{{ chargement ? '⏳' : '↻' }}</span>
          {{ chargement ? 'Chargement...' : 'Actualiser' }}
        </button>
      </div>
    </header>

    <div v-if="erreur" class="error-message">
      <span>⚠️ {{ erreur }}</span>
      <button @click="chargerDonnees">Réessayer</button>
    </div>

    <div v-if="chargement && ventes.length === 0" class="loading">
      Chargement des données...
    </div>

    <template v-else>

      <!-- Indicateurs principaux -->
      <section class="stats-grid">

        <article class="stat-card">
          <div class="stat-top">
            <div class="stat-icon blue">💰</div>
            <span class="stat-label">Chiffre d'affaires</span>
          </div>
          <h2>{{ formaterMontant(chiffreAffaires) }}</h2>
          <p>Ventes payées sur la période</p>
        </article>

        <article class="stat-card">
          <div class="stat-top">
            <div class="stat-icon purple">🛒</div>
            <span class="stat-label">Total des ventes</span>
          </div>
          <h2>{{ nombreVentes }}</h2>
          <p>{{ ventesPayees }} vente(s) payée(s)</p>
        </article>

        <article class="stat-card">
          <div class="stat-top">
            <div class="stat-icon orange">📦</div>
            <span class="stat-label">Produits en stock</span>
          </div>
          <h2>{{ produits.length }}</h2>
          <p>{{ quantiteStock }} article(s) disponible(s)</p>
        </article>

        <article class="stat-card">
          <div class="stat-top">
            <div class="stat-icon green">👥</div>
            <span class="stat-label">Clients</span>
          </div>
          <h2>{{ nombreClients }}</h2>
          <p>Clients enregistrés ou identifiés</p>
        </article>

      </section>

      <!-- Deuxième ligne -->
      <section class="secondary-grid">

        <article class="panel">
          <div class="panel-heading">
            <div>
              <h3>État des ventes</h3>
              <p>Répartition sur la période sélectionnée</p>
            </div>
            <span class="panel-icon">📊</span>
          </div>

          <div class="sale-status">
            <div class="status-row">
              <span class="status-dot paid"></span>
              <span>Payées</span>
              <strong>{{ ventesPayees }}</strong>
            </div>

            <div class="status-track">
              <div
                class="status-fill paid-fill"
                :style="{ width: nombreVentes ? (ventesPayees / nombreVentes * 100) + '%' : '0%' }"
              ></div>
            </div>

            <div class="status-row">
              <span class="status-dot pending"></span>
              <span>En attente</span>
              <strong>{{ ventesEnAttente }}</strong>
            </div>

            <div class="status-track">
              <div
                class="status-fill pending-fill"
                :style="{ width: nombreVentes ? (ventesEnAttente / nombreVentes * 100) + '%' : '0%' }"
              ></div>
            </div>

            <div class="status-row">
              <span class="status-dot cancelled"></span>
              <span>Annulées</span>
              <strong>{{ ventesAnnulees }}</strong>
            </div>

            <div class="status-track">
              <div
                class="status-fill cancelled-fill"
                :style="{ width: nombreVentes ? (ventesAnnulees / nombreVentes * 100) + '%' : '0%' }"
              ></div>
            </div>
          </div>

          <div class="average-box">
            <span>Panier moyen</span>
            <strong>{{ formaterMontant(panierMoyen) }}</strong>
          </div>
        </article>

        <article class="panel">
          <div class="panel-heading">
            <div>
              <h3>Évolution du chiffre d'affaires</h3>
              <p>Ventes payées des 7 derniers jours</p>
            </div>
            <span class="panel-icon">📈</span>
          </div>

          <div class="chart">
            <div
              v-for="jour in donneesGraphique"
              :key="jour.nom"
              class="chart-column"
            >
              <div class="chart-value">
                {{ jour.montant > 0 ? (jour.montant >= 1000000
                  ? (jour.montant / 1000000).toFixed(1) + ' M'
                  : jour.montant >= 1000
                    ? Math.round(jour.montant / 1000) + ' K'
                    : jour.montant) : '' }}
              </div>

              <div class="bar-area">
                <div
                  class="bar"
                  :style="{ height: hauteurBarre(jour.montant) }"
                  :title="formaterMontant(jour.montant)"
                ></div>
              </div>

              <span class="chart-day">{{ jour.nom }}</span>
            </div>
          </div>
        </article>

      </section>

      <!-- Troisième ligne -->
      <section class="bottom-grid">

        <article class="panel">
          <div class="panel-heading">
            <div>
              <h3>Ventes récentes</h3>
              <p>Les 6 dernières ventes enregistrées</p>
            </div>
            <button class="link-btn" @click="allerVers('/ventes')">
              Voir tout →
            </button>
          </div>

          <div v-if="ventesRecentes.length" class="table-container">
            <table>
              <thead>
                <tr>
                  <th>Client</th>
                  <th>Date</th>
                  <th>Montant</th>
                  <th>Statut</th>
                </tr>
              </thead>

              <tbody>
                <tr v-for="vente in ventesRecentes" :key="vente.id">
                  <td class="client-name">{{ vente.client || 'Client anonyme' }}</td>
                  <td>{{ obtenirDate(vente) }}</td>
                  <td class="amount">
                    {{ formaterMontant(montantVente(vente)) }}
                  </td>
                  <td>
                    <span
                      class="status-badge"
                      :class="{
                        'badge-paid': estPayee(vente),
                        'badge-pending': estEnAttente(vente),
                        'badge-cancelled': estAnnulee(vente)
                      }"
                    >
                      {{ vente.statut }}
                    </span>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>

          <div v-else class="empty">
            Aucune vente enregistrée pour le moment.
          </div>
        </article>

        <article class="panel">
          <div class="panel-heading">
            <div>
              <h3>Alertes de stock</h3>
              <p>Produits à surveiller</p>
            </div>
            <button class="link-btn" @click="allerVers('/stock')">
              Voir le stock →
            </button>
          </div>

          <div class="alert-summary">
            <div>
              <strong>{{ produitsEnAlerte.length }}</strong>
              <span>Stock faible</span>
            </div>
            <div>
              <strong>{{ produitsEnRupture.length }}</strong>
              <span>En rupture</span>
            </div>
          </div>

          <div v-if="produitsEnAlerte.length" class="product-alert-list">
            <div
              v-for="produit in produitsEnAlerte.slice(0, 5)"
              :key="produit.id"
              class="product-alert"
            >
              <div class="product-info">
                <strong>{{ produit.nom }}</strong>
                <small>{{ produit.reference || 'Sans référence' }}</small>
              </div>

              <span
                class="stock-badge"
                :class="nombre(produit.quantite ?? produit.stock_actuel) <= 0
                  ? 'out-of-stock'
                  : 'low-stock'"
              >
                {{ nombre(produit.quantite ?? produit.stock_actuel) }} restant(s)
              </span>
            </div>
          </div>

          <div v-else class="empty">
            <span>✓</span>
            Aucun produit en alerte de stock.
          </div>
        </article>

      </section>

      <!-- Raccourcis -->
      <section class="panel shortcuts-panel">
        <div class="panel-heading">
          <div>
            <h3>Accès rapides</h3>
            <p>Accédez directement aux fonctionnalités</p>
          </div>
        </div>

        <div class="shortcuts-grid">
          <button @click="allerVers('/ventes')">
            <span>🛒</span>
            <strong>Nouvelle vente</strong>
            <small>Enregistrer une vente</small>
          </button>

          <button @click="allerVers('/produits')">
            <span>📦</span>
            <strong>Produits</strong>
            <small>Gérer les produits</small>
          </button>

          <button @click="allerVers('/clients')">
            <span>👥</span>
            <strong>Clients</strong>
            <small>Gérer les clients</small>
          </button>

          <button @click="allerVers('/stock')">
            <span>🏷️</span>
            <strong>Gestion du stock</strong>
            <small>Suivre les mouvements</small>
          </button>

          <button @click="allerVers('/rapports')">
            <span>📊</span>
            <strong>Rapports</strong>
            <small>Consulter les rapports</small>
          </button>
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
  justify-content: space-between;
  align-items: center;
  gap: 20px;
  margin-bottom: 25px;
}

.heading h1 {
  font-size: 27px;
  margin: 0 0 7px;
  font-weight: 700;
}

.heading p {
  color: #8490a4;
  margin: 0 0 5px;
  font-size: 14px;
}

.heading small {
  color: #929bad;
  font-size: 11px;
}

.heading-actions {
  display: flex;
  align-items: center;
  gap: 10px;
}

.period-select,
.refresh-btn {
  height: 42px;
  border-radius: 8px;
  padding: 0 14px;
  font-size: 13px;
  cursor: pointer;
}

.period-select {
  border: 1px solid #dce2ec;
  background: white;
  color: #34415a;
  outline: none;
}

.refresh-btn {
  border: none;
  background: #0875ff;
  color: white;
  font-weight: 600;
}

.refresh-btn:disabled {
  opacity: .6;
  cursor: wait;
}

.refresh-btn span {
  font-size: 17px;
  margin-right: 5px;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 18px;
  margin-bottom: 20px;
}

.stat-card,
.panel {
  background: white;
  border-radius: 12px;
  padding: 20px;
  box-shadow: 0 3px 15px rgba(30, 50, 80, .035);
}

.stat-top {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 18px;
}

.stat-icon {
  width: 42px;
  height: 42px;
  display: grid;
  place-items: center;
  border-radius: 10px;
  font-size: 20px;
}

.blue { background: #e6f0ff; }
.purple { background: #f0eaff; }
.orange { background: #fff1e2; }
.green { background: #e5f8ed; }

.stat-label {
  font-size: 13px;
  color: #8490a4;
}

.stat-card h2 {
  margin: 0 0 8px;
  font-size: 23px;
  color: #17243c;
  overflow-wrap: anywhere;
}

.stat-card p {
  margin: 0;
  color: #9aa4b4;
  font-size: 12px;
}

.secondary-grid {
  display: grid;
  grid-template-columns: 1fr 1.35fr;
  gap: 18px;
  margin-bottom: 20px;
}

.panel-heading {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-bottom: 22px;
}

.panel-heading h3 {
  font-size: 16px;
  margin: 0 0 6px;
  color: #17243c;
}

.panel-heading p {
  font-size: 12px;
  color: #929daf;
  margin: 0;
}

.panel-icon {
  font-size: 22px;
}

.sale-status {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.status-row {
  display: flex;
  align-items: center;
  gap: 9px;
  font-size: 13px;
  color: #78859a;
}

.status-row strong {
  margin-left: auto;
  color: #17243c;
}

.status-dot {
  width: 9px;
  height: 9px;
  border-radius: 50%;
}

.paid { background: #16b978; }
.pending { background: #f5a623; }
.cancelled { background: #ed6570; }

.status-track {
  height: 6px;
  background: #f0f2f6;
  border-radius: 10px;
  overflow: hidden;
  margin-bottom: 5px;
}

.status-fill {
  height: 100%;
  border-radius: 10px;
}

.paid-fill { background: #16b978; }
.pending-fill { background: #f5a623; }
.cancelled-fill { background: #ed6570; }

.average-box {
  margin-top: 20px;
  padding: 14px;
  background: #f5f8fc;
  border-radius: 8px;
  display: flex;
  justify-content: space-between;
  gap: 10px;
  font-size: 12px;
  color: #7f8ba0;
}

.average-box strong {
  color: #0875ff;
}

.chart {
  display: flex;
  align-items: flex-end;
  justify-content: space-around;
  gap: 12px;
  height: 190px;
  padding-top: 10px;
}

.chart-column {
  flex: 1;
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: flex-end;
  min-width: 0;
}

.chart-value {
  height: 20px;
  font-size: 10px;
  color: #8290a5;
  white-space: nowrap;
}

.bar-area {
  height: 135px;
  width: 100%;
  display: flex;
  align-items: flex-end;
  justify-content: center;
}

.bar {
  width: min(35px, 75%);
  min-height: 3px;
  background: linear-gradient(180deg, #2992ff, #0875ff);
  border-radius: 6px 6px 0 0;
  transition: height .3s ease;
}

.chart-day {
  font-size: 11px;
  color: #8995a8;
  margin-top: 9px;
}

.bottom-grid {
  display: grid;
  grid-template-columns: 1.4fr 1fr;
  gap: 18px;
  margin-bottom: 20px;
}

.link-btn {
  border: none;
  background: transparent;
  color: #0875ff;
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
  white-space: nowrap;
}

.table-container {
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
  text-align: left;
  white-space: nowrap;
}

th {
  color: #9aa4b4;
  font-size: 11px;
  font-weight: 500;
  padding: 12px 9px;
  border-bottom: 1px solid #edf0f5;
}

td {
  padding: 14px 9px;
  border-bottom: 1px solid #f1f3f7;
  font-size: 12px;
  color: #78859a;
}

.client-name {
  font-weight: 600;
  color: #26344d;
}

.amount {
  color: #17243c;
  font-weight: 600;
}

.status-badge,
.stock-badge {
  padding: 5px 9px;
  border-radius: 20px;
  font-size: 10px;
  font-weight: 600;
}

.badge-paid {
  background: #e5f8ee;
  color: #15965d;
}

.badge-pending {
  background: #fff3dc;
  color: #c68a17;
}

.badge-cancelled {
  background: #ffebed;
  color: #dc5662;
}

.alert-summary {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
  margin-bottom: 15px;
}

.alert-summary div {
  padding: 13px;
  border-radius: 8px;
  background: #fff5e9;
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.alert-summary div:last-child {
  background: #fff0f0;
}

.alert-summary strong {
  font-size: 20px;
  color: #d88a20;
}

.alert-summary div:last-child strong {
  color: #df5964;
}

.alert-summary span {
  color: #8993a5;
  font-size: 11px;
}

.product-alert-list {
  display: flex;
  flex-direction: column;
}

.product-alert {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  padding: 12px 0;
  border-bottom: 1px solid #f0f2f6;
}

.product-info {
  display: flex;
  flex-direction: column;
  gap: 5px;
  min-width: 0;
}

.product-info strong {
  font-size: 12px;
  color: #34415a;
  overflow: hidden;
  text-overflow: ellipsis;
}

.product-info small {
  font-size: 10px;
  color: #9aa4b4;
}

.low-stock {
  color: #c68a17;
  background: #fff3dc;
}

.out-of-stock {
  color: #dc5662;
  background: #ffebed;
}

.empty {
  text-align: center;
  padding: 25px 10px;
  color: #98a3b4;
  font-size: 12px;
}

.empty span {
  display: block;
  font-size: 25px;
  color: #16b978;
  margin-bottom: 8px;
}

.shortcuts-panel {
  margin-bottom: 20px;
}

.shortcuts-grid {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 12px;
}

.shortcuts-grid button {
  border: 1px solid #edf0f5;
  background: #fff;
  border-radius: 9px;
  padding: 17px 10px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  transition: .2s;
}

.shortcuts-grid button:hover {
  border-color: #0875ff;
  background: #f7faff;
  transform: translateY(-2px);
}

.shortcuts-grid button span {
  font-size: 24px;
}

.shortcuts-grid button strong {
  font-size: 12px;
  color: #34415a;
}

.shortcuts-grid button small {
  font-size: 10px;
  color: #98a3b4;
  text-align: center;
}

.error-message {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  background: #fff0f0;
  color: #c53c48;
  padding: 14px;
  border-radius: 8px;
  margin-bottom: 18px;
  font-size: 13px;
}

.error-message button {
  border: none;
  background: #c53c48;
  color: white;
  border-radius: 6px;
  padding: 8px 12px;
  cursor: pointer;
}

.loading {
  text-align: center;
  padding: 60px 20px;
  color: #78859a;
}

@media (max-width: 1100px) {
  .stats-grid {
    grid-template-columns: repeat(2, 1fr);
  }

  .shortcuts-grid {
    grid-template-columns: repeat(3, 1fr);
  }
}

@media (max-width: 800px) {
  .secondary-grid,
  .bottom-grid {
    grid-template-columns: 1fr;
  }

  .heading {
    align-items: flex-start;
    flex-direction: column;
  }

  .heading-actions {
    width: 100%;
  }

  .period-select {
    flex: 1;
  }
}

@media (max-width: 520px) {
  .content {
    padding: 15px;
  }

  .stats-grid {
    grid-template-columns: 1fr 1fr;
    gap: 10px;
  }

  .stat-card {
    padding: 14px;
  }

  .stat-card h2 {
    font-size: 18px;
  }

  .stat-top {
    align-items: flex-start;
    flex-direction: column;
    gap: 8px;
  }

  .shortcuts-grid {
    grid-template-columns: repeat(2, 1fr);
  }

  .heading-actions {
    flex-wrap: wrap;
  }

  .refresh-btn {
    flex: 1;
  }
}
</style>
