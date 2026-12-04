
<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { apiGet, ApiError } from '@/utils/scripts/api'

interface Produit {
  id: number
  nom: string
  reference: string
  categorie: string
  quantite: number
  prix_vente: number
  actif: boolean
}

interface Categorie {
  nom: string
  nombreProduits: number
  quantiteTotale: number
}

const produits = ref<Produit[]>([])
const recherche = ref('')
const chargement = ref(false)
const erreur = ref('')
const message = ref('')

// Récupération des produits
const chargerProduits = async () => {
  chargement.value = true
  erreur.value = ''

  try {
    const resultat = await apiGet<Produit[]>('/produits/')
    produits.value = Array.isArray(resultat) ? resultat : []
  } catch (error) {
    if (error instanceof ApiError) {
      erreur.value = error.message
    } else {
      erreur.value = 'Impossible de récupérer les catégories.'
    }
  } finally {
    chargement.value = false
  }
}

// Regroupement automatique des produits par catégorie
const categories = computed<Categorie[]>(() => {
  const groupes = new Map<string, Categorie>()

  produits.value.forEach((produit) => {
    const nom = produit.categorie?.trim() || 'Sans catégorie'

    if (!groupes.has(nom)) {
      groupes.set(nom, {
        nom,
        nombreProduits: 0,
        quantiteTotale: 0
      })
    }

    const categorie = groupes.get(nom)!

    categorie.nombreProduits++
    categorie.quantiteTotale += Number(produit.quantite || 0)
  })

  return Array.from(groupes.values()).sort((a, b) =>
    a.nom.localeCompare(b.nom, 'fr')
  )
})

// Recherche
const categoriesFiltrees = computed(() => {
  const terme = recherche.value.toLowerCase().trim()

  if (!terme) return categories.value

  return categories.value.filter((categorie) =>
    categorie.nom.toLowerCase().includes(terme)
  )
})

// Statistiques
const totalCategories = computed(() => categories.value.length)

const totalProduits = computed(() => produits.value.length)

const totalStock = computed(() =>
  produits.value.reduce(
    (total, produit) => total + Number(produit.quantite || 0),
    0
  )
)

const afficherMessage = (texte: string) => {
  message.value = texte
  setTimeout(() => {
    message.value = ''
  }, 3000)
}

// Initialisation
onMounted(() => {
  chargerProduits()
})
</script>

<template>
  <main class="content">

    <!-- EN-TÊTE -->
    <header class="page-header">
      <div>
        <h1>Gestion des catégories</h1>
        <p>Consultez et organisez les catégories de vos produits.</p>
      </div>

      <button class="btn-refresh" @click="chargerProduits">
        ↻ Actualiser
      </button>
    </header>

    <!-- MESSAGE -->
    <div v-if="message" class="message-success">
      {{ message }}
    </div>

    <div v-if="erreur" class="message-error">
      {{ erreur }}
    </div>

    <!-- STATISTIQUES -->
    <section class="stats-grid">
      <article class="stat-card">
        <div class="stat-icon purple">▦</div>
        <div>
          <p>Total catégories</p>
          <h2>{{ totalCategories }}</h2>
        </div>
      </article>

      <article class="stat-card">
        <div class="stat-icon blue">📦</div>
        <div>
          <p>Total produits</p>
          <h2>{{ totalProduits }}</h2>
        </div>
      </article>

      <article class="stat-card">
        <div class="stat-icon green">▤</div>
        <div>
          <p>Articles en stock</p>
          <h2>{{ totalStock }}</h2>
        </div>
      </article>
    </section>

    <!-- LISTE DES CATÉGORIES -->
    <section class="category-section">

      <div class="section-header">
        <div>
          <h2>Liste des catégories</h2>
          <p>Les catégories sont déduites des produits enregistrés.</p>
        </div>

        <div class="search-box">
          <span>⌕</span>
          <input
            v-model="recherche"
            type="text"
            placeholder="Rechercher une catégorie..."
          />
        </div>
      </div>

      <div v-if="chargement" class="empty-state">
        Chargement des catégories...
      </div>

      <div v-else-if="categoriesFiltrees.length === 0" class="empty-state">
        Aucune catégorie trouvée.
      </div>

      <div v-else class="table-container">
        <table>
          <thead>
            <tr>
              <th>N°</th>
              <th>Nom de la catégorie</th>
              <th>Nombre de produits</th>
              <th>Quantité en stock</th>
              <th>Statut</th>
            </tr>
          </thead>

          <tbody>
            <tr
              v-for="(categorie, index) in categoriesFiltrees"
              :key="categorie.nom"
            >
              <td>{{ index + 1 }}</td>

              <td>
                <div class="category-name">
                  <span class="category-icon">▦</span>
                  <strong>{{ categorie.nom }}</strong>
                </div>
              </td>

              <td>
                <span class="product-count">
                  {{ categorie.nombreProduits }}
                </span>
              </td>

              <td>{{ categorie.quantiteTotale }}</td>

              <td>
                <span class="status-active">Active</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <footer class="table-footer">
        {{ categoriesFiltrees.length }} catégorie(s) affichée(s)
      </footer>

    </section>
  </main>
</template>

<style scoped>
.content {
  padding: 25px;
  background: #f5f7fb;
  min-height: 100vh;
  color: #263238;
  font-family: Arial, sans-serif;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 15px;
  margin-bottom: 25px;
}

.page-header h1 {
  margin: 0 0 8px;
  font-size: 26px;
  color: #172b4d;
}

.page-header p,
.section-header p {
  margin: 0;
  color: #7b8794;
  font-size: 14px;
}

.btn-refresh {
  background: #16a085;
  color: white;
  border: none;
  padding: 11px 18px;
  border-radius: 7px;
  cursor: pointer;
  font-weight: bold;
}

.btn-refresh:hover {
  background: #11806b;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 20px;
  margin-bottom: 25px;
}

.stat-card {
  background: white;
  padding: 22px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  gap: 17px;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.04);
}

.stat-icon {
  width: 48px;
  height: 48px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 10px;
  font-size: 22px;
}

.purple {
  background: #eee8ff;
  color: #7952c7;
}

.blue {
  background: #e3f0ff;
  color: #2676c9;
}

.green {
  background: #e0f7ed;
  color: #15966b;
}

.stat-card p {
  margin: 0 0 8px;
  color: #7b8794;
  font-size: 13px;
}

.stat-card h2 {
  margin: 0;
  font-size: 25px;
  color: #172b4d;
}

.category-section {
  background: white;
  padding: 23px;
  border-radius: 10px;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.04);
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 15px;
  margin-bottom: 22px;
}

.section-header h2 {
  margin: 0 0 7px;
  font-size: 19px;
}

.search-box {
  display: flex;
  align-items: center;
  gap: 9px;
  border: 1px solid #dfe4ea;
  padding: 10px 13px;
  border-radius: 7px;
  width: 280px;
}

.search-box span {
  color: #8290a0;
  font-size: 20px;
}

.search-box input {
  border: none;
  outline: none;
  width: 100%;
  font-size: 13px;
}

.table-container {
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
  min-width: 650px;
}

thead {
  background: #f5f7fa;
}

th {
  color: #68778a;
  font-size: 13px;
  font-weight: 600;
  text-align: left;
  padding: 15px;
}

td {
  padding: 16px 15px;
  border-bottom: 1px solid #edf0f4;
  font-size: 14px;
}

.category-name {
  display: flex;
  align-items: center;
  gap: 10px;
}

.category-icon {
  background: #e8f7f3;
  color: #16a085;
  width: 32px;
  height: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 7px;
}

.product-count {
  background: #e8f1ff;
  color: #2874c8;
  padding: 5px 11px;
  border-radius: 15px;
  font-weight: bold;
}

.status-active {
  background: #e2f7ec;
  color: #15945d;
  padding: 6px 12px;
  border-radius: 15px;
  font-size: 12px;
}

.table-footer {
  padding-top: 17px;
  color: #8290a0;
  font-size: 13px;
}

.empty-state {
  padding: 35px;
  text-align: center;
  color: #8290a0;
}

.message-success,
.message-error {
  padding: 13px;
  border-radius: 7px;
  margin-bottom: 18px;
}

.message-success {
  background: #e2f7ec;
  color: #15945d;
}

.message-error {
  background: #ffe8e8;
  color: #d32f2f;
}

@media (max-width: 850px) {
  .stats-grid {
    grid-template-columns: 1fr;
  }

  .section-header {
    align-items: flex-start;
    flex-direction: column;
  }

  .search-box {
    width: 100%;
    box-sizing: border-box;
  }
}

@media (max-width: 600px) {
  .content {
    padding: 15px;
  }

  .page-header {
    align-items: flex-start;
    flex-direction: column;
  }

  .page-header h1 {
    font-size: 22px;
  }

  .category-section {
    padding: 15px;
  }
}
</style>
