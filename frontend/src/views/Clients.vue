
<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import {
  apiGet,
  apiPost,
  apiPut,
  apiDelete
} from '@/utils/scripts/api'
import { utilisateur } from '@/utils/scripts/auth'

interface Client {
  idClient: number
  code_client: string | null
  nom_prenom: string
  contact: string
  courriel: string | null
  region: string
  numero_cni: string | null
  adresse: string | null
  date_creation: string
  utilisateur?: number | {
    idUtilisateur: number
    nom_utilisateur: string
    prenom: string
    nom: string
  }
}

interface ClientFormulaire {
  code_client: string
  nom_prenom: string
  contact: string
  courriel: string
  region: string
  numero_cni: string
  adresse: string
  date_creation: string
}

const router = useRouter()

// =====================================================
// ÉTATS
// =====================================================

const clients = ref<Client[]>([])
const chargement = ref(false)
const enregistrement = ref(false)

const recherche = ref('')
const messageSucces = ref('')
const messageErreur = ref('')

const modalOuvert = ref(false)
const modeModification = ref(false)
const clientSelectionne = ref<number | null>(null)

const maintenant = ref(new Date())
let intervalleHorloge: ReturnType<typeof setInterval> | null = null

const formulaire = ref<ClientFormulaire>({
  code_client: '',
  nom_prenom: '',
  contact: '',
  courriel: '',
  region: '',
  numero_cni: '',
  adresse: '',
  date_creation: ''
})

// =====================================================
// UTILISATEUR CONNECTÉ
// =====================================================

const nomUtilisateur = computed(() => {
  const u = utilisateur.value

  if (!u) return 'Utilisateur connecté'

  return `${u.prenom ?? ''} ${u.nom ?? ''}`.trim()
    || u.nom_utilisateur
    || 'Utilisateur connecté'
})

// =====================================================
// DATE ET HEURE
// =====================================================

const dateHeureActuelle = computed(() => {
  return maintenant.value.toLocaleString('fr-FR', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit'
  })
})

function obtenirDateISO(): string {
  return new Date().toISOString()
}

function formaterDate(date: string | null | undefined): string {
  if (!date) return 'Non renseignée'

  const valeur = new Date(date)

  if (Number.isNaN(valeur.getTime())) return 'Non renseignée'

  return valeur.toLocaleString('fr-FR', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit'
  })
}

// =====================================================
// GÉNÉRATION AUTOMATIQUE DU CODE CLIENT
// =====================================================

function genererCodeClient(): string {
  let plusGrandNumero = 0

  for (const client of clients.value) {
    const code = client.code_client ?? ''
    const correspondance = code.match(/^Cli-(\d+)$/i)

    if (correspondance) {
      const numero = Number(correspondance[1])

      if (numero > plusGrandNumero) {
        plusGrandNumero = numero
      }
    }
  }

  return `Cli-${plusGrandNumero + 1}`
}

// =====================================================
// RECHARGEMENT DES CLIENTS
// =====================================================

async function chargerClients() {
  chargement.value = true
  messageErreur.value = ''

  try {
    const resultat = await apiGet<Client[]>('/clients/')

    clients.value = Array.isArray(resultat) ? resultat : []
  } catch (erreur: any) {
    messageErreur.value =
      erreur?.message || 'Impossible de charger les clients.'
  } finally {
    chargement.value = false
  }
}

// =====================================================
// RECHERCHE
// =====================================================

const clientsFiltres = computed(() => {
  const terme = recherche.value.trim().toLowerCase()

  if (!terme) return clients.value

  return clients.value.filter(client => {
    return [
      client.code_client,
      client.nom_prenom,
      client.contact,
      client.courriel,
      client.region,
      client.numero_cni,
      client.adresse
    ].some(valeur => String(valeur ?? '').toLowerCase().includes(terme))
  })
})

const totalClients = computed(() => clients.value.length)

// =====================================================
// OUVERTURE DU FORMULAIRE
// =====================================================

function reinitialiserFormulaire() {
  formulaire.value = {
    code_client: genererCodeClient(),
    nom_prenom: '',
    contact: '',
    courriel: '',
    region: '',
    numero_cni: '',
    adresse: '',
    date_creation: obtenirDateISO()
  }
}

function ouvrirAjout() {
  modeModification.value = false
  clientSelectionne.value = null

  reinitialiserFormulaire()

  modalOuvert.value = true
  messageErreur.value = ''
  messageSucces.value = ''
}

function ouvrirModification(client: Client) {
  modeModification.value = true
  clientSelectionne.value = client.idClient

  formulaire.value = {
    code_client: client.code_client ?? '',
    nom_prenom: client.nom_prenom ?? '',
    contact: client.contact ?? '',
    courriel: client.courriel ?? '',
    region: client.region ?? '',
    numero_cni: client.numero_cni ?? '',
    adresse: client.adresse ?? '',
    date_creation: client.date_creation ?? obtenirDateISO()
  }

  modalOuvert.value = true
  messageErreur.value = ''
  messageSucces.value = ''
}

function fermerModal() {
  modalOuvert.value = false
}

// =====================================================
// VALIDATION DU FORMULAIRE
// =====================================================

function validerFormulaire(): boolean {
  if (!formulaire.value.nom_prenom.trim()) {
    messageErreur.value = 'Veuillez saisir le nom et prénom du client.'
    return false
  }

  if (!formulaire.value.contact.trim()) {
    messageErreur.value = 'Veuillez saisir le contact du client.'
    return false
  }

  if (!formulaire.value.region.trim()) {
    messageErreur.value = 'Veuillez renseigner la région du client.'
    return false
  }

  if (formulaire.value.courriel.trim()) {
    const emailValide = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(
      formulaire.value.courriel.trim()
    )

    if (!emailValide) {
      messageErreur.value = 'Veuillez saisir une adresse courriel valide.'
      return false
    }
  }

  return true
}

// =====================================================
// ENREGISTREMENT / MODIFICATION
// =====================================================

async function enregistrerClient() {
  messageErreur.value = ''
  messageSucces.value = ''

  if (!validerFormulaire()) return

  enregistrement.value = true

  const donnees = {
    code_client: formulaire.value.code_client,
    nom_prenom: formulaire.value.nom_prenom.trim(),
    contact: formulaire.value.contact.trim(),
    courriel: formulaire.value.courriel.trim() || null,
    region: formulaire.value.region.trim(),
    numero_cni: formulaire.value.numero_cni.trim() || null,
    adresse: formulaire.value.adresse.trim() || null,
    date_creation: formulaire.value.date_creation
  }

  try {
    if (modeModification.value && clientSelectionne.value !== null) {
      await apiPut(
        `/modifier_client/${clientSelectionne.value}/`,
        donnees
      )

      messageSucces.value = 'Client modifié avec succès.'
    } else {
      // Le code est généré automatiquement avant l'envoi.
      donnees.code_client = genererCodeClient()

      const clientCree = await apiPost<Client>(
        '/clients/',
        donnees
      )

      messageSucces.value = 'Client enregistré avec succès.'

      await chargerClients()

      modalOuvert.value = false

      // Redirection vers les contrats avec le client sélectionné.
      if (clientCree?.code_client) {
        router.push({
          name: 'contrats',
          query: {
            client: clientCree.code_client
          }
        })
      }

      return
    }

    await chargerClients()
    modalOuvert.value = false

  } catch (erreur: any) {
    messageErreur.value =
      erreur?.message || 'Une erreur est survenue lors de l’enregistrement.'
  } finally {
    enregistrement.value = false
  }
}

// =====================================================
// SUPPRESSION
// =====================================================

async function supprimerClient(client: Client) {
  const confirmation = window.confirm(
    `Voulez-vous vraiment supprimer le client ${client.nom_prenom} (${client.code_client}) ?`
  )

  if (!confirmation) return

  messageErreur.value = ''
  messageSucces.value = ''

  try {
    await apiDelete(`/supprimer_client/${client.idClient}/`)

    messageSucces.value = 'Client supprimé avec succès.'

    await chargerClients()
  } catch (erreur: any) {
    messageErreur.value =
      erreur?.message || 'Impossible de supprimer ce client.'
  }
}

// =====================================================
// INITIALISATION
// =====================================================

onMounted(() => {
  chargerClients()

  intervalleHorloge = setInterval(() => {
    maintenant.value = new Date()
  }, 1000)
})

onUnmounted(() => {
  if (intervalleHorloge) {
    clearInterval(intervalleHorloge)
  }
})
</script>

<template>
  <div class="page-clients">

    <!-- EN-TÊTE -->
    <header class="page-header">
      <div>
        <span class="sur-titre">GESTION COMMERCIALE</span>
        <h1>Gestion des clients</h1>
        <p>Enregistrer, consulter et gérer les clients du CNRA.</p>
      </div>

      <button class="btn-ajouter" @click="ouvrirAjout">
        <span class="plus">＋</span>
        Nouveau client
      </button>
    </header>

    <!-- MESSAGES -->
    <div v-if="messageSucces" class="message succes">
      <span>✓</span>
      {{ messageSucces }}
      <button @click="messageSucces = ''">×</button>
    </div>

    <div v-if="messageErreur" class="message erreur">
      <span>!</span>
      {{ messageErreur }}
      <button @click="messageErreur = ''">×</button>
    </div>

    <!-- STATISTIQUES -->
    <section class="statistiques">
      <div class="stat-card">
        <div class="stat-icon">♙</div>
        <div>
          <span class="stat-label">Total des clients</span>
          <strong>{{ totalClients }}</strong>
        </div>
      </div>

      <div class="stat-card">
        <div class="stat-icon vert">⌕</div>
        <div>
          <span class="stat-label">Résultats affichés</span>
          <strong>{{ clientsFiltres.length }}</strong>
        </div>
      </div>

      <div class="stat-card date-card">
        <div class="stat-icon bleu">◷</div>
        <div>
          <span class="stat-label">Date et heure actuelles</span>
          <strong>{{ dateHeureActuelle }}</strong>
        </div>
      </div>
    </section>

    <!-- LISTE DES CLIENTS -->
    <section class="contenu">
      <div class="liste-entete">
        <div>
          <h2>Liste des clients</h2>
          <p>Retrouvez les clients enregistrés dans le système.</p>
        </div>

        <div class="recherche">
          <span>⌕</span>
          <input
            v-model="recherche"
            type="search"
            placeholder="Rechercher un client..."
          />
        </div>
      </div>

      <div v-if="chargement" class="etat-vide">
        Chargement des clients...
      </div>

      <div
        v-else-if="clientsFiltres.length === 0"
        class="etat-vide"
      >
        <div class="vide-icon">♙</div>
        <h3>Aucun client trouvé</h3>
        <p>
          {{ recherche
            ? 'Aucun client ne correspond à votre recherche.'
            : 'Vous n’avez pas encore enregistré de client.' }}
        </p>

        <button
          v-if="!recherche"
          class="btn-ajouter petit"
          @click="ouvrirAjout"
        >
          Ajouter un client
        </button>
      </div>

      <div v-else class="table-responsive">
        <table>
          <thead>
            <tr>
              <th>Code client</th>
              <th>Nom et prénom</th>
              <th>Contact</th>
              <th>Région</th>
              <th>Courriel</th>
              <th>Date de création</th>
              <th>Actions</th>
            </tr>
          </thead>

          <tbody>
            <tr
              v-for="client in clientsFiltres"
              :key="client.idClient"
            >
              <td>
                <span class="code-client">
                  {{ client.code_client || 'Non attribué' }}
                </span>
              </td>

              <td class="nom-client">
                {{ client.nom_prenom }}
              </td>

              <td>{{ client.contact }}</td>

              <td>{{ client.region }}</td>

              <td>{{ client.courriel || '—' }}</td>

              <td>{{ formaterDate(client.date_creation) }}</td>

              <td>
                <div class="actions">
                  <button
                    class="btn-action modifier"
                    title="Modifier"
                    @click="ouvrirModification(client)"
                  >
                    ✎
                  </button>

                  <button
                    class="btn-action supprimer"
                    title="Supprimer"
                    @click="supprimerClient(client)"
                  >
                    ×
                  </button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <!-- FORMULAIRE MODAL -->
    <div
      v-if="modalOuvert"
      class="modal-overlay"
      @click.self="fermerModal"
    >
      <div class="modal">

        <div class="modal-header">
          <div>
            <span class="sur-titre">
              {{ modeModification ? 'MODIFICATION' : 'NOUVEL ENREGISTREMENT' }}
            </span>

            <h2>
              {{ modeModification ? 'Modifier le client' : 'Ajouter un client' }}
            </h2>

            <p>Renseignez les informations du client.</p>
          </div>

          <button class="btn-fermer" @click="fermerModal">
            ×
          </button>
        </div>

        <form @submit.prevent="enregistrerClient">

          <!-- CODE ET DATE -->
          <div class="bloc-informations">
            <div class="champ">
              <label>Code client</label>
              <input
                v-model="formulaire.code_client"
                type="text"
                readonly
                class="champ-automatique"
              />
              <small>
                Code généré automatiquement par le système.
              </small>
            </div>

            <div class="champ">
              <label>Date et heure de création</label>
              <input
                :value="formaterDate(formulaire.date_creation)"
                type="text"
                readonly
                class="champ-automatique"
              />
              <small>
                Date et heure enregistrées pour ce client.
              </small>
            </div>
          </div>

          <div class="separateur">
            Informations personnelles
          </div>

          <!-- NOM -->
          <div class="champ">
            <label for="nom_prenom">
              Nom et prénom <span class="obligatoire">*</span>
            </label>

            <input
              id="nom_prenom"
              v-model="formulaire.nom_prenom"
              type="text"
              placeholder="Exemple : YAO Stéphane Othniel"
              required
            />
          </div>

          <!-- CONTACT ET CNI -->
          <div class="grille-champs">
            <div class="champ">
              <label for="contact">
                Contact <span class="obligatoire">*</span>
              </label>

              <input
                id="contact"
                v-model="formulaire.contact"
                type="tel"
                placeholder="Exemple : 0700000000"
                required
              />
            </div>

            <div class="champ">
              <label for="numero_cni">
                Numéro CNI
              </label>

              <input
                id="numero_cni"
                v-model="formulaire.numero_cni"
                type="text"
                placeholder="Numéro de la pièce"
              />
            </div>
          </div>

          <!-- COURRIEL -->
          <div class="champ">
            <label for="courriel">Courriel</label>

            <input
              id="courriel"
              v-model="formulaire.courriel"
              type="email"
              placeholder="Exemple : client@email.com"
            />
          </div>

          <!-- REGION -->
          <div class="champ">
            <label for="region">
              Région <span class="obligatoire">*</span>
            </label>

            <input
              id="region"
              v-model="formulaire.region"
              type="text"
              placeholder="Exemple : Sud-Bandama"
              required
            />
          </div>

          <!-- ADRESSE -->
          <div class="champ">
            <label for="adresse">Adresse</label>

            <textarea
              id="adresse"
              v-model="formulaire.adresse"
              rows="3"
              placeholder="Adresse ou localisation du client..."
            ></textarea>
          </div>

          <!-- UTILISATEUR -->
          <div class="information-utilisateur">
            <span>Enregistré par :</span>
            <strong>{{ nomUtilisateur }}</strong>
          </div>

          <div
            v-if="messageErreur"
            class="message erreur erreur-formulaire"
          >
            {{ messageErreur }}
          </div>

          <!-- BOUTONS -->
          <div class="modal-actions">
            <button
              type="button"
              class="btn-annuler"
              @click="fermerModal"
              :disabled="enregistrement"
            >
              Annuler
            </button>

            <button
              type="submit"
              class="btn-enregistrer"
              :disabled="enregistrement"
            >
              {{
                enregistrement
                  ? 'Enregistrement...'
                  : modeModification
                    ? 'Enregistrer les modifications'
                    : 'Enregistrer le client'
              }}
            </button>
          </div>

        </form>
      </div>
    </div>

  </div>
</template>

<style scoped>
.page-clients {
  padding: 25px;
  color: #26352c;
  background: #f7faf7;
  min-height: 100%;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 20px;
  margin-bottom: 25px;
}

.sur-titre {
  display: block;
  color: #23834a;
  font-size: 11px;
  font-weight: 800;
  letter-spacing: 1.3px;
  margin-bottom: 7px;
}

.page-header h1 {
  font-size: 27px;
  margin: 0 0 7px;
  font-weight: 750;
}

.page-header p,
.liste-entete p,
.modal-header p {
  margin: 0;
  color: #78847c;
  font-size: 13px;
}

.btn-ajouter,
.btn-enregistrer {
  background: #218348;
  color: white;
  border: none;
  border-radius: 8px;
  padding: 12px 18px;
  font-weight: 650;
  cursor: pointer;
  transition: 0.2s;
}

.btn-ajouter:hover,
.btn-enregistrer:hover {
  background: #176b39;
}

.plus {
  font-size: 19px;
  margin-right: 7px;
}

.statistiques {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
  margin-bottom: 24px;
}

.stat-card {
  background: white;
  border: 1px solid #e9eee9;
  border-radius: 11px;
  padding: 19px;
  display: flex;
  align-items: center;
  gap: 14px;
}

.stat-icon {
  background: #eaf5ed;
  color: #218348;
  width: 43px;
  height: 43px;
  border-radius: 10px;
  display: grid;
  place-items: center;
  font-size: 24px;
}

.stat-icon.vert {
  background: #eaf5ed;
}

.stat-icon.bleu {
  color: #3579ad;
  background: #edf5fb;
}

.stat-label {
  display: block;
  color: #78847c;
  font-size: 12px;
  margin-bottom: 6px;
}

.stat-card strong {
  display: block;
  font-size: 21px;
}

.date-card strong {
  font-size: 14px;
}

.contenu {
  background: white;
  border: 1px solid #e9eee9;
  border-radius: 12px;
  padding: 22px;
}

.liste-entete {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 20px;
  margin-bottom: 22px;
}

.liste-entete h2 {
  font-size: 18px;
  margin: 0 0 6px;
}

.recherche {
  display: flex;
  align-items: center;
  gap: 9px;
  width: 290px;
  padding: 0 12px;
  border: 1px solid #dfe7e0;
  border-radius: 8px;
  color: #78847c;
}

.recherche input {
  border: none;
  outline: none;
  padding: 11px 0;
  width: 100%;
  font-size: 13px;
  background: transparent;
}

.table-responsive {
  width: 100%;
  overflow-x: auto;
}

table {
  border-collapse: collapse;
  width: 100%;
  min-width: 850px;
  text-align: left;
}

thead {
  background: #f4f8f4;
}

th {
  color: #68766c;
  font-size: 11px;
  font-weight: 750;
  text-transform: uppercase;
  padding: 14px 12px;
  white-space: nowrap;
}

td {
  padding: 15px 12px;
  border-bottom: 1px solid #edf1ed;
  font-size: 12px;
  color: #59665d;
}

tbody tr:hover {
  background: #fbfdfb;
}

.code-client {
  color: #218348;
  background: #eaf5ed;
  border-radius: 5px;
  padding: 6px 9px;
  font-weight: 750;
  white-space: nowrap;
}

.nom-client {
  color: #26352c;
  font-weight: 650;
}

.actions {
  display: flex;
  gap: 7px;
}

.btn-action {
  border: none;
  width: 30px;
  height: 30px;
  border-radius: 6px;
  cursor: pointer;
  font-size: 17px;
}

.modifier {
  color: #2475a8;
  background: #edf6fc;
}

.supprimer {
  color: #d64c4c;
  background: #fff0f0;
}

.etat-vide {
  padding: 45px 15px;
  text-align: center;
  color: #77847a;
  font-size: 13px;
}

.etat-vide h3 {
  color: #35463a;
  margin-bottom: 7px;
}

.vide-icon {
  font-size: 35px;
  color: #9bb5a0;
}

.petit {
  margin-top: 15px;
  padding: 9px 14px;
}

.message {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 15px;
  margin-bottom: 15px;
  border-radius: 7px;
  font-size: 13px;
}

.message button {
  margin-left: auto;
  border: none;
  background: transparent;
  cursor: pointer;
  font-size: 18px;
}

.succes {
  color: #176b39;
  background: #eaf6ed;
  border: 1px solid #cce9d3;
}

.erreur {
  color: #b52f2f;
  background: #fff0f0;
  border: 1px solid #f3d0d0;
}

.modal-overlay {
  position: fixed;
  inset: 0;
  z-index: 1000;
  background: rgba(20, 35, 25, 0.55);
  display: flex;
  justify-content: center;
  align-items: center;
  padding: 20px;
  overflow-y: auto;
}

.modal {
  background: white;
  border-radius: 13px;
  width: 100%;
  max-width: 650px;
  max-height: 92vh;
  overflow-y: auto;
  padding: 25px;
  box-shadow: 0 15px 50px rgba(0, 0, 0, 0.18);
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 23px;
}

.modal-header h2 {
  font-size: 21px;
  margin: 0 0 7px;
}

.btn-fermer {
  border: none;
  background: #f1f4f1;
  color: #59665d;
  width: 32px;
  height: 32px;
  border-radius: 7px;
  font-size: 22px;
  cursor: pointer;
}

.bloc-informations {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 15px;
  padding: 15px;
  background: #f5faf6;
  border: 1px solid #e1eee4;
  border-radius: 9px;
}

.champ {
  display: flex;
  flex-direction: column;
  gap: 7px;
  margin-bottom: 16px;
}

.bloc-informations .champ {
  margin: 0;
}

.champ label {
  color: #46554a;
  font-size: 12px;
  font-weight: 700;
}

.champ input,
.champ textarea {
  width: 100%;
  box-sizing: border-box;
  border: 1px solid #dce5dd;
  border-radius: 7px;
  padding: 11px 12px;
  outline: none;
  font-size: 13px;
  color: #344239;
  font-family: inherit;
}

.champ input:focus,
.champ textarea:focus {
  border-color: #218348;
  box-shadow: 0 0 0 2px rgba(33, 131, 72, 0.08);
}

.champ-automatique {
  background: #eaf5ed !important;
  color: #176b39 !important;
  font-weight: 750;
  cursor: not-allowed;
}

.champ small {
  color: #7d8a80;
  font-size: 10px;
}

.obligatoire {
  color: #d64c4c;
}

.separateur {
  color: #218348;
  font-weight: 750;
  font-size: 12px;
  padding: 19px 0 14px;
}

.grille-champs {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 15px;
}

.information-utilisateur {
  display: flex;
  justify-content: space-between;
  gap: 10px;
  padding: 12px;
  margin: 5px 0 18px;
  background: #f5f8f5;
  border-radius: 7px;
  color: #718075;
  font-size: 12px;
}

.information-utilisateur strong {
  color: #344239;
}

.erreur-formulaire {
  margin-bottom: 15px;
}

.modal-actions {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  padding-top: 17px;
  border-top: 1px solid #edf1ed;
}

.btn-annuler {
  border: 1px solid #dce5dd;
  background: white;
  color: #56635a;
  border-radius: 7px;
  padding: 11px 17px;
  cursor: pointer;
}

.btn-enregistrer:disabled,
.btn-annuler:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

@media (max-width: 850px) {
  .statistiques {
    grid-template-columns: 1fr 1fr;
  }

  .date-card {
    grid-column: span 2;
  }
}

@media (max-width: 600px) {
  .page-clients {
    padding: 15px;
  }

  .page-header {
    align-items: flex-start;
    flex-direction: column;
  }

  .page-header h1 {
    font-size: 22px;
  }

  .statistiques {
    grid-template-columns: 1fr;
  }

  .date-card {
    grid-column: auto;
  }

  .liste-entete {
    align-items: stretch;
    flex-direction: column;
  }

  .recherche {
    width: auto;
  }

  .contenu {
    padding: 15px;
  }

  .modal {
    padding: 18px;
  }

  .bloc-informations,
  .grille-champs {
    grid-template-columns: 1fr;
  }

  .modal-actions {
    flex-direction: column-reverse;
  }

  .modal-actions button {
    width: 100%;
  }

  .information-utilisateur {
    flex-direction: column;
  }
}
</style>
