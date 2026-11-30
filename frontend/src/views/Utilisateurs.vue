
<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import {
  apiGet,
  apiPost,
  apiPut,
  apiDelete,
  ApiError
} from '@/utils/scripts/api'

interface Utilisateur {
  id: number
  username: string
  first_name: string
  last_name: string
  email: string
  is_active: boolean
  is_superuser: boolean
  is_staff?: boolean
}

interface FormulaireUtilisateur {
  username: string
  first_name: string
  last_name: string
  email: string
  password: string
  is_active: boolean
  is_staff: boolean
}

const utilisateurs = ref<Utilisateur[]>([])

const recherche = ref('')
const filtreStatut = ref('tous')

const chargement = ref(false)
const enregistrement = ref(false)

const erreur = ref('')
const message = ref('')

const modalOuverte = ref(false)
const modeModification = ref(false)
const utilisateurSelectionne = ref<number | null>(null)

const formulaire = ref<FormulaireUtilisateur>({
  username: '',
  first_name: '',
  last_name: '',
  email: '',
  password: '',
  is_active: true,
  is_staff: false
})

// ======================================================
// CHARGER LES UTILISATEURS
// ======================================================

const chargerUtilisateurs = async () => {
  chargement.value = true
  erreur.value = ''

  try {
    const resultat = await apiGet<Utilisateur[]>('/users/')

    utilisateurs.value = Array.isArray(resultat) ? resultat : []

  } catch (error) {
    erreur.value = error instanceof ApiError
      ? error.message
      : 'Impossible de charger les utilisateurs.'
  } finally {
    chargement.value = false
  }
}

// ======================================================
// STATISTIQUES
// ======================================================

const totalUtilisateurs = computed(() => utilisateurs.value.length)

const utilisateursActifs = computed(() =>
  utilisateurs.value.filter(user => user.is_active).length
)

const utilisateursInactifs = computed(() =>
  utilisateurs.value.filter(user => !user.is_active).length
)

const administrateurs = computed(() =>
  utilisateurs.value.filter(user =>
    user.is_superuser || user.is_staff
  ).length
)

// ======================================================
// RECHERCHE ET FILTRAGE
// ======================================================

const utilisateursFiltres = computed(() => {
  const terme = recherche.value.toLowerCase().trim()

  return utilisateurs.value.filter(user => {
    const nomComplet = `${user.first_name} ${user.last_name}`.toLowerCase()

    const correspondRecherche =
      !terme ||
      user.username.toLowerCase().includes(terme) ||
      user.email.toLowerCase().includes(terme) ||
      nomComplet.includes(terme)

    const correspondStatut =
      filtreStatut.value === 'tous' ||
      (filtreStatut.value === 'actif' && user.is_active) ||
      (filtreStatut.value === 'inactif' && !user.is_active) ||
      (filtreStatut.value === 'admin' &&
        (user.is_staff || user.is_superuser))

    return correspondRecherche && correspondStatut
  })
})

// ======================================================
// OUVRIR LE FORMULAIRE D'AJOUT
// ======================================================

const ouvrirAjout = () => {
  modeModification.value = false
  utilisateurSelectionne.value = null

  formulaire.value = {
    username: '',
    first_name: '',
    last_name: '',
    email: '',
    password: '',
    is_active: true,
    is_staff: false
  }

  erreur.value = ''
  modalOuverte.value = true
}

// ======================================================
// OUVRIR LE FORMULAIRE DE MODIFICATION
// ======================================================

const ouvrirModification = (user: Utilisateur) => {
  modeModification.value = true
  utilisateurSelectionne.value = user.id

  formulaire.value = {
    username: user.username,
    first_name: user.first_name,
    last_name: user.last_name,
    email: user.email,
    password: '',
    is_active: user.is_active,
    is_staff: user.is_staff ?? false
  }

  erreur.value = ''
  modalOuverte.value = true
}

// ======================================================
// FERMER LE FORMULAIRE
// ======================================================

const fermerModal = () => {
  modalOuverte.value = false
  erreur.value = ''
}

// ======================================================
// ENREGISTRER UN UTILISATEUR
// ======================================================

const enregistrerUtilisateur = async () => {
  erreur.value = ''

  if (!formulaire.value.username.trim()) {
    erreur.value = 'Le nom d’utilisateur est obligatoire.'
    return
  }

  if (!formulaire.value.email.trim()) {
    erreur.value = 'L’adresse email est obligatoire.'
    return
  }

  if (!modeModification.value && !formulaire.value.password.trim()) {
    erreur.value = 'Le mot de passe est obligatoire.'
    return
  }

  enregistrement.value = true

  try {
    const donnees: Record<string, unknown> = {
      username: formulaire.value.username.trim(),
      first_name: formulaire.value.first_name.trim(),
      last_name: formulaire.value.last_name.trim(),
      email: formulaire.value.email.trim(),
      is_active: formulaire.value.is_active,
      is_staff: formulaire.value.is_staff
    }

    if (formulaire.value.password.trim()) {
      donnees.password = formulaire.value.password
    }

    if (modeModification.value && utilisateurSelectionne.value !== null) {
      await apiPut(
        `/modifier_utilisateur/${utilisateurSelectionne.value}/`,
        donnees
      )

      afficherMessage('Utilisateur modifié avec succès.')

    } else {
      await apiPost('/ajouter_utilisateur/', donnees)

      afficherMessage('Utilisateur ajouté avec succès.')
    }

    fermerModal()
    await chargerUtilisateurs()

  } catch (error) {
    erreur.value = error instanceof ApiError
      ? error.message
      : 'Une erreur est survenue pendant l’enregistrement.'
  } finally {
    enregistrement.value = false
  }
}

// ======================================================
// SUPPRIMER UN UTILISATEUR
// ======================================================

const supprimerUtilisateur = async (user: Utilisateur) => {
  const confirmation = window.confirm(
    `Voulez-vous vraiment supprimer le compte de ${user.username} ?`
  )

  if (!confirmation) return

  erreur.value = ''

  try {
    await apiDelete(`/supprimer_utilisateur/${user.id}/`)

    afficherMessage('Utilisateur supprimé avec succès.')

    await chargerUtilisateurs()

  } catch (error) {
    erreur.value = error instanceof ApiError
      ? error.message
      : 'Impossible de supprimer cet utilisateur.'
  }
}

// ======================================================
// ACTIVER / DÉSACTIVER UN UTILISATEUR
// ======================================================

const changerStatut = async (user: Utilisateur) => {
  try {
    await apiPut(`/modifier_utilisateur/${user.id}/`, {
      is_active: !user.is_active
    })

    afficherMessage(
      user.is_active
        ? 'Compte désactivé avec succès.'
        : 'Compte activé avec succès.'
    )

    await chargerUtilisateurs()

  } catch (error) {
    erreur.value = error instanceof ApiError
      ? error.message
      : 'Impossible de modifier le statut du compte.'
  }
}

// ======================================================
// MESSAGE TEMPORAIRE
// ======================================================

let messageTimeout: ReturnType<typeof setTimeout> | undefined

const afficherMessage = (texte: string) => {
  message.value = texte

  if (messageTimeout) {
    clearTimeout(messageTimeout)
  }

  messageTimeout = setTimeout(() => {
    message.value = ''
  }, 3000)
}

// ======================================================
// OUTILS D'AFFICHAGE
// ======================================================

const nomComplet = (user: Utilisateur) => {
  return `${user.first_name} ${user.last_name}`.trim() || user.username
}

const roleUtilisateur = (user: Utilisateur) => {
  if (user.is_superuser) return 'Super administrateur'
  if (user.is_staff) return 'Administrateur'
  return 'Utilisateur'
}

onMounted(() => {
  chargerUtilisateurs()
})
</script>

<template>
  <main class="content">

    <!-- EN-TÊTE -->
    <header class="page-header">
      <div>
        <h1>Gestion des utilisateurs</h1>
        <p>Gérez les comptes, les accès et les autorisations.</p>
      </div>

      <button class="btn-primary" @click="ouvrirAjout">
        ＋ Ajouter un utilisateur
      </button>
    </header>

    <!-- MESSAGES -->
    <div v-if="message" class="message-success">
      ✓ {{ message }}
    </div>

    <div v-if="erreur && !modalOuverte" class="message-error">
      {{ erreur }}
    </div>

    <!-- STATISTIQUES -->
    <section class="stats-grid">

      <article class="stat-card">
        <div class="stat-icon purple">👥</div>
        <div>
          <p>Total utilisateurs</p>
          <h2>{{ totalUtilisateurs }}</h2>
        </div>
      </article>

      <article class="stat-card">
        <div class="stat-icon green">✓</div>
        <div>
          <p>Comptes actifs</p>
          <h2>{{ utilisateursActifs }}</h2>
        </div>
      </article>

      <article class="stat-card">
        <div class="stat-icon orange">◷</div>
        <div>
          <p>Comptes inactifs</p>
          <h2>{{ utilisateursInactifs }}</h2>
        </div>
      </article>

      <article class="stat-card">
        <div class="stat-icon blue">♙</div>
        <div>
          <p>Administrateurs</p>
          <h2>{{ administrateurs }}</h2>
        </div>
      </article>

    </section>

    <!-- LISTE DES UTILISATEURS -->
    <section class="user-section">

      <div class="section-header">
        <div>
          <h2>Liste des utilisateurs</h2>
          <p>Consultez et gérez tous les comptes enregistrés.</p>
        </div>

        <button class="btn-refresh" @click="chargerUtilisateurs">
          ↻ Actualiser
        </button>
      </div>

      <!-- FILTRES -->
      <div class="filters">

        <div class="search-box">
          <span>⌕</span>
          <input
            v-model="recherche"
            type="text"
            placeholder="Rechercher par nom, email ou identifiant..."
          />
        </div>

        <select v-model="filtreStatut">
          <option value="tous">Tous les utilisateurs</option>
          <option value="actif">Comptes actifs</option>
          <option value="inactif">Comptes inactifs</option>
          <option value="admin">Administrateurs</option>
        </select>

      </div>

      <!-- CHARGEMENT -->
      <div v-if="chargement" class="empty-state">
        Chargement des utilisateurs...
      </div>

      <!-- AUCUN UTILISATEUR -->
      <div v-else-if="utilisateursFiltres.length === 0" class="empty-state">
        Aucun utilisateur trouvé.
      </div>

      <!-- TABLEAU -->
      <div v-else class="table-container">

        <table>
          <thead>
            <tr>
              <th>Utilisateur</th>
              <th>Nom complet</th>
              <th>Email</th>
              <th>Rôle</th>
              <th>Statut</th>
              <th>Actions</th>
            </tr>
          </thead>

          <tbody>
            <tr
              v-for="user in utilisateursFiltres"
              :key="user.id"
            >

              <td>
                <div class="user-identity">
                  <div class="avatar">
                    {{ user.username.charAt(0).toUpperCase() }}
                  </div>

                  <div>
                    <strong>{{ user.username }}</strong>
                    <small>ID : {{ user.id }}</small>
                  </div>
                </div>
              </td>

              <td>{{ nomComplet(user) }}</td>

              <td>{{ user.email || 'Non renseigné' }}</td>

              <td>
                <span
                  class="role-badge"
                  :class="user.is_superuser ? 'superadmin' : user.is_staff ? 'admin' : 'user'"
                >
                  {{ roleUtilisateur(user) }}
                </span>
              </td>

              <td>
                <span
                  class="status-badge"
                  :class="user.is_active ? 'active' : 'inactive'"
                >
                  {{ user.is_active ? 'Actif' : 'Inactif' }}
                </span>
              </td>

              <td>
                <div class="actions">

                  <button
                    class="btn-edit"
                    title="Modifier"
                    @click="ouvrirModification(user)"
                  >
                    ✎
                  </button>

                  <button
                    class="btn-status"
                    :title="user.is_active ? 'Désactiver' : 'Activer'"
                    @click="changerStatut(user)"
                  >
                    {{ user.is_active ? '⊘' : '✓' }}
                  </button>

                  <button
                    class="btn-delete"
                    title="Supprimer"
                    @click="supprimerUtilisateur(user)"
                  >
                    🗑
                  </button>

                </div>
              </td>

            </tr>
          </tbody>
        </table>

      </div>

      <footer class="table-footer">
        {{ utilisateursFiltres.length }} utilisateur(s) affiché(s)
      </footer>

    </section>

    <!-- MODAL AJOUT / MODIFICATION -->
    <div
      v-if="modalOuverte"
      class="modal-overlay"
      @click.self="fermerModal"
    >

      <div class="modal">

        <div class="modal-header">
          <div>
            <h2>
              {{ modeModification ? 'Modifier un utilisateur' : 'Nouvel utilisateur' }}
            </h2>

            <p>
              {{ modeModification
                ? 'Modifiez les informations du compte.'
                : 'Remplissez les informations pour créer un compte.' }}
            </p>
          </div>

          <button class="btn-close" @click="fermerModal">
            ×
          </button>
        </div>

        <form @submit.prevent="enregistrerUtilisateur">

          <div v-if="erreur" class="message-error">
            {{ erreur }}
          </div>

          <div class="form-grid">

            <div class="form-group">
              <label>Nom d'utilisateur *</label>
              <input
                v-model="formulaire.username"
                type="text"
                placeholder="Ex : stephane"
                required
              />
            </div>

            <div class="form-group">
              <label>Email *</label>
              <input
                v-model="formulaire.email"
                type="email"
                placeholder="Ex : utilisateur@gmail.com"
                required
              />
            </div>

            <div class="form-group">
              <label>Prénom</label>
              <input
                v-model="formulaire.first_name"
                type="text"
                placeholder="Prénom"
              />
            </div>

            <div class="form-group">
              <label>Nom</label>
              <input
                v-model="formulaire.last_name"
                type="text"
                placeholder="Nom"
              />
            </div>

            <div class="form-group full-width">
              <label>
                Mot de passe
                {{ modeModification ? '(laisser vide pour conserver l’ancien)' : '*' }}
              </label>

              <input
                v-model="formulaire.password"
                type="password"
                :required="!modeModification"
                placeholder="Mot de passe"
                minlength="8"
              />
            </div>

            <div class="form-group full-width">
              <label>Type de compte</label>

              <select v-model="formulaire.is_staff">
                <option :value="false">Utilisateur simple</option>
                <option :value="true">Administrateur</option>
              </select>
            </div>

            <div class="form-group full-width">
              <label class="checkbox-label">
                <input
                  v-model="formulaire.is_active"
                  type="checkbox"
                />
                Compte actif
              </label>
            </div>

          </div>

          <div class="modal-actions">

            <button
              type="button"
              class="btn-cancel"
              @click="fermerModal"
            >
              Annuler
            </button>

            <button
              type="submit"
              class="btn-primary"
              :disabled="enregistrement"
            >
              {{
                enregistrement
                  ? 'Enregistrement...'
                  : modeModification
                    ? 'Enregistrer les modifications'
                    : 'Créer le compte'
              }}
            </button>

          </div>

        </form>

      </div>
    </div>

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

.btn-primary {
  background: #16a085;
  color: white;
  border: none;
  padding: 12px 18px;
  border-radius: 7px;
  cursor: pointer;
  font-weight: bold;
}

.btn-primary:hover {
  background: #11806b;
}

.btn-primary:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 18px;
  margin-bottom: 25px;
}

.stat-card {
  background: white;
  padding: 21px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  gap: 15px;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.04);
}

.stat-icon {
  width: 46px;
  height: 46px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 10px;
  font-size: 21px;
}

.purple {
  background: #eee8ff;
  color: #7952c7;
}

.green {
  background: #e0f7ed;
  color: #15966b;
}

.orange {
  background: #fff0df;
  color: #d98628;
}

.blue {
  background: #e3f0ff;
  color: #2676c9;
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

.user-section {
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

.btn-refresh {
  background: #edf7f5;
  color: #159b7e;
  border: none;
  padding: 10px 15px;
  border-radius: 7px;
  cursor: pointer;
  font-weight: bold;
}

.filters {
  display: flex;
  gap: 15px;
  margin-bottom: 20px;
}

.search-box {
  display: flex;
  align-items: center;
  gap: 9px;
  border: 1px solid #dfe4ea;
  padding: 10px 13px;
  border-radius: 7px;
  flex: 1;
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

.filters select {
  border: 1px solid #dfe4ea;
  border-radius: 7px;
  padding: 10px;
  outline: none;
  background: white;
  color: #425466;
}

.table-container {
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
  min-width: 850px;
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
  padding: 14px 15px;
  border-bottom: 1px solid #edf0f4;
  font-size: 13px;
}

.user-identity {
  display: flex;
  align-items: center;
  gap: 10px;
}

.avatar {
  width: 37px;
  height: 37px;
  border-radius: 50%;
  background: #e8f1ff;
  color: #2676c9;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: bold;
}

.user-identity strong {
  display: block;
  color: #25364a;
}

.user-identity small {
  display: block;
  margin-top: 4px;
  color: #8b98a7;
}

.role-badge,
.status-badge {
  display: inline-block;
  padding: 6px 10px;
  border-radius: 15px;
  font-size: 11px;
  font-weight: bold;
  white-space: nowrap;
}

.role-badge.user {
  background: #edf0f4;
  color: #596779;
}

.role-badge.admin {
  background: #e8f1ff;
  color: #2676c9;
}

.role-badge.superadmin {
  background: #eee8ff;
  color: #7952c7;
}

.status-badge.active {
  background: #e2f7ec;
  color: #15945d;
}

.status-badge.inactive {
  background: #ffe8e8;
  color: #d32f2f;
}

.actions {
  display: flex;
  gap: 7px;
}

.actions button {
  border: none;
  width: 31px;
  height: 31px;
  border-radius: 6px;
  cursor: pointer;
  font-size: 15px;
}

.btn-edit {
  background: #e8f1ff;
  color: #2676c9;
}

.btn-status {
  background: #fff2df;
  color: #c17a17;
}

.btn-delete {
  background: #ffe8e8;
  color: #d32f2f;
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
  font-size: 14px;
}

.message-success {
  background: #e2f7ec;
  color: #15945d;
}

.message-error {
  background: #ffe8e8;
  color: #d32f2f;
}

/* MODAL */

.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(20, 30, 45, 0.55);
  display: flex;
  justify-content: center;
  align-items: center;
  padding: 20px;
  z-index: 1000;
  overflow-y: auto;
}

.modal {
  background: white;
  width: 100%;
  max-width: 600px;
  border-radius: 12px;
  padding: 25px;
  box-shadow: 0 10px 35px rgba(0, 0, 0, 0.2);
  margin: auto;
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 25px;
}

.modal-header h2 {
  margin: 0 0 7px;
  font-size: 21px;
  color: #172b4d;
}

.modal-header p {
  margin: 0;
  color: #8290a0;
  font-size: 13px;
}

.btn-close {
  background: #f1f3f6;
  border: none;
  width: 32px;
  height: 32px;
  border-radius: 50%;
  font-size: 22px;
  cursor: pointer;
  color: #526171;
}

.form-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 17px;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.form-group.full-width {
  grid-column: 1 / -1;
}

.form-group label {
  font-size: 13px;
  font-weight: bold;
  color: #425466;
}

.form-group input:not([type="checkbox"]),
.form-group select {
  padding: 11px;
  border: 1px solid #dfe4ea;
  border-radius: 7px;
  outline: none;
  font-size: 13px;
}

.form-group input:focus,
.form-group select:focus {
  border-color: #16a085;
}

.checkbox-label {
  display: flex;
  align-items: center;
  gap: 9px;
  cursor: pointer;
}

.modal-actions {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  margin-top: 25px;
}

.btn-cancel {
  padding: 11px 17px;
  border: 1px solid #dfe4ea;
  background: white;
  border-radius: 7px;
  cursor: pointer;
  color: #526171;
}

@media (max-width: 1000px) {
  .stats-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 650px) {
  .content {
    padding: 15px;
  }

  .page-header,
  .section-header {
    align-items: flex-start;
    flex-direction: column;
  }

  .page-header h1 {
    font-size: 22px;
  }

  .stats-grid {
    grid-template-columns: 1fr;
  }

  .filters {
    flex-direction: column;
  }

  .user-section {
    padding: 15px;
  }

  .form-grid {
    grid-template-columns: 1fr;
  }

  .form-group.full-width {
    grid-column: auto;
  }

  .modal {
    padding: 18px;
  }
}
</style>
