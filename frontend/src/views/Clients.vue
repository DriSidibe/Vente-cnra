

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import {
    apiGet,
    apiPost,
    apiPut,
    apiDelete
} from '@/utils/scripts/api'
import { utilisateur } from '@/utils/scripts/auth'

const router = useRouter()

interface Client {
    id?: number
    codeclient: string
    nom_prenom: string
    contact: string
    email: string
    region: string
    utilisateur_nom?: string
}

interface FormulaireClient {
    nom: string
    prenoms: string
    contact: string
    email: string
    region: string
}

const clients = ref<Client[]>([])
const chargement = ref(false)
const enregistrement = ref(false)
const recherche = ref('')
const formulaireOuvert = ref(false)
const modeModification = ref(false)
const clientSelectionne = ref<Client | null>(null)

const erreur = ref('')
const succes = ref('')

const formulaire = ref<FormulaireClient>({
    nom: '',
    prenoms: '',
    contact: '',
    email: '',
    region: ''
})

/* UTILISATEUR CONNECTÉ */
const nomUtilisateur = computed(() => {
    const u = utilisateur.value

    if (!u) return 'Utilisateur connecté'

    return `${u.first_name ?? ''} ${u.last_name ?? ''}`.trim()
        || u.username
        || 'Utilisateur connecté'
})

/* EXTRACTION DES DONNÉES DE L'API */
function extraireListe<T>(reponse: unknown): T[] {
    if (Array.isArray(reponse)) {
        return reponse as T[]
    }

    if (reponse && typeof reponse === 'object') {
        const objet = reponse as Record<string, unknown>

        if (Array.isArray(objet.results)) {
            return objet.results as T[]
        }

        if (Array.isArray(objet.data)) {
            return objet.data as T[]
        }

        if (Array.isArray(objet.clients)) {
            return objet.clients as T[]
        }
    }

    return []
}

function extraireClient(reponse: unknown): Client | null {
    if (!reponse || typeof reponse !== 'object') {
        return null
    }

    const objet = reponse as Record<string, unknown>

    if (typeof objet.codeclient === 'string') {
        return objet as unknown as Client
    }

    if (objet.data && typeof objet.data === 'object') {
        const donnees = objet.data as Record<string, unknown>

        if (typeof donnees.codeclient === 'string') {
            return donnees as unknown as Client
        }
    }

    return null
}

/* GÉNÉRATION DU CODE CLIENT */
const prochainCode = computed(() => {
    const numeros = clients.value.map(client => {
        const correspondance = client.codeclient?.match(/^Cli-(\d+)$/)
        return correspondance ? Number(correspondance[1]) : 0
    })

    const maximum = Math.max(0, ...numeros)

    return `Cli-${String(maximum + 1).padStart(6, '0')}`
})

/* RECHERCHE */
const clientsFiltres = computed(() => {
    const terme = recherche.value.toLowerCase().trim()

    if (!terme) return clients.value

    return clients.value.filter(client =>
        [
            client.codeclient,
            client.nom_prenom,
            client.contact,
            client.email,
            client.region
        ].some(valeur =>
            String(valeur ?? '').toLowerCase().includes(terme)
        )
    )
})

/* CHARGEMENT DES CLIENTS */
async function chargerClients(): Promise<boolean> {
    chargement.value = true
    erreur.value = ''

    try {
        const reponse = await apiGet<unknown>('/clients/')

        clients.value = extraireListe<Client>(reponse)

        return true
    } catch (e) {
        erreur.value = e instanceof Error
            ? e.message
            : 'Impossible de charger les clients.'

        return false
    } finally {
        chargement.value = false
    }
}

/* OUVRIR LE FORMULAIRE D'AJOUT */
function ouvrirAjout() {
    modeModification.value = false
    clientSelectionne.value = null

    formulaire.value = {
        nom: '',
        prenoms: '',
        contact: '',
        email: '',
        region: ''
    }

    erreur.value = ''
    succes.value = ''
    formulaireOuvert.value = true
}

/* OUVRIR LE FORMULAIRE DE MODIFICATION */
function ouvrirModification(client: Client) {
    modeModification.value = true
    clientSelectionne.value = client

    const parties = (client.nom_prenom || '').trim().split(/\s+/)

    formulaire.value = {
        nom: parties[0] || '',
        prenoms: parties.slice(1).join(' '),
        contact: client.contact || '',
        email: client.email || '',
        region: client.region || ''
    }

    erreur.value = ''
    succes.value = ''
    formulaireOuvert.value = true
}

/* FERMER LE FORMULAIRE */
function fermerFormulaire() {
    if (enregistrement.value) return

    formulaireOuvert.value = false
    erreur.value = ''
}

/* ENREGISTRER OU MODIFIER UN CLIENT */
async function enregistrerClient() {
    erreur.value = ''
    succes.value = ''

    const nom = formulaire.value.nom.trim()
    const prenoms = formulaire.value.prenoms.trim()
    const contact = formulaire.value.contact.trim()
    const email = formulaire.value.email.trim()
    const region = formulaire.value.region.trim()

    if (!nom || !prenoms) {
        erreur.value = 'Veuillez renseigner le nom et les prénoms.'
        return
    }

    if (!contact) {
        erreur.value = 'Veuillez renseigner le contact du client.'
        return
    }

    if (!region) {
        erreur.value = 'Veuillez renseigner la région du client.'
        return
    }

    if (!modeModification.value && clients.value.some(
        client => client.contact.trim() === contact
    )) {
        erreur.value = 'Un client possède déjà ce contact.'
        return
    }

    if (modeModification.value && !clientSelectionne.value) {
        erreur.value = 'Aucun client sélectionné pour la modification.'
        return
    }

    const codeClientGenere = prochainCode.value

    const donnees = {
        codeclient: modeModification.value
            ? clientSelectionne.value?.codeclient
            : codeClientGenere,

        nom_prenom: `${nom} ${prenoms}`,
        contact,
        email,
        region
    }

    enregistrement.value = true

    try {
        if (modeModification.value && clientSelectionne.value) {
            const identifiant = clientSelectionne.value.id
                ?? clientSelectionne.value.codeclient

            await apiPut(
                `/modifier_client/${identifiant}/`,
                donnees
            )

            const rechargementReussi = await chargerClients()

            if (!rechargementReussi) return

            formulaireOuvert.value = false
            succes.value = 'Client modifié avec succès.'

        } else {
            /* CRÉATION DU CLIENT */
            const reponse = await apiPost<unknown>(
                '/clients/',
                donnees
            )

            const nouveauClient = extraireClient(reponse)

            /* RECHARGEMENT DE LA LISTE */
            const rechargementReussi = await chargerClients()

            if (!rechargementReussi) {
                erreur.value =
                    'Le client a été créé, mais la liste n’a pas pu être actualisée.'
                return
            }

            /* RETROUVER LE CLIENT CRÉÉ */
            const clientCree = nouveauClient
                ? clients.value.find(
                    client => client.codeclient === nouveauClient.codeclient
                ) ?? nouveauClient
                : clients.value.find(
                    client => client.codeclient === codeClientGenere
                )

            if (!clientCree) {
                erreur.value =
                    'Le client a été enregistré, mais son code n’a pas pu être retrouvé. Vérifie la réponse de l’API.'
                return
            }

            formulaireOuvert.value = false

            /* REDIRECTION VERS LES CONTRATS */
            await router.push({
                name: 'contrats',
                query: {
                    client: clientCree.codeclient
                }
            })
        }

    } catch (e: any) {
    console.error("Erreur création client :", e)
    console.error("Détails Django :", e?.response?.data)

    erreur.value = JSON.stringify(
        e?.response?.data ?? e?.message ?? e,
        null,
        2
    )
}
}

/* SUPPRIMER UN CLIENT */
async function supprimerClient(client: Client) {
    const confirmation = window.confirm(
        `Voulez-vous vraiment supprimer le client ${client.nom_prenom} (${client.codeclient}) ?`
    )

    if (!confirmation) return

    erreur.value = ''
    succes.value = ''

    try {
        const identifiant = client.id ?? client.codeclient

        await apiDelete(`/supprimer_client/${identifiant}/`)

        const rechargementReussi = await chargerClients()

        if (rechargementReussi) {
            succes.value = 'Client supprimé avec succès.'
        }

    } catch (e) {
        erreur.value = e instanceof Error
            ? e.message
            : 'Impossible de supprimer ce client.'
    }
}

/* INITIALISATION */
onMounted(async () => {
    await chargerClients()
})
</script>


<template>
    <div class="page-clients">

        <!-- EN-TÊTE -->
        <div class="entete">
            <div>
                <h1>Gestion des clients</h1>
                <p>Enregistrement et suivi des clients</p>
            </div>

            <button class="btn-ajouter" @click="ouvrirAjout">
                <span>＋</span>
                Nouveau client
            </button>
        </div>

        <!-- STATISTIQUES -->
        <div class="statistiques">
            <div class="stat-card">
                <div class="stat-icon vert">👥</div>
                <div>
                    <span>Total clients</span>
                    <h2>{{ clients.length }}</h2>
                </div>
            </div>

            <div class="stat-card">
                <div class="stat-icon orange">🔎</div>
                <div>
                    <span>Résultats affichés</span>
                    <h2>{{ clientsFiltres.length }}</h2>
                </div>
            </div>
        </div>

        <!-- MESSAGES -->
        <div v-if="erreur" class="message erreur">
            <span>⚠️</span>
            {{ erreur }}
            <button @click="erreur = ''">×</button>
        </div>

        <div v-if="succes" class="message succes">
            <span>✓</span>
            {{ succes }}
            <button @click="succes = ''">×</button>
        </div>

        <!-- LISTE DES CLIENTS -->
        <section class="conteneur-tableau">

            <div class="tableau-entete">
                <div>
                    <h2>Liste des clients</h2>
                    <p>Consultez et gérez vos clients</p>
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

            <div v-if="chargement" class="chargement">
                Chargement des clients...
            </div>

            <div v-else-if="clientsFiltres.length === 0" class="vide">
                <span>👥</span>
                <h3>Aucun client trouvé</h3>
                <p>
                    {{
                        recherche
                            ? 'Aucun résultat ne correspond à votre recherche.'
                            : 'Commencez par enregistrer votre premier client.'
                    }}
                </p>
            </div>

            <div v-else class="tableau-responsive">
                <table>
                    <thead>
                        <tr>
                            <th>Code client</th>
                            <th>Nom et prénoms</th>
                            <th>Contact</th>
                            <th>E-mail</th>
                            <th>Région</th>
                            <th>Actions</th>
                        </tr>
                    </thead>

                    <tbody>
                        <tr
                            v-for="client in clientsFiltres"
                            :key="client.id ?? client.codeclient"
                        >
                            <td>
                                <span class="code-client">
                                    {{ client.codeclient }}
                                </span>
                            </td>

                            <td class="nom-client">
                                {{ client.nom_prenom }}
                            </td>

                            <td>{{ client.contact }}</td>

                            <td>{{ client.email || 'Non renseigné' }}</td>

                            <td>{{ client.region }}</td>

                            <td>
                                <div class="actions">
                                    <button
                                        class="btn-modifier"
                                        title="Modifier"
                                        @click="ouvrirModification(client)"
                                    >
                                        ✏️
                                    </button>

                                    <button
                                        class="btn-supprimer"
                                        title="Supprimer"
                                        @click="supprimerClient(client)"
                                    >
                                        🗑️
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
            v-if="formulaireOuvert"
            class="modal-overlay"
            @click.self="fermerFormulaire"
        >
            <div class="modal">

                <div class="modal-entete">
                    <div>
                        <h2>
                            {{
                                modeModification
                                    ? 'Modifier un client'
                                    : 'Nouveau client'
                            }}
                        </h2>

                        <p>
                            {{
                                modeModification
                                    ? 'Modifier les informations du client'
                                    : 'Renseigner les informations du nouveau client'
                            }}
                        </p>
                    </div>

                    <button
                        class="btn-fermer"
                        type="button"
                        @click="fermerFormulaire"
                        :disabled="enregistrement"
                    >
                        ×
                    </button>
                </div>

                <form @submit.prevent="enregistrerClient">

                    <!-- CODE CLIENT -->
                    <div class="champ">
                        <label>Code client</label>

                        <input
                            type="text"
                            :value="
                                modeModification
                                    ? clientSelectionne?.codeclient
                                    : prochainCode
                            "
                            readonly
                            class="champ-code"
                        />

                        <small>
                            Le code client est attribué automatiquement.
                        </small>
                    </div>

                    <!-- NOM ET PRÉNOMS -->
                    <div class="grille-formulaire">

                        <div class="champ">
                            <label for="nom">
                                Nom <span>*</span>
                            </label>

                            <input
                                id="nom"
                                v-model="formulaire.nom"
                                type="text"
                                placeholder="Nom du client"
                                required
                            />
                        </div>

                        <div class="champ">
                            <label for="prenoms">
                                Prénoms <span>*</span>
                            </label>

                            <input
                                id="prenoms"
                                v-model="formulaire.prenoms"
                                type="text"
                                placeholder="Prénoms du client"
                                required
                            />
                        </div>

                    </div>

                    <!-- CONTACT -->
                    <div class="champ">
                        <label for="contact">
                            Contact <span>*</span>
                        </label>

                        <input
                            id="contact"
                            v-model="formulaire.contact"
                            type="tel"
                            placeholder="Ex : 0700000000"
                            required
                        />
                    </div>

                    <!-- EMAIL -->
                    <div class="champ">
                        <label for="email">E-mail</label>

                        <input
                            id="email"
                            v-model="formulaire.email"
                            type="email"
                            placeholder="Ex : client@email.com"
                        />
                    </div>

                    <!-- REGION -->
                    <div class="champ">
                        <label for="region">
                            Région <span>*</span>
                        </label>

                        <input
                            id="region"
                            v-model="formulaire.region"
                            type="text"
                            placeholder="Région du client"
                            required
                        />
                    </div>

                    <!-- UTILISATEUR CRÉATEUR -->
                    <div class="createur">
                        <div class="createur-icon">👤</div>

                        <div>
                            <span>Client enregistré par</span>
                            <strong>{{ nomUtilisateur }}</strong>
                        </div>
                    </div>

                    <!-- ERREUR FORMULAIRE -->
                    <div v-if="erreur" class="message erreur">
                        {{ erreur }}
                    </div>

                    <!-- BOUTONS -->
                    <div class="boutons-formulaire">

                        <button
                            type="button"
                            class="btn-annuler"
                            @click="fermerFormulaire"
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
                                        : 'Créer le client'
                            }}
                        </button>

                    </div>

                </form>
            </div>
        </div>

    </div>
</template>

<style scoped>
* {
    box-sizing: border-box;
}

.page-clients {
    padding: 28px;
    min-height: calc(100vh - 68px);
    color: #24382b;
}

/* EN-TÊTE */
.entete {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 15px;
    margin-bottom: 25px;
}

.entete h1 {
    font-size: 25px;
    color: #176b3a;
    margin-bottom: 6px;
}

.entete p {
    color: #758579;
    font-size: 13px;
}

.btn-ajouter {
    background: #168342;
    color: white;
    border: none;
    padding: 12px 18px;
    border-radius: 8px;
    font-weight: 600;
    cursor: pointer;
    display: flex;
    align-items: center;
    gap: 8px;
    transition: .2s;
}

.btn-ajouter:hover,
.btn-enregistrer:hover {
    background: #105e30;
}

.btn-ajouter span {
    font-size: 20px;
}

/* STATISTIQUES */
.statistiques {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 18px;
    margin-bottom: 25px;
}

.stat-card {
    background: white;
    border: 1px solid #e2ebe3;
    border-radius: 12px;
    padding: 19px;
    display: flex;
    align-items: center;
    gap: 15px;
    box-shadow: 0 3px 12px rgba(25, 70, 40, .04);
}

.stat-icon {
    width: 46px;
    height: 46px;
    border-radius: 11px;
    display: grid;
    place-items: center;
    font-size: 22px;
}

.stat-icon.vert {
    background: #e4f5e9;
}

.stat-icon.orange {
    background: #fff1df;
}

.stat-card span {
    font-size: 12px;
    color: #758579;
}

.stat-card h2 {
    margin-top: 5px;
    font-size: 23px;
    color: #176b3a;
}

/* MESSAGES */
.message {
    padding: 13px 15px;
    border-radius: 8px;
    margin-bottom: 15px;
    display: flex;
    align-items: center;
    gap: 10px;
    font-size: 13px;
}

.message button {
    margin-left: auto;
    background: none;
    border: none;
    font-size: 20px;
    cursor: pointer;
}

.erreur {
    background: #fff0f0;
    color: #b52b2b;
    border: 1px solid #f3cccc;
}

.succes {
    background: #e9f8ed;
    color: #176b3a;
    border: 1px solid #c7e9d0;
}

/* TABLEAU */
.conteneur-tableau {
    background: white;
    border: 1px solid #e1eae2;
    border-radius: 12px;
    overflow: hidden;
    box-shadow: 0 3px 12px rgba(25, 70, 40, .04);
}

.tableau-entete {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 15px;
    padding: 20px;
    border-bottom: 1px solid #e8eee9;
}

.tableau-entete h2 {
    font-size: 17px;
    color: #176b3a;
    margin-bottom: 5px;
}

.tableau-entete p {
    font-size: 12px;
    color: #89968c;
}

.recherche {
    display: flex;
    align-items: center;
    gap: 8px;
    width: 280px;
    padding: 10px 13px;
    background: #f5f8f5;
    border: 1px solid #e1eae2;
    border-radius: 8px;
}

.recherche span {
    font-size: 20px;
    color: #718276;
}

.recherche input {
    border: none;
    outline: none;
    background: transparent;
    width: 100%;
    font-size: 13px;
    color: #24382b;
}

.tableau-responsive {
    width: 100%;
    overflow-x: auto;
}

table {
    width: 100%;
    border-collapse: collapse;
    min-width: 850px;
}

thead {
    background: #f3f8f4;
}

th {
    padding: 15px;
    text-align: left;
    font-size: 12px;
    color: #56715d;
    font-weight: 600;
}

td {
    padding: 15px;
    border-top: 1px solid #edf1ed;
    font-size: 12px;
    color: #526357;
}

tbody tr:hover {
    background: #f9fcf9;
}

.code-client {
    background: #e7f5eb;
    color: #176b3a;
    padding: 6px 9px;
    border-radius: 5px;
    font-weight: 700;
    white-space: nowrap;
}

.nom-client {
    color: #263e2d;
    font-weight: 600;
}

.actions {
    display: flex;
    gap: 8px;
}

.actions button {
    width: 32px;
    height: 32px;
    border: none;
    border-radius: 6px;
    cursor: pointer;
    transition: .2s;
}

.btn-modifier {
    background: #fff3df;
}

.btn-supprimer {
    background: #ffeded;
}

.btn-modifier:hover {
    background: #ffe5b9;
}

.btn-supprimer:hover {
    background: #ffdada;
}

/* ÉTATS VIDES */
.chargement,
.vide {
    text-align: center;
    padding: 50px 20px;
    color: #758579;
    font-size: 13px;
}

.vide > span {
    font-size: 35px;
}

.vide h3 {
    color: #176b3a;
    margin: 12px 0 7px;
}

/* MODAL */
.modal-overlay {
    position: fixed;
    inset: 0;
    z-index: 2000;
    background: rgba(13, 35, 21, .55);
    display: flex;
    justify-content: center;
    align-items: center;
    padding: 20px;
    overflow-y: auto;
}

.modal {
    background: white;
    width: 100%;
    max-width: 580px;
    border-radius: 14px;
    padding: 25px;
    box-shadow: 0 15px 50px rgba(0, 0, 0, .18);
    margin: auto;
}

.modal-entete {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    margin-bottom: 23px;
}

.modal-entete h2 {
    color: #176b3a;
    font-size: 20px;
    margin-bottom: 6px;
}

.modal-entete p {
    color: #879489;
    font-size: 12px;
}

.btn-fermer {
    border: none;
    background: #f1f5f1;
    color: #526357;
    width: 32px;
    height: 32px;
    border-radius: 7px;
    font-size: 22px;
    cursor: pointer;
}

/* CHAMPS */
.champ {
    display: flex;
    flex-direction: column;
    gap: 7px;
    margin-bottom: 17px;
}

.champ label {
    font-size: 12px;
    font-weight: 600;
    color: #405a47;
}

.champ label span {
    color: #dc4545;
}

.champ input {
    width: 100%;
    height: 43px;
    padding: 0 12px;
    border: 1px solid #dce7dd;
    border-radius: 7px;
    outline: none;
    font-size: 13px;
    color: #263e2d;
    background: white;
    transition: .2s;
}

.champ input:focus {
    border-color: #168342;
    box-shadow: 0 0 0 3px rgba(22, 131, 66, .09);
}

.champ input::placeholder {
    color: #a8b3aa;
}

.champ-code {
    background: #edf7ef !important;
    color: #176b3a !important;
    font-weight: bold;
    cursor: not-allowed;
}

.champ small {
    color: #89968c;
    font-size: 11px;
}

.grille-formulaire {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 15px;
}

/* UTILISATEUR CRÉATEUR */
.createur {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 13px;
    background: #f0f7f1;
    border: 1px solid #dcebdd;
    border-radius: 8px;
    margin-top: 8px;
    margin-bottom: 22px;
}

.createur-icon {
    width: 38px;
    height: 38px;
    border-radius: 50%;
    background: #d9efdf;
    display: grid;
    place-items: center;
    font-size: 18px;
}

.createur div:last-child {
    display: flex;
    flex-direction: column;
    gap: 4px;
}

.createur span {
    color: #758579;
    font-size: 11px;
}

.createur strong {
    color: #176b3a;
    font-size: 13px;
}

/* BOUTONS FORMULAIRE */
.boutons-formulaire {
    display: flex;
    justify-content: flex-end;
    gap: 10px;
    margin-top: 10px;
}

.boutons-formulaire button {
    padding: 12px 16px;
    border-radius: 7px;
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
    transition: .2s;
}

.boutons-formulaire button:disabled {
    opacity: .6;
    cursor: not-allowed;
}

.btn-annuler {
    background: white;
    color: #657468;
    border: 1px solid #dce7dd;
}

.btn-annuler:hover {
    background: #f3f6f3;
}

.btn-enregistrer {
    background: #168342;
    color: white;
    border: none;
}

/* RESPONSIVE */
@media screen and (max-width: 700px) {
    .page-clients {
        padding: 17px 12px;
    }

    .entete {
        align-items: flex-start;
        flex-direction: column;
    }

    .statistiques {
        grid-template-columns: 1fr;
        gap: 10px;
    }

    .tableau-entete {
        flex-direction: column;
        align-items: stretch;
    }

    .recherche {
        width: 100%;
    }

    .grille-formulaire {
        grid-template-columns: 1fr;
        gap: 0;
    }

    .modal {
        padding: 19px;
    }

    .boutons-formulaire {
        flex-direction: column-reverse;
    }

    .boutons-formulaire button {
        width: 100%;
    }
}
</style>
