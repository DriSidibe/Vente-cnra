
<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import { apiGet, apiPost } from '@/utils/scripts/api'
import { utilisateur } from '@/utils/scripts/auth'
import { useRoute } from 'vue-router'

interface Client {
    id: number
    codeclient: string
    nom_prenom: string
    contact: string
    region: string
}

interface Produit {
    id: number
    codeproduit: string
    designationprod: string
    prix_unitaire_local: number
    prix_unitaire_externe: number
    stockdisponible: number
}

interface Personnel {
    id: number
    matriculeperso: string
    nom_prenom: string
    fonction: string
    actif: boolean
}

interface Contrat {
    numcontrat?: string
}

interface FormulaireContrat {
    numcontrat: string
    datecontrat: string
    typevente: string
    modepaiement: string
    client: string
    produit: string
    quantite: number
    pourcentage_securite: number
    volant_securite: number
    remise: number
    frais_timbre: number
    date_rdv_livraison: string
    observation: string
    cdex: string
    directeur_station: string
    honore: boolean
}

const route = useRoute()

const clients = ref<Client[]>([])
const produits = ref<Produit[]>([])
const personnels = ref<Personnel[]>([])
const contrats = ref<Contrat[]>([])

const chargement = ref(false)
const enregistrement = ref(false)

const erreur = ref('')
const succes = ref('')

const cumulVersement = ref(0)
const cumulLivraison = ref(0)

/* FORMULAIRE */
const formulaire = ref<FormulaireContrat>({
    numcontrat: 'CONT-000001',
    datecontrat: new Date().toISOString().slice(0, 10),

    typevente: 'LOCAL',
    modepaiement: 'ESPECES',

    client: '',
    produit: '',

    quantite: 1,

    pourcentage_securite: 0,
    volant_securite: 0,

    remise: 0,
    frais_timbre: 0,

    date_rdv_livraison: '',
    observation: '',

    cdex: '',
    directeur_station: '',

    honore: false
})

/* UTILISATEUR CONNECTÉ */
const commisVente = computed(() => {
    const u = utilisateur.value

    if (!u) return 'Utilisateur non identifié'

    return `${u.first_name ?? ''} ${u.last_name ?? ''}`.trim()
        || u.username
})

/* CLIENT SÉLECTIONNÉ */
const clientSelectionne = computed(() => {
    return clients.value.find(
        client => client.codeclient === formulaire.value.client
    )
})

/* PRODUIT SÉLECTIONNÉ */
const produitSelectionne = computed(() => {
    return produits.value.find(
        produit => produit.codeproduit === formulaire.value.produit
    )
})

/* CDEX SÉLECTIONNÉ */
const cdexSelectionne = computed(() => {
    return personnels.value.find(
        personnel => String(personnel.id) === formulaire.value.cdex
    )
})

/* DIRECTEUR SÉLECTIONNÉ */
const directeurSelectionne = computed(() => {
    return personnels.value.find(
        personnel =>
            String(personnel.id) === formulaire.value.directeur_station
    )
})

/* PRIX UNITAIRE SELON LE TYPE DE VENTE */
const prixUnitaire = computed(() => {
    const produit = produitSelectionne.value

    if (!produit) return 0

    return formulaire.value.typevente === 'LOCAL'
        ? Number(produit.prix_unitaire_local)
        : Number(produit.prix_unitaire_externe)
})

/* MONTANT HORS TAXE */
const montantHT = computed(() => {
    return prixUnitaire.value * Number(formulaire.value.quantite || 0)
})

/* VOLANT DE SÉCURITÉ */
watch(
    () => formulaire.value.pourcentage_securite,
    valeur => {
        formulaire.value.volant_securite = Number(valeur) * 2
    },
    { immediate: true }
)

/* MONTANT DE LA REMISE */
const montantRemise = computed(() => {
    return montantHT.value
        * formulaire.value.volant_securite
        / 100
})

/* FRAIS DE TIMBRE */
watch(
    () => formulaire.value.modepaiement,
    mode => {
        if (mode !== 'ESPECES') {
            formulaire.value.frais_timbre = 0
        }
    }
)

/* MONTANT TOTAL */
const montantTotal = computed(() => {
    return montantHT.value
        - montantRemise.value
        + Number(formulaire.value.frais_timbre || 0)
})

/* RESTE À PAYER */
const resteAPayer = computed(() => {
    return Math.max(0, montantTotal.value - cumulVersement.value)
})

/* RESTE À LIVRER */
const resteALivrer = computed(() => {
    return Math.max(
        0,
        Number(formulaire.value.quantite) - cumulLivraison.value
    )
})

/* FORMAT MONÉTAIRE */
function monnaie(valeur: number): string {
    return new Intl.NumberFormat('fr-FR', {
        style: 'decimal',
        maximumFractionDigits: 0
    }).format(Number(valeur || 0)) + ' FCFA'
}

/* EXTRACTION DES LISTES DE L'API */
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
    }

    return []
}

/* GÉNÉRATION DU NUMÉRO DE CONTRAT */
function genererNumeroContrat() {
    let maximum = 0

    contrats.value.forEach(contrat => {
        const correspondance = contrat.numcontrat?.match(/^CONT-(\d+)$/)

        if (correspondance) {
            maximum = Math.max(maximum, Number(correspondance[1]))
        }
    })

    formulaire.value.numcontrat =
        `CONT-${String(maximum + 1).padStart(6, '0')}`
}

/* CHARGEMENT DES DONNÉES */
async function chargerDonnees(): Promise<boolean> {
    chargement.value = true
    erreur.value = ''

    try {
        const [
            clientsData,
            produitsData,
            personnelsData,
            contratsData
        ] = await Promise.all([
            apiGet<unknown>('/clients/'),
            apiGet<unknown>('/produits/'),
            apiGet<unknown>('/personnels/'),
            apiGet<unknown>('/contrats/')
        ])

        clients.value = extraireListe<Client>(clientsData)

        produits.value = extraireListe<Produit>(produitsData)

        personnels.value = extraireListe<Personnel>(personnelsData)
            .filter(personnel => personnel.actif)

        contrats.value = extraireListe<Contrat>(contratsData)

        genererNumeroContrat()

        return true

    } catch (e) {
        console.error('ERREUR CHARGEMENT :', e)

        erreur.value = e instanceof Error
            ? e.message
            : 'Impossible de charger les clients, produits et personnels. Vérifiez les API.'

        return false

    } finally {
        chargement.value = false
    }
}

/* RÉCUPÉRATION DU CLIENT TRANSMIS PAR LA PAGE CLIENTS */
async function chargerClientTransmis() {
    const codeClient = route.query.client

    if (!codeClient || typeof codeClient !== 'string') {
        return
    }

    const clientTrouve = clients.value.find(
        client => client.codeclient === codeClient
    )

    if (!clientTrouve) {
        erreur.value = 'Le client transmis est introuvable.'
        return
    }

    formulaire.value.client = clientTrouve.codeclient

    succes.value =
        `Le client ${clientTrouve.nom_prenom} a été automatiquement sélectionné.`
}

/* VÉRIFICATION DU STOCK */
const stockInsuffisant = computed(() => {
    const produit = produitSelectionne.value

    if (!produit) return false

    return Number(formulaire.value.quantite)
        > Number(produit.stockdisponible)
})

/* RÉINITIALISATION DE LA QUANTITÉ LORS DU CHANGEMENT DE PRODUIT */
watch(
    () => formulaire.value.produit,
    () => {
        formulaire.value.quantite = 1
    }
)

/* VÉRIFICATION DES DONNÉES AVANT ENREGISTREMENT */
function validerFormulaire(): boolean {
    if (!clientSelectionne.value) {
        erreur.value = 'Veuillez sélectionner un client.'
        return false
    }

    if (!produitSelectionne.value) {
        erreur.value = 'Veuillez sélectionner un produit.'
        return false
    }

    if (
        !Number.isInteger(Number(formulaire.value.quantite))
        || Number(formulaire.value.quantite) <= 0
    ) {
        erreur.value = 'La quantité doit être un nombre entier supérieur à zéro.'
        return false
    }

    if (stockInsuffisant.value) {
        erreur.value = 'La quantité demandée dépasse le stock disponible.'
        return false
    }

    if (!formulaire.value.cdex) {
        erreur.value = 'Veuillez sélectionner le CDEX.'
        return false
    }

    if (!formulaire.value.directeur_station) {
        erreur.value = 'Veuillez sélectionner le directeur de station.'
        return false
    }

    if (!formulaire.value.date_rdv_livraison) {
        erreur.value = 'Veuillez renseigner la date du rendez-vous de livraison.'
        return false
    }

    if (formulaire.value.pourcentage_securite < 0 ||
        formulaire.value.pourcentage_securite > 5) {
        erreur.value = 'Le pourcentage de sécurité doit être compris entre 0 et 5.'
        return false
    }

    if (
        formulaire.value.modepaiement === 'ESPECES'
        && Number(formulaire.value.frais_timbre) < 0
    ) {
        erreur.value = 'Les frais de timbre ne peuvent pas être négatifs.'
        return false
    }

    return true
}

/* EXTRACTION DES ERREURS API */
function messageErreurApi(e: unknown): string {
    if (e instanceof Error) {
        return e.message
    }

    if (e && typeof e === 'object') {
        const objet = e as Record<string, unknown>

        if (objet.response && typeof objet.response === 'object') {
            const reponse = objet.response as Record<string, unknown>
            const donnees = reponse.data

            if (donnees && typeof donnees === 'object') {
                return JSON.stringify(donnees, null, 2)
            }
        }
    }

    return 'Une erreur est survenue lors de la création du contrat.'
}

/* ENREGISTREMENT DU CONTRAT */
async function enregistrerContrat() {
    erreur.value = ''
    succes.value = ''

    if (!validerFormulaire()) {
        return
    }

    enregistrement.value = true

    try {
        /*
         * Les champs calculés par Django ne sont pas envoyés :
         * datecontrat, volant_securite, remise,
         * montant_total, honore et utilisateur.
         */

        const donnees = {
            numcontrat: formulaire.value.numcontrat,

            typevente: formulaire.value.typevente,
            modepaiement: formulaire.value.modepaiement,

            client: clientSelectionne.value!.id,
            produit: produitSelectionne.value!.id,

            quantite: Number(formulaire.value.quantite),
            prix_unitaire: prixUnitaire.value,

            pourcentage_securite: Number(
                formulaire.value.pourcentage_securite
            ),

            frais_timbre: Number(
                formulaire.value.frais_timbre
            ),

            date_rdv_livraison:
                formulaire.value.date_rdv_livraison,

            observation:
                formulaire.value.observation.trim(),

            cdex: Number(formulaire.value.cdex),

            directeur_station:
                Number(formulaire.value.directeur_station)
        }

        console.log('DONNÉES DU CONTRAT :', donnees)

        /* ENVOI À DJANGO */
        await apiPost('/contrats/', donnees)

        succes.value = 'Contrat enregistré avec succès.'

        /* ACTUALISATION DES DONNÉES */
        const rechargementReussi = await chargerDonnees()

        if (rechargementReussi) {
            reinitialiserFormulaire()
        }

    } catch (e) {
        console.error('ERREUR CONTRAT :', e)

        erreur.value = messageErreurApi(e)

    } finally {
        enregistrement.value = false
    }
}

/* RÉINITIALISATION DU FORMULAIRE */
function reinitialiserFormulaire() {
    const prochainNumero = formulaire.value.numcontrat

    formulaire.value = {
        numcontrat: prochainNumero,
        datecontrat: new Date().toISOString().slice(0, 10),

        typevente: 'LOCAL',
        modepaiement: 'ESPECES',

        client: '',
        produit: '',

        quantite: 1,

        pourcentage_securite: 0,
        volant_securite: 0,

        remise: 0,
        frais_timbre: 0,

        date_rdv_livraison: '',
        observation: '',

        cdex: '',
        directeur_station: '',

        honore: false
    }

    cumulVersement.value = 0
    cumulLivraison.value = 0

    erreur.value = ''
    succes.value = ''
}

/* INITIALISATION */
onMounted(async () => {
    const chargementReussi = await chargerDonnees()

    if (chargementReussi) {
        await chargerClientTransmis()
    }
})
</script>

<template>
    <div class="page-contrat">

        <!-- EN-TÊTE -->
        <div class="page-header">
            <div>
                <h1>Gestion des contrats</h1>
                <p>Enregistrement et suivi des contrats de vente</p>
            </div>

            <div class="numero-contrat">
                <span>Numéro du contrat</span>
                <strong>{{ formulaire.numcontrat }}</strong>
            </div>
        </div>

        <!-- ALERTES -->
        <div v-if="erreur" class="message erreur">
            <span>⚠️</span>
            <pre>{{ erreur }}</pre>
            <button type="button" @click="erreur = ''">×</button>
        </div>

        <div v-if="succes" class="message succes">
            <span>✓</span>
            {{ succes }}
            <button type="button" @click="succes = ''">×</button>
        </div>

        <div v-if="chargement" class="chargement">
            Chargement des données...
        </div>

        <form v-else @submit.prevent="enregistrerContrat">

            <!-- INFORMATIONS GÉNÉRALES -->
            <section class="card">
                <div class="section-title">
                    <span class="section-icon">📄</span>
                    <div>
                        <h2>Informations générales</h2>
                        <p>Identification du contrat</p>
                    </div>
                </div>

                <div class="form-grid three-columns">
                    <div class="field">
                        <label>Numéro du contrat</label>
                        <input
                            type="text"
                            v-model="formulaire.numcontrat"
                            readonly
                        >
                    </div>

                    <div class="field">
                        <label>Date du contrat</label>
                        <input
                            type="date"
                            v-model="formulaire.datecontrat"
                            readonly
                        >
                    </div>

                    <div class="field">
                        <label>Type de vente *</label>
                        <select v-model="formulaire.typevente">
                            <option value="LOCAL">Vente locale</option>
                            <option value="EXTERNE">Vente externe</option>
                        </select>
                    </div>
                </div>
            </section>

            <!-- INFORMATIONS CLIENT -->
            <section class="card">
                <div class="section-title">
                    <span class="section-icon">👤</span>
                    <div>
                        <h2>Informations du client</h2>
                        <p>Sélectionner le client concerné</p>
                    </div>
                </div>

                <div class="form-grid">
                    <div class="field">
                        <label>Code du client *</label>
                        <select v-model="formulaire.client">
                            <option value="">Sélectionner un client</option>
                            <option
                                v-for="client in clients"
                                :key="client.id"
                                :value="client.codeclient"
                            >
                                {{ client.codeclient }}
                            </option>
                        </select>
                    </div>

                    <div class="field">
                        <label>Nom et prénom</label>
                        <input
                            type="text"
                            :value="clientSelectionne?.nom_prenom || ''"
                            readonly
                            placeholder="Nom du client"
                        >
                    </div>

                    <div class="field">
                        <label>Contact</label>
                        <input
                            type="text"
                            :value="clientSelectionne?.contact || ''"
                            readonly
                            placeholder="Contact du client"
                        >
                    </div>

                    <div class="field">
                        <label>Région</label>
                        <input
                            type="text"
                            :value="clientSelectionne?.region || ''"
                            readonly
                            placeholder="Région du client"
                        >
                    </div>
                </div>
            </section>

            <!-- INFORMATIONS PRODUIT -->
            <section class="card">
                <div class="section-title">
                    <span class="section-icon">📦</span>
                    <div>
                        <h2>Informations du produit</h2>
                        <p>Produit commandé et disponibilité</p>
                    </div>
                </div>

                <div class="form-grid">
                    <div class="field">
                        <label>Code du produit *</label>
                        <select v-model="formulaire.produit">
                            <option value="">Sélectionner un produit</option>
                            <option
                                v-for="produit in produits"
                                :key="produit.id"
                                :value="produit.codeproduit"
                            >
                                {{ produit.codeproduit }}
                            </option>
                        </select>
                    </div>

                    <div class="field">
                        <label>Désignation du produit</label>
                        <input
                            type="text"
                            :value="produitSelectionne?.designationprod || ''"
                            readonly
                            placeholder="Nom du produit"
                        >
                    </div>

                    <div class="field">
                        <label>Stock disponible</label>
                        <input
                            type="text"
                            :value="produitSelectionne?.stockdisponible ?? ''"
                            readonly
                            placeholder="Stock disponible"
                        >
                    </div>

                    <div class="field">
                        <label>Prix unitaire local</label>
                        <input
                            type="text"
                            :value="produitSelectionne
                                ? monnaie(Number(produitSelectionne.prix_unitaire_local))
                                : ''"
                            readonly
                        >
                    </div>

                    <div class="field">
                        <label>Prix unitaire externe</label>
                        <input
                            type="text"
                            :value="produitSelectionne
                                ? monnaie(Number(produitSelectionne.prix_unitaire_externe))
                                : ''"
                            readonly
                        >
                    </div>

                    <div class="field">
                        <label>Prix unitaire appliqué</label>
                        <input
                            type="text"
                            :value="monnaie(prixUnitaire)"
                            readonly
                        >
                    </div>

                    <div class="field">
                        <label>Quantité commandée *</label>
                        <input
                            type="number"
                            v-model.number="formulaire.quantite"
                            min="1"
                            step="1"
                            required
                        >

                        <small
                            v-if="stockInsuffisant"
                            class="erreur-texte"
                        >
                            Stock insuffisant !
                        </small>
                    </div>
                </div>
            </section>

            <!-- CALCULS FINANCIERS -->
            <section class="card">
                <div class="section-title">
                    <span class="section-icon">💰</span>
                    <div>
                        <h2>Informations financières</h2>
                        <p>Calcul automatique du montant du contrat</p>
                    </div>
                </div>

                <div class="form-grid three-columns">
                    <div class="field">
                        <label>Pourcentage du volant de sécurité (%)</label>
                        <div class="range-container">
                            <input
                                type="range"
                                v-model.number="formulaire.pourcentage_securite"
                                min="0"
                                max="5"
                                step="1"
                            >
                            <strong>
                                {{ formulaire.pourcentage_securite }} %
                            </strong>
                        </div>
                    </div>

                    <div class="field">
                        <label>Volant de sécurité (%)</label>
                        <input
                            type="text"
                            :value="formulaire.volant_securite + ' %'"
                            readonly
                        >
                    </div>

                    <div class="field">
                        <label>Montant HT</label>
                        <input
                            type="text"
                            :value="monnaie(montantHT)"
                            readonly
                        >
                    </div>

                    <div class="field">
                        <label>Remise</label>
                        <input
                            type="text"
                            :value="monnaie(montantRemise)"
                            readonly
                        >
                    </div>

                    <div class="field">
                        <label>Mode de paiement *</label>
                        <select v-model="formulaire.modepaiement">
                            <option value="ESPECES">Espèces</option>
                            <option value="CHEQUE">Chèque</option>
                            <option value="VIREMENT">Virement bancaire</option>
                            <option value="MOBILE_MONEY">Mobile Money</option>
                            <option value="WAVE">Wave</option>
                        </select>
                    </div>

                    <div class="field">
                        <label>Frais de timbre</label>
                        <input
                            type="number"
                            v-model.number="formulaire.frais_timbre"
                            min="0"
                            step="1"
                            :disabled="formulaire.modepaiement !== 'ESPECES'"
                            :placeholder="
                                formulaire.modepaiement === 'ESPECES'
                                    ? 'Montant du timbre'
                                    : 'Non applicable'
                            "
                        >
                    </div>
                </div>

                <div class="total-box">
                    <div>
                        <span>Valeur du contrat / Montant total</span>
                        <strong>{{ monnaie(montantTotal) }}</strong>
                    </div>
                </div>
            </section>

            <!-- SUIVI DU CONTRAT -->
            <section class="card">
                <div class="section-title">
                    <span class="section-icon">📊</span>
                    <div>
                        <h2>Suivi du contrat</h2>
                        <p>Situation des paiements et livraisons</p>
                    </div>
                </div>

                <div class="form-grid">
                    <div class="field">
                        <label>Cumul des versements</label>
                        <input
                            type="text"
                            :value="monnaie(cumulVersement)"
                            readonly
                        >
                    </div>

                    <div class="field">
                        <label>Reste à payer</label>
                        <input
                            type="text"
                            :value="monnaie(resteAPayer)"
                            readonly
                        >
                    </div>

                    <div class="field">
                        <label>Cumul des livraisons</label>
                        <input
                            type="number"
                            :value="cumulLivraison"
                            readonly
                        >
                    </div>

                    <div class="field">
                        <label>Reste à livrer</label>
                        <input
                            type="number"
                            :value="resteALivrer"
                            readonly
                        >
                    </div>

                    <div class="field">
                        <label>Date du rendez-vous de livraison *</label>
                        <input
                            type="date"
                            v-model="formulaire.date_rdv_livraison"
                            required
                        >
                    </div>

                    <div class="field checkbox-field">
                        <label>Contrat honoré</label>
                        <label class="checkbox-label">
                            <input
                                type="checkbox"
                                v-model="formulaire.honore"
                                disabled
                            >
                            <span>Oui</span>
                        </label>
                    </div>
                </div>

                <div class="field observation">
                    <label>Observation</label>
                    <textarea
                        v-model="formulaire.observation"
                        rows="3"
                        placeholder="Ajouter une observation concernant le contrat..."
                    ></textarea>
                </div>
            </section>

            <!-- RESPONSABLES -->
            <section class="card">
                <div class="section-title">
                    <span class="section-icon">👥</span>
                    <div>
                        <h2>Responsables du contrat</h2>
                        <p>Personnel chargé du suivi du contrat</p>
                    </div>
                </div>

                <div class="form-grid">
                    <div class="field">
                        <label>CDEX *</label>
                        <select v-model="formulaire.cdex">
                            <option value="">Sélectionner le CDEX</option>
                            <option
                                v-for="personnel in personnels"
                                :key="personnel.id"
                                :value="String(personnel.id)"
                            >
                                {{ personnel.nom_prenom }}
                            </option>
                        </select>

                        <small v-if="cdexSelectionne">
                            {{ cdexSelectionne.fonction }}
                        </small>
                    </div>

                    <div class="field">
                        <label>Directeur de station *</label>
                        <select v-model="formulaire.directeur_station">
                            <option value="">
                                Sélectionner le directeur
                            </option>
                            <option
                                v-for="personnel in personnels"
                                :key="personnel.id"
                                :value="String(personnel.id)"
                            >
                                {{ personnel.nom_prenom }}
                            </option>
                        </select>

                        <small v-if="directeurSelectionne">
                            {{ directeurSelectionne.fonction }}
                        </small>
                    </div>

                    <div class="field">
                        <label>Commis de vente</label>
                        <input
                            type="text"
                            :value="commisVente"
                            readonly
                        >
                    </div>
                </div>
            </section>

            <!-- BOUTONS -->
            <div class="actions">
                <button
                    type="button"
                    class="btn-annuler"
                    :disabled="enregistrement"
                    @click="reinitialiserFormulaire"
                >
                    Réinitialiser
                </button>

                <button
                    type="submit"
                    class="btn-enregistrer"
                    :disabled="enregistrement || stockInsuffisant"
                >
                    <span v-if="enregistrement">
                        Enregistrement...
                    </span>

                    <span v-else>
                        ✓ Enregistrer le contrat
                    </span>
                </button>
            </div>

        </form>
    </div>
</template>

<style scoped>
* {
    box-sizing: border-box;
}

.page-contrat {
    padding: 25px;
    color: #24372b;
    min-height: 100vh;
    background: #edf4ee;
    font-family: Roboto, Arial, sans-serif;
}

.page-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 20px;
    margin-bottom: 25px;
}

.page-header h1 {
    font-size: 25px;
    color: #176b3a;
    margin-bottom: 7px;
}

.page-header p {
    color: #718276;
    font-size: 13px;
}

.numero-contrat {
    display: flex;
    flex-direction: column;
    gap: 6px;
    background: white;
    padding: 15px 20px;
    border-radius: 10px;
    border: 1px solid #d7e6da;
}

.numero-contrat span {
    font-size: 11px;
    color: #718276;
}

.numero-contrat strong {
    font-size: 19px;
    color: #176b3a;
}

.card {
    background: white;
    padding: 24px;
    border-radius: 12px;
    margin-bottom: 20px;
    border: 1px solid #e0eae2;
    box-shadow: 0 3px 12px rgba(25, 70, 40, .04);
}

.section-title {
    display: flex;
    align-items: center;
    gap: 13px;
    margin-bottom: 24px;
    padding-bottom: 15px;
    border-bottom: 1px solid #edf1ed;
}

.section-icon {
    width: 42px;
    height: 42px;
    border-radius: 10px;
    background: #e7f5eb;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 20px;
}

.section-title h2 {
    font-size: 16px;
    color: #176b3a;
    margin-bottom: 4px;
}

.section-title p {
    font-size: 12px;
    color: #89958b;
}

.form-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 20px;
}

.three-columns {
    grid-template-columns: repeat(3, minmax(0, 1fr));
}

.field {
    display: flex;
    flex-direction: column;
    gap: 8px;
    min-width: 0;
}

.field > label {
    font-size: 12px;
    font-weight: 600;
    color: #455b4a;
}

.field input,
.field select,
.field textarea {
    width: 100%;
    min-width: 0;
    border: 1px solid #dce6de;
    border-radius: 7px;
    padding: 12px;
    background: #fff;
    color: #263b2c;
    outline: none;
    font-size: 13px;
    transition: .2s;
}

.field input:focus,
.field select:focus,
.field textarea:focus {
    border-color: #23834a;
    box-shadow: 0 0 0 3px rgba(35, 131, 74, .1);
}

.field input[readonly] {
    background: #f3f7f4;
    color: #617266;
    cursor: not-allowed;
}

.field input:disabled {
    background: #edf1ee;
    color: #8b968d;
}

.field small {
    font-size: 11px;
    color: #718276;
}

.range-container {
    display: flex;
    align-items: center;
    gap: 12px;
    min-height: 42px;
}

.range-container input {
    flex: 1;
    accent-color: #23834a;
    padding: 0;
}

.range-container strong {
    color: #176b3a;
    font-size: 14px;
    min-width: 35px;
}

.total-box {
    background: #eaf5ed;
    border: 1px solid #cce6d3;
    border-radius: 10px;
    margin-top: 25px;
    padding: 20px;
}

.total-box div {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 15px;
}

.total-box span {
    font-size: 14px;
    font-weight: 600;
    color: #315c3e;
}

.total-box strong {
    font-size: 23px;
    color: #176b3a;
}

.observation {
    margin-top: 22px;
}

.checkbox-label {
    display: flex;
    align-items: center;
    gap: 9px;
    min-height: 42px;
}

.checkbox-label input {
    width: 17px;
    accent-color: #23834a;
}

.checkbox-label span {
    font-size: 13px;
}

.actions {
    display: flex;
    justify-content: flex-end;
    gap: 12px;
    margin: 25px 0;
}

.actions button {
    border: none;
    border-radius: 7px;
    padding: 13px 22px;
    font-weight: 600;
    font-size: 13px;
    cursor: pointer;
    transition: .2s;
}

.actions button:disabled {
    opacity: .6;
    cursor: not-allowed;
}

.btn-annuler {
    background: #e5ece6;
    color: #455b4a;
}

.btn-annuler:hover {
    background: #d7e3d9;
}

.btn-enregistrer {
    background: #23834a;
    color: white;
}

.btn-enregistrer:hover {
    background: #176b3a;
}

.message {
    display: flex;
    align-items: flex-start;
    gap: 10px;
    padding: 13px 16px;
    border-radius: 8px;
    margin-bottom: 18px;
    font-size: 13px;
}

.message pre {
    white-space: pre-wrap;
    overflow-wrap: anywhere;
    font-family: inherit;
    flex: 1;
    margin: 0;
}

.message button {
    margin-left: auto;
    background: transparent;
    border: none;
    font-size: 20px;
    cursor: pointer;
}

.erreur {
    color: #a52c2c;
    background: #fff0f0;
    border: 1px solid #f2cccc;
}

.succes {
    color: #176b3a;
    background: #e9f7ed;
    border: 1px solid #cce6d3;
}

.erreur-texte {
    color: #c0392b !important;
    font-weight: 600;
}

.chargement {
    padding: 40px;
    text-align: center;
    color: #176b3a;
}

@media (max-width: 900px) {
    .three-columns {
        grid-template-columns: repeat(2, minmax(0, 1fr));
    }
}

@media (max-width: 600px) {
    .page-contrat {
        padding: 15px;
    }

    .page-header {
        flex-direction: column;
        align-items: flex-start;
    }

    .form-grid,
    .three-columns {
        grid-template-columns: 1fr;
    }

    .card {
        padding: 17px;
    }

    .total-box div {
        flex-direction: column;
        align-items: flex-start;
    }

    .actions {
        flex-direction: column;
    }

    .actions button {
        width: 100%;
    }
}
</style>
