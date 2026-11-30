
<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { apiGet, apiPut, apiPost, ApiError } from '@/utils/scripts/api'

interface Utilisateur {
  id: number
  username: string
  first_name: string
  last_name: string
  email: string
}

interface ParametresEntreprise {
  nom: string
  telephone: string
  email: string
  adresse: string
  devise: string
}

const chargement = ref(false)
const sauvegarde = ref(false)
const messageSucces = ref('')
const messageErreur = ref('')

const ongletActif = ref<'entreprise' | 'profil' | 'securite' | 'apparence'>('entreprise')

const utilisateur = ref<Utilisateur>({
  id: 0,
  username: '',
  first_name: '',
  last_name: '',
  email: ''
})

const entreprise = ref<ParametresEntreprise>({
  nom: 'Mon entreprise',
  telephone: '',
  email: '',
  adresse: '',
  devise: 'FCFA'
})

const motDePasse = ref({
  ancien: '',
  nouveau: '',
  confirmation: ''
})

const preferences = ref({
  modeSombre: false,
  notifications: true,
  notificationsStock: true,
  notificationsVentes: true
})

// Récupération du profil connecté
async function chargerProfil() {
  chargement.value = true
  messageErreur.value = ''

  try {
    utilisateur.value = await apiGet<Utilisateur>('/moi/')
  } catch (error) {
    messageErreur.value =
      error instanceof ApiError
        ? error.message
        : 'Impossible de récupérer les informations du profil.'
  } finally {
    chargement.value = false
  }
}

// Modification du profil utilisateur
async function sauvegarderProfil() {
  sauvegarde.value = true
  messageSucces.value = ''
  messageErreur.value = ''

  try {
    await apiPut('/modifier_utilisateur/' + utilisateur.value.id + '/', {
      first_name: utilisateur.value.first_name,
      last_name: utilisateur.value.last_name,
      email: utilisateur.value.email
    })

    messageSucces.value = 'Profil modifié avec succès.'
  } catch (error) {
    messageErreur.value =
      error instanceof ApiError
        ? error.message
        : 'Erreur lors de la modification du profil.'
  } finally {
    sauvegarde.value = false
  }
}

// Enregistrement des informations de l'entreprise
function sauvegarderEntreprise() {
  // Ces informations doivent être reliées à un modèle Django
  // et à une API avant de pouvoir être enregistrées en base.
  localStorage.setItem('parametres_entreprise', JSON.stringify(entreprise.value))

  messageSucces.value = 'Informations de l’entreprise enregistrées sur cet appareil.'
  messageErreur.value = ''
}

// Modification du mot de passe
async function changerMotDePasse() {
  messageSucces.value = ''
  messageErreur.value = ''

  if (!motDePasse.value.ancien || !motDePasse.value.nouveau) {
    messageErreur.value = 'Veuillez remplir tous les champs.'
    return
  }

  if (motDePasse.value.nouveau.length < 8) {
    messageErreur.value = 'Le nouveau mot de passe doit contenir au moins 8 caractères.'
    return
  }

  if (motDePasse.value.nouveau !== motDePasse.value.confirmation) {
    messageErreur.value = 'Les deux nouveaux mots de passe ne correspondent pas.'
    return
  }

  messageErreur.value =
    'La modification du mot de passe nécessite une route API Django dédiée.'
}

// Enregistrement des préférences
function sauvegarderPreferences() {
  localStorage.setItem('preferences_application', JSON.stringify(preferences.value))
  document.documentElement.classList.toggle('dark-mode', preferences.value.modeSombre)

  messageSucces.value = 'Préférences enregistrées.'
  messageErreur.value = ''
}

// Chargement des paramètres locaux
function chargerParametresLocaux() {
  const entrepriseStockee = localStorage.getItem('parametres_entreprise')
  const preferencesStockees = localStorage.getItem('preferences_application')

  if (entrepriseStockee) {
    entreprise.value = {
      ...entreprise.value,
      ...JSON.parse(entrepriseStockee)
    }
  }

  if (preferencesStockees) {
    preferences.value = {
      ...preferences.value,
      ...JSON.parse(preferencesStockees)
    }

    document.documentElement.classList.toggle('dark-mode', preferences.value.modeSombre)
  }
}

onMounted(() => {
  chargerProfil()
  chargerParametresLocaux()
})
</script>

<template>
  <main class="content">
    <header class="page-header">
      <div>
        <h1>Paramètres</h1>
        <p>Configurez les informations et les préférences de votre application.</p>
      </div>
    </header>

    <div v-if="messageSucces" class="message success">
      {{ messageSucces }}
    </div>

    <div v-if="messageErreur" class="message error">
      {{ messageErreur }}
    </div>

    <div class="settings-layout">
      <!-- MENU DES PARAMÈTRES -->
      <aside class="settings-menu">
        <button
          :class="{ active: ongletActif === 'entreprise' }"
          @click="ongletActif = 'entreprise'"
        >
          🏢 Informations entreprise
        </button>

        <button
          :class="{ active: ongletActif === 'profil' }"
          @click="ongletActif = 'profil'"
        >
          👤 Mon profil
        </button>

        <button
          :class="{ active: ongletActif === 'securite' }"
          @click="ongletActif = 'securite'"
        >
          🔒 Sécurité
        </button>

        <button
          :class="{ active: ongletActif === 'apparence' }"
          @click="ongletActif = 'apparence'"
        >
          🎨 Apparence
        </button>
      </aside>

      <!-- CONTENU DES PARAMÈTRES -->
      <section class="settings-panel">

        <!-- ENTREPRISE -->
        <div v-if="ongletActif === 'entreprise'">
          <h2>Informations de l'entreprise</h2>
          <p class="description">Configurez les informations générales de votre entreprise.</p>

          <form @submit.prevent="sauvegarderEntreprise">
            <div class="form-group">
              <label>Nom de l'entreprise</label>
              <input v-model="entreprise.nom" type="text" required />
            </div>

            <div class="form-group">
              <label>Téléphone</label>
              <input v-model="entreprise.telephone" type="tel" />
            </div>

            <div class="form-group">
              <label>Adresse e-mail</label>
              <input v-model="entreprise.email" type="email" />
            </div>

            <div class="form-group">
              <label>Adresse physique</label>
              <textarea v-model="entreprise.adresse" rows="3"></textarea>
            </div>

            <div class="form-group">
              <label>Devise</label>
              <select v-model="entreprise.devise">
                <option value="FCFA">Franc CFA (FCFA)</option>
                <option value="EUR">Euro (€)</option>
                <option value="USD">Dollar ($)</option>
              </select>
            </div>

            <button type="submit" class="btn-primary">
              Enregistrer les informations
            </button>
          </form>
        </div>

        <!-- PROFIL -->
        <div v-else-if="ongletActif === 'profil'">
          <h2>Mon profil</h2>
          <p class="description">Modifiez les informations de votre compte utilisateur.</p>

          <div v-if="chargement" class="loading">Chargement du profil...</div>

          <form v-else @submit.prevent="sauvegarderProfil">
            <div class="form-group">
              <label>Nom d'utilisateur</label>
              <input v-model="utilisateur.username" type="text" disabled />
            </div>

            <div class="form-group">
              <label>Nom</label>
              <input v-model="utilisateur.last_name" type="text" required />
            </div>

            <div class="form-group">
              <label>Prénom</label>
              <input v-model="utilisateur.first_name" type="text" />
            </div>

            <div class="form-group">
              <label>Adresse e-mail</label>
              <input v-model="utilisateur.email" type="email" />
            </div>

            <button type="submit" class="btn-primary" :disabled="sauvegarde">
              {{ sauvegarde ? 'Enregistrement...' : 'Enregistrer le profil' }}
            </button>
          </form>
        </div>

        <!-- SÉCURITÉ -->
        <div v-else-if="ongletActif === 'securite'">
          <h2>Sécurité du compte</h2>
          <p class="description">Modifiez votre mot de passe pour sécuriser votre compte.</p>

          <form @submit.prevent="changerMotDePasse">
            <div class="form-group">
              <label>Ancien mot de passe</label>
              <input v-model="motDePasse.ancien" type="password" required />
            </div>

            <div class="form-group">
              <label>Nouveau mot de passe</label>
              <input v-model="motDePasse.nouveau" type="password" required />
            </div>

            <div class="form-group">
              <label>Confirmer le nouveau mot de passe</label>
              <input v-model="motDePasse.confirmation" type="password" required />
            </div>

            <button type="submit" class="btn-primary">
              Modifier le mot de passe
            </button>
          </form>
        </div>

        <!-- APPARENCE -->
        <div v-else-if="ongletActif === 'apparence'">
          <h2>Apparence et notifications</h2>
          <p class="description">Personnalisez l'affichage et les notifications de l'application.</p>

          <div class="preference-item">
            <div>
              <strong>Mode sombre</strong>
              <p>Activer un affichage sombre.</p>
            </div>
            <input v-model="preferences.modeSombre" type="checkbox" />
          </div>

          <div class="preference-item">
            <div>
              <strong>Notifications générales</strong>
              <p>Recevoir les notifications de l'application.</p>
            </div>
            <input v-model="preferences.notifications" type="checkbox" />
          </div>

          <div class="preference-item">
            <div>
              <strong>Alertes de stock</strong>
              <p>Être informé lorsque le stock est faible.</p>
            </div>
            <input v-model="preferences.notificationsStock" type="checkbox" />
          </div>

          <div class="preference-item">
            <div>
              <strong>Notifications de ventes</strong>
              <p>Être informé des nouvelles ventes.</p>
            </div>
            <input v-model="preferences.notificationsVentes" type="checkbox" />
          </div>

          <button class="btn-primary" @click="sauvegarderPreferences">
            Enregistrer les préférences
          </button>
        </div>

      </section>
    </div>
  </main>
</template>

<style scoped>
.content {
  padding: 25px;
  color: #252525;
}

.page-header {
  margin-bottom: 25px;
}

.page-header h1 {
  margin: 0 0 8px;
  font-size: 28px;
  font-weight: 700;
}

.page-header p,
.description {
  color: #777;
  font-size: 14px;
}

.settings-layout {
  display: grid;
  grid-template-columns: 250px minmax(0, 1fr);
  gap: 20px;
  align-items: start;
}

.settings-menu,
.settings-panel {
  background: #fff;
  border: 1px solid #e8e8e8;
  border-radius: 12px;
  padding: 20px;
}

.settings-menu {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.settings-menu button {
  padding: 13px;
  border: none;
  border-radius: 8px;
  background: transparent;
  text-align: left;
  cursor: pointer;
  font-size: 14px;
  color: #555;
  transition: 0.2s;
}

.settings-menu button:hover,
.settings-menu button.active {
  background: #eef3ff;
  color: #2563eb;
  font-weight: 600;
}

.settings-panel h2 {
  margin: 0 0 8px;
  font-size: 21px;
}

.settings-panel form {
  margin-top: 25px;
  max-width: 650px;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-bottom: 18px;
}

.form-group label {
  font-size: 14px;
  font-weight: 600;
}

.form-group input,
.form-group textarea,
.form-group select {
  width: 100%;
  box-sizing: border-box;
  padding: 12px;
  border: 1px solid #ddd;
  border-radius: 8px;
  outline: none;
  font-size: 14px;
}

.form-group input:focus,
.form-group textarea:focus,
.form-group select:focus {
  border-color: #2563eb;
}

.form-group input:disabled {
  background: #f3f3f3;
  cursor: not-allowed;
}

.btn-primary {
  padding: 12px 18px;
  background: #2563eb;
  color: white;
  border: none;
  border-radius: 8px;
  cursor: pointer;
  font-weight: 600;
}

.btn-primary:hover {
  background: #1d4ed8;
}

.btn-primary:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.preference-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 15px;
  padding: 18px 0;
  border-bottom: 1px solid #eee;
}

.preference-item p {
  margin: 5px 0 0;
  color: #777;
  font-size: 13px;
}

.preference-item input {
  width: 18px;
  height: 18px;
  cursor: pointer;
}

.preference-item + .btn-primary {
  margin-top: 22px;
}

.message {
  padding: 13px 16px;
  border-radius: 8px;
  margin-bottom: 18px;
  font-size: 14px;
}

.success {
  background: #e9f8ef;
  color: #18743c;
}

.error {
  background: #fdecec;
  color: #b42318;
}

.loading {
  padding: 25px 0;
  color: #777;
}

@media (max-width: 800px) {
  .settings-layout {
    grid-template-columns: 1fr;
  }

  .settings-menu {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 480px) {
  .content {
    padding: 15px;
  }

  .settings-menu {
    grid-template-columns: 1fr;
  }

  .settings-panel,
  .settings-menu {
    padding: 15px;
  }
}
</style>
