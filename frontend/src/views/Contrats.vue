
<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import { apiGet, apiPost, type Utilisateur } from '@/utils/scripts/api'
import { utilisateur } from '@/utils/scripts/auth'
import { useRoute } from 'vue-router'
import CustomSelect from '@/components/subcomponents/customSelect.vue'
import Utilisateurs from './Utilisateurs.vue'


/* =====================================================
   INTERFACES
===================================================== */

interface Client {
    id: number
    code_client: string
    nom_prenom: string
    contact: string
    region: string
}

interface Produit {
    id: number
    code_produit: string
    designationprod: string
    prix_unitaire_local: number
    prix_unitaire_externe: number
    stockdisponible: number
}

interface DetailProduit{
    idDetailproduit: number
    prix_unitaire_local: number
    prix_unitaire_externe: number 
}

interface ProduitDetailProduit{
    IdProduitDetailProduit: number
    detail_produit: number | DetailProduit
    produit: number | Produit
    date_debut: string
    date_fin: string
    est_promotion: boolean
}

interface Contrat {
    id?: number
    num_contrat: string
    date_contrat: string
    type_vente: string
    mode_paiement: string
    client: number | Client
    produit: number | Produit
    quantite: number
    prix_unitaire: number
    montant_total: number
    pourcentage_securite?: number
    volant_securite?: number
    remise?: number
    frais_timbre?: number
    date_rdv_livraison?: string
    observation?: string
    cdex?: number | Utilisateur
    directeur?: number | Utilisateur
    honore: boolean
    cumul_versement?: number
    reste_a_payer?: number
    cumul_livraison?: number
    reste_a_livrer?: number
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
    frais_timbre: number
    date_rdv_livraison: string
    observation: string
    cdex: string
    directeur: string
}

/* =====================================================
   ÉTATS GÉNÉRAUX
===================================================== */

const route = useRoute()

const clients = ref<Client[]>([])
const produits = ref<Produit[]>([])
const produit_detail_produit = ref<ProduitDetailProduit[]>([])
const contrats = ref<Contrat[]>([])

const chargement = ref(false)
const enregistrement = ref(false)

const erreur = ref('')
const succes = ref('')

const afficherFormulaire = ref(false)

const utilisateurs = ref<Utilisateur[]>([])

/* =====================================================
   RECHERCHE ET CALENDRIER
===================================================== */

type Periode =
    | 'TOUS'
    | 'AUJOURD_HUI'
    | 'SEMAINE'
    | 'MOIS'
    | 'TRIMESTRE'
    | 'SEMESTRE'
    | 'ANNEE'
    | 'DATE_PRECISE'

const rechercheContrat = ref('')
const calendrierOuvert = ref(false)
const periodeSelectionnee = ref<Periode>('TOUS')
const datePreciseSelectionnee = ref('')

const periodes: { valeur: Periode; libelle: string }[] = [
    { valeur: 'TOUS', libelle: 'Tous les contrats' },
    { valeur: 'AUJOURD_HUI', libelle: "Aujourd'hui" },
    { valeur: 'SEMAINE', libelle: 'Une semaine' },
    { valeur: 'MOIS', libelle: 'Un mois' },
    { valeur: 'TRIMESTRE', libelle: 'Un trimestre' },
    { valeur: 'SEMESTRE', libelle: 'Un semestre' },
    { valeur: 'ANNEE', libelle: 'Une année' },
    { valeur: 'DATE_PRECISE', libelle: 'Une date précise' }
]

/* =====================================================
   FORMULAIRE CONTRAT
===================================================== */

function creerFormulaireVide(): FormulaireContrat {
    return {
        numcontrat: '',
        datecontrat: new Date().toISOString().slice(0, 10),
        typevente: 'LOCAL',
        modepaiement: 'ESPECES',
        client: '',
        produit: '',
        quantite: 0,
        pourcentage_securite: 0,
        volant_securite: 0,
        frais_timbre: 0,
        date_rdv_livraison: '',
        observation: '',
        cdex: '',
        directeur: ''
    }
}

const formulaire = ref<FormulaireContrat>(creerFormulaireVide())

/* =====================================================
   UTILISATEUR CONNECTÉ
===================================================== */

const commisVente = computed(() => {
    const u = utilisateur.value as any

    if (!u) return 'Utilisateur non identifié'

    const prenom = u.first_name ?? u.prenom ?? ''
    const nom = u.last_name ?? u.nom ?? ''

    const nomComplet = `${prenom} ${nom}`.trim()

    return nomComplet ||
        u.username ||
        u.nom_utilisateur ||
        'Utilisateur connecté'
})

/* =====================================================
   EXTRACTION DES LISTES DEPUIS L'API
===================================================== */

function extraireListe<T>(reponse: unknown): T[] {
    if (Array.isArray(reponse)) {
        return reponse as T[]
    }

    if (reponse && typeof reponse === 'object') {
        const objet = reponse as Record<string, any>

        if (Array.isArray(objet.results)) {
            return objet.results as T[]
        }

        if (Array.isArray(objet.data)) {
            return objet.data as T[]
        }

        if (objet.data && Array.isArray(objet.data.results)) {
            return objet.data.results as T[]
        }
    }

    return []
}

/* =====================================================
   CHARGEMENT DES DONNÉES
===================================================== */

async function chargerDonnees(): Promise<boolean> {
    chargement.value = true
    erreur.value = ''

    try {
        const [
            reponseClients,
            reponseProduits,
            reponseUtilisateurs,
            reponseProduitDetailProduit,
            reponseContrats
        ] = await Promise.all([
            apiGet<unknown>('/client/0/'),
            apiGet<unknown>('/produit/0/'),
            apiGet<unknown>('/utilisateurs/'),
            apiGet<unknown>('/produit_detail_produit/0/'),
            apiGet<unknown>('/contrats/0/')
        ])

        clients.value = extraireListe<Client>(reponseClients)
        produits.value = extraireListe<Produit>(reponseProduits)
        utilisateurs.value = extraireListe<Utilisateur>(reponseUtilisateurs)

        produit_detail_produit.value = extraireListe<ProduitDetailProduit>(reponseProduitDetailProduit)

        contrats.value = extraireListe<Contrat>(reponseContrats)

        return true

    } catch (e) {
        console.error('Erreur chargement des contrats :', e)

        erreur.value = e instanceof Error
            ? e.message
            : 'Impossible de charger les données.'

        return false

    } finally {
        chargement.value = false
    }
}

/* =====================================================
   SÉLECTION DU CLIENT ET DU PRODUIT
===================================================== */

const clientSelectionne = computed(() =>
    clients.value.find(
        client => client.code_client === formulaire.value.client
    ) ?? null
)

const produitSelectionne = computed(() =>
    produits.value.find(
        produit => produit.code_produit === formulaire.value.produit
    ) ?? null
)

const cdexSelectionne = computed(() =>
    utilisateurs.value.find(
        utilisateur => utilisateur.idUtilisateur === Number(formulaire.value.cdex)
    ) ?? null
)

const directeurSelectionne = computed(() =>
    utilisateurs.value.find(
        utilisateur => utilisateur.idUtilisateur === Number(formulaire.value.directeur)
    ) ?? null
)

/* =====================================================
   CALCULS FINANCIERS
===================================================== */

const prixUnitaire = computed(() => {
    if (!produitSelectionne.value) return 0

    return formulaire.value.typevente === 'LOCAL'
        ? Number(produitSelectionne.value.prix_unitaire_local)
        : Number(produitSelectionne.value.prix_unitaire_externe)
})

const montantHT = computed(() =>
    prixUnitaire.value * Number(formulaire.value.quantite || 0)
)

const montantVolantSecurite = computed(() =>
    Number(formulaire.value.pourcentage_securite || 0) *  Number(formulaire.value.quantite)/100
)

const montantRemise = computed(() =>
    montantHT.value * montantVolantSecurite.value / 100
)

const montantTotal = computed(() =>
    montantHT.value -
    montantRemise.value +
    Number(formulaire.value.frais_timbre || 0)
)

/* =====================================================
   SUIVI DU CONTRAT
===================================================== */

const cumulVersement = computed(() => 0)

const resteAPayer = computed(() =>
    montantTotal.value - cumulVersement.value
)

const cumulLivraison = computed(() => 0)

const resteALivrer = computed(() =>
    Number(formulaire.value.quantite || 0) - cumulLivraison.value
)

/* =====================================================
   CONTRÔLE DU STOCK
===================================================== */

const stockInsuffisant = computed(() => {
    if (!produitSelectionne.value) return false

    return Number(formulaire.value.quantite) >
        Number(produitSelectionne.value.stockdisponible)
})

/* =====================================================
   FORMATAGE DES MONTANTS
===================================================== */

function monnaie(valeur: number): string {
    return new Intl.NumberFormat('fr-FR', {
        style: 'currency',
        currency: 'XOF',
        maximumFractionDigits: 0
    }).format(Number(valeur || 0))
}

/* =====================================================
   OBSERVATION DES CHANGEMENTS
===================================================== */

watch(
    () => formulaire.value.pourcentage_securite,
    () => {
        formulaire.value.volant_securite = montantVolantSecurite.value
    }
)

watch(
    () => formulaire.value.modepaiement,
    mode => {
        if (mode !== 'ESPECES') {
            formulaire.value.frais_timbre = 0
        }
    }
)

watch(
    () => formulaire.value.produit,
    () => {
        formulaire.value.quantite = 1
    }
)

/* =====================================================
   CLIENT TRANSMIS DEPUIS CLIENTS.VUE
===================================================== */

function chargerClientTransmis() {
    const code_Client = route.query.client

    if (!code_Client || Array.isArray(code_Client)) return

    const clientTrouve = clients.value.find(
        client => client.code_client === String(code_Client)
    )


    if (!clientTrouve) {
        erreur.value = 'Impossible de retrouver le client sélectionné.'
        return
    }

    formulaire.value.client = clientTrouve.code_client
    afficherFormulaire.value = true

    succes.value = `Client ${clientTrouve.nom_prenom} sélectionné.`
}

/* Surveillance des changements de client dans l'URL */

watch(
    () => route.query.client,
    () => {
        if (clients.value.length > 0) {
            chargerClientTransmis()
        }
    }
)

/* =====================================================
   FILTRAGE DES CONTRATS
===================================================== */

function normaliserTexte(valeur: unknown): string {
    return String(valeur ?? '')
        .toLowerCase()
        .normalize('NFD')
        .replace(/[\u0300-\u036f]/g, '')
        .trim()
}

function dateDebutPeriode(periode: Periode): Date | null {
    const debut = new Date()
    debut.setHours(0, 0, 0, 0)

    switch (periode) {
        case 'TOUS':
        case 'DATE_PRECISE':
            return null

        case 'AUJOURD_HUI':
            return debut

        case 'SEMAINE':
            debut.setDate(debut.getDate() - 6)
            return debut

        case 'MOIS':
            debut.setMonth(debut.getMonth() - 1)
            return debut

        case 'TRIMESTRE':
            debut.setMonth(debut.getMonth() - 3)
            return debut

        case 'SEMESTRE':
            debut.setMonth(debut.getMonth() - 6)
            return debut

        case 'ANNEE':
            debut.setFullYear(debut.getFullYear() - 1)
            return debut

        default:
            return null
    }
}

function correspondPeriode(dateContrat: string): boolean {
    if (periodeSelectionnee.value === 'TOUS') return true

    if (!dateContrat) return false

    if (periodeSelectionnee.value === 'DATE_PRECISE') {
        if (!datePreciseSelectionnee.value) return false

        return dateContrat.slice(0, 10) === datePreciseSelectionnee.value
    }

    const date = new Date(dateContrat)

    if (Number.isNaN(date.getTime())) return false

    const debut = dateDebutPeriode(periodeSelectionnee.value)

    if (!debut) return true

    const fin = new Date()
    fin.setHours(23, 59, 59, 999)

    return date >= debut && date <= fin
}

const contratsFiltres = computed(() => {
    const terme = normaliserTexte(rechercheContrat.value)

    return [...contrats.value]
        .filter(contrat => {
            const correspondRecherche =
                !terme ||
                normaliserTexte(contrat.num_contrat).includes(terme)

            return correspondRecherche &&
                correspondPeriode(contrat.date_contrat)
        })
        .sort((a, b) =>
            new Date(b.date_contrat).getTime() -
            new Date(a.date_contrat).getTime()
        )
})

function choisirPeriode(periode: Periode) {
    periodeSelectionnee.value = periode

    if (periode === 'DATE_PRECISE') {
        calendrierOuvert.value = true
        return
    }

    calendrierOuvert.value = false
    datePreciseSelectionnee.value = ''
}

function choisirDatePrecise() {
    if (!datePreciseSelectionnee.value) {
        erreur.value = 'Veuillez sélectionner une date.'
        return
    }

    erreur.value = ''
    periodeSelectionnee.value = 'DATE_PRECISE'
    calendrierOuvert.value = false
}

const libellePeriode = computed(() => {
    if (periodeSelectionnee.value === 'DATE_PRECISE') {
        if (!datePreciseSelectionnee.value) {
            return 'Choisir une date'
        }

        return new Intl.DateTimeFormat('fr-FR', {
            day: '2-digit',
            month: 'long',
            year: 'numeric'
        }).format(
            new Date(`${datePreciseSelectionnee.value}T12:00:00`)
        )
    }

    return periodes.find(
        periode => periode.valeur === periodeSelectionnee.value
    )?.libelle ?? 'Tous les contrats'
})

/* =====================================================
   STATISTIQUES
===================================================== */

const totalContrats = computed(() =>
    contratsFiltres.value.length
)

const contratsHonores = computed(() =>
    contratsFiltres.value.filter(
        contrat => contrat.honore === true
    ).length
)

const contratsNonHonores = computed(() =>
    contratsFiltres.value.filter(
        contrat => contrat.honore !== true
    ).length
)

/* =====================================================
   AFFICHAGE DES INFORMATIONS DES CONTRATS
===================================================== */

function nomClientContrat(contrat: Contrat): string {
    if (
        typeof contrat.client === 'object' &&
        contrat.client !== null
    ) {
        return contrat.client.nom_prenom
    }

    return clients.value.find(
        client => client.id === Number(contrat.client)
    )?.nom_prenom ?? 'Client inconnu'
}

function nomProduitContrat(contrat: Contrat): string {
    if (
        typeof contrat.produit === 'object' &&
        contrat.produit !== null
    ) {
        return contrat.produit.designationprod
    }

    return produits.value.find(
        produit => produit.id === Number(contrat.produit)
    )?.designationprod ?? 'Produit inconnu'
}

function dateLisible(date: string): string {
    if (!date) return 'Non renseignée'

    const valeur = new Date(date)

    if (Number.isNaN(valeur.getTime())) return date

    return new Intl.DateTimeFormat('fr-FR', {
        day: '2-digit',
        month: '2-digit',
        year: 'numeric'
    }).format(valeur)
}

/* =====================================================
   NAVIGATION ENTRE LES VUES
===================================================== */

function nouveauContrat() {
    erreur.value = ''
    succes.value = ''

    reinitialiserFormulaire()

    afficherFormulaire.value = true

    chargerClientTransmis()
}

async function retournerListe() {
    afficherFormulaire.value = false
    erreur.value = ''
    succes.value = ''

    await chargerDonnees()
}

/* =====================================================
   RÉINITIALISATION DU FORMULAIRE
===================================================== */

function reinitialiserFormulaire() {
    formulaire.value = creerFormulaireVide()
}

/* =====================================================
   ENREGISTREMENT DU CONTRAT
===================================================== */

async function enregistrerContrat() {
    erreur.value = ''
    succes.value = ''

    if (!clientSelectionne.value) {
        erreur.value = 'Veuillez sélectionner un client.'
        return
    }

    if (!produitSelectionne.value) {
        erreur.value = 'Veuillez sélectionner un produit.'
        return
    }

    if (Number(formulaire.value.quantite) <= 0) {
        erreur.value = 'La quantité doit être supérieure à zéro.'
        return
    }

    if (stockInsuffisant.value) {
        erreur.value = 'La quantité demandée dépasse le stock disponible.'
        return
    }

    if (!cdexSelectionne.value) {
        erreur.value = 'Veuillez sélectionner le CDEX.'
        return
    }

    if (!directeurSelectionne.value) {
        erreur.value = 'Veuillez sélectionner le directeur de station.'
        return
    }

    if (!formulaire.value.date_rdv_livraison) {
        erreur.value = 'Veuillez renseigner la date de rendez-vous de livraison.'
        return
    }

    if (
        formulaire.value.pourcentage_securite < 0 ||
        formulaire.value.pourcentage_securite > 5
    ) {
        erreur.value = 'Le pourcentage de sécurité doit être compris entre 0 et 5.'
        return
    }

    const donnees = {
        typevente: formulaire.value.typevente,
        modepaiement: formulaire.value.modepaiement,

        client: clientSelectionne.value.id,
        produit: produitSelectionne.value.id,

        quantite: Number(formulaire.value.quantite),
        prix_unitaire: prixUnitaire.value,

        pourcentage_securite: Number(
            formulaire.value.pourcentage_securite
        ),

        frais_timbre: Number(formulaire.value.frais_timbre),

        date_rdv_livraison: formulaire.value.date_rdv_livraison,
        observation: formulaire.value.observation,

        cdex: Number(formulaire.value.cdex),
        directeur_station: Number(formulaire.value.directeur)
    }

    enregistrement.value = true

    try {
        // Django génère automatiquement le numéro du contrat.
        const reponse = await apiPost<any>('/contrats/', donnees)

        const numeroCree =
            reponse?.numcontrat ??
            reponse?.data?.numcontrat ??
            ''

        const rechargementReussi = await chargerDonnees()

        afficherFormulaire.value = false
        rechercheContrat.value = ''
        periodeSelectionnee.value = 'TOUS'
        datePreciseSelectionnee.value = ''

        if (!rechargementReussi) {
            succes.value = numeroCree
                ? `Contrat ${numeroCree} enregistré. La liste n’a pas pu être actualisée.`
                : 'Contrat enregistré, mais la liste n’a pas pu être actualisée.'
            return
        }

        succes.value = numeroCree
            ? `Contrat ${numeroCree} enregistré avec succès.`
            : 'Contrat enregistré avec succès.'

        reinitialiserFormulaire()

    } catch (e: any) {
        console.error('Erreur création contrat :', e)
        console.error('Détails de la réponse :', e?.response?.data)

        erreur.value =
            e?.message ||
            'Une erreur est survenue lors de l’enregistrement du contrat.'

    } finally {
        enregistrement.value = false
    }
}

/* =====================================================
   INITIALISATION
===================================================== */

onMounted(async () => {
    const resultat = await chargerDonnees()

    if (resultat) {
        chargerClientTransmis()
    }
})
</script>

<template>
    <div class="page-contrat">

        <!-- EN-TÊTE -->

        <div class="page-header">
            <div>
                <h1>
                    {{ afficherFormulaire ? 'Nouveau contrat' : 'Gestion des contrats' }}
                </h1>

                <p v-if="afficherFormulaire">
                    Enregistrement d'un nouveau contrat de vente
                </p>

                <p v-else>
                    Consultation et suivi des contrats de vente
                </p>
            </div>

            <button
                v-if="!afficherFormulaire"
                type="button"
                class="btn-nouveau"
                @click="nouveauContrat"
            >
                ＋ Créer un nouveau contrat
            </button>

            <button
                v-else
                type="button"
                class="btn-retour"
                @click="retournerListe"
            >
                ← Retour à la liste
            </button>
        </div>

        <!-- MESSAGES -->

        <div v-if="erreur" class="message erreur">
            <span>⚠</span>
            <span>{{ erreur }}</span>
            <button type="button" @click="erreur = ''">×</button>
        </div>

        <div v-if="succes" class="message succes">
            <span>✓</span>
            <span>{{ succes }}</span>
            <button type="button" @click="succes = ''">×</button>
        </div>

        <div v-if="chargement" class="chargement">
            Chargement des données...
        </div>

        <!-- LISTE DES CONTRATS -->

        <div v-else-if="!afficherFormulaire">

            <!-- STATISTIQUES -->

            <div class="statistiques">
                <div class="stat-card">
                    <div class="stat-icon vert">📄</div>
                    <div>
                        <span>Total des contrats</span>
                        <h2>{{ totalContrats }}</h2>
                    </div>
                </div>

                <div class="stat-card">
                    <div class="stat-icon bleu">✓</div>
                    <div>
                        <span>Contrats honorés</span>
                        <h2>{{ contratsHonores }}</h2>
                    </div>
                </div>

                <div class="stat-card">
                    <div class="stat-icon orange">⌛</div>
                    <div>
                        <span>Contrats non honorés</span>
                        <h2>{{ contratsNonHonores }}</h2>
                    </div>
                </div>
            </div>

            <!-- RECHERCHE ET CALENDRIER -->

            <section class="card-liste">

                <div class="outils-contrats">

                    <div class="recherche-contrat">
                        <span>⌕</span>
                        <input
                            v-model="rechercheContrat"
                            type="search"
                            placeholder="Rechercher par numéro de contrat..."
                        >
                    </div>

                    <div class="calendrier-wrapper">

                        <button
                            type="button"
                            class="btn-calendrier"
                            @click="calendrierOuvert = !calendrierOuvert"
                        >
                            <span>📅</span>
                            Calendrier
                            <span>▾</span>
                        </button>

                        <div
                            v-if="calendrierOuvert"
                            class="menu-calendrier"
                        >
                            <button
                                v-for="periode in periodes"
                                :key="periode.valeur"
                                type="button"
                                :class="{
                                    active: periodeSelectionnee === periode.valeur
                                }"
                                @click="choisirPeriode(periode.valeur)"
                            >
                                {{ periode.libelle }}
                            </button>

                            <!-- CALENDRIER POUR UNE DATE PRÉCISE -->

                            <div
                                v-if="periodeSelectionnee === 'DATE_PRECISE'"
                                class="selection-date"
                            >
                                <label for="date-precise">
                                    Sélectionner une date
                                </label>

                                <input
                                    id="date-precise"
                                    v-model="datePreciseSelectionnee"
                                    type="date"
                                >

                                <button
                                    type="button"
                                    class="btn-valider-date"
                                    :disabled="!datePreciseSelectionnee"
                                    @click="choisirDatePrecise"
                                >
                                    Afficher les contrats
                                </button>
                            </div>
                        </div>
                    </div>
                </div>

                <div class="periode-active">
                    Période affichée :
                    <strong>{{ libellePeriode }}</strong>
                </div>

                <!-- TABLEAU -->

                <div
                    v-if="contratsFiltres.length > 0"
                    class="tableau-responsive"
                >
                    <table>
                        <thead>
                            <tr>
                                <th>N° Contrat</th>
                                <th>Date</th>
                                <th>Client</th>
                                <th>Produit</th>
                                <th>Type de vente</th>
                                <th>Quantité</th>
                                <th>Montant total</th>
                                <th>État</th>
                            </tr>
                        </thead>

                        <tbody>
                            <tr
                                v-for="contrat in contratsFiltres"
                                :key="contrat.id ?? contrat.num_contrat"
                            >
                                <td>
                                    <strong class="numero-contrat">
                                        {{ contrat.num_contrat }}
                                    </strong>
                                </td>

                                <td>{{ dateLisible(contrat.date_contrat) }}</td>

                                <td>{{ nomClientContrat(contrat) }}</td>

                                <td>{{ nomProduitContrat(contrat) }}</td>

                                <td>{{ contrat.type_vente }}</td>

                                <td>{{ contrat.quantite }}</td>

                                <td class="montant">
                                    {{ monnaie(Number(contrat.montant_total)) }}
                                </td>

                                <td>
                                    <span
                                        v-if="contrat.honore === true"
                                        class="statut-honore"
                                    >
                                        ✓ Honoré
                                    </span>

                                    <span
                                        v-else
                                        class="statut-non-honore"
                                    >
                                        En attente
                                    </span>
                                </td>
                            </tr>
                        </tbody>
                    </table>
                </div>

                <div v-else class="liste-vide">
                    <span>📄</span>
                    <h3>Aucun contrat trouvé</h3>
                    <p>
                        Aucun contrat ne correspond à votre recherche
                        ou à la période sélectionnée.
                    </p>
                </div>

                <div class="pied-tableau">
                    {{ contratsFiltres.length }} contrat(s) affiché(s)
                </div>

            </section>
        </div>

        <!-- FORMULAIRE DE CRÉATION -->

        <form
            v-else
            class="formulaire-contrat"
            @submit.prevent="enregistrerContrat"
        >

            <!-- 01 - INFORMATIONS GÉNÉRALES -->

            <section class="section-formulaire">
                <div class="titre-section">
                    <span>01</span>
                    <div>
                        <h2>Informations générales</h2>
                        <p>Informations principales du contrat</p>
                    </div>
                </div>

                <div class="grille-formulaire">

                    <div class="champ">
                        <label>Numéro du contrat</label>
                        <input
                            type="text"
                            value="Généré automatiquement après enregistrement"
                            readonly
                        >
                    </div>

                    <div class="champ">
                        <label>Date du contrat</label>
                        <input
                            v-model="formulaire.datecontrat"
                            type="date"
                            readonly
                        >
                    </div>

                    <div class="champ">
                        <label>Type de vente <span>*</span></label>
                        <select v-model="formulaire.typevente" required>
                            <option value="LOCAL">Locale</option>
                            <option value="EXTERNE">Externe</option>
                        </select>
                    </div>

                </div>
            </section>

            <!-- 02 - CLIENT -->

            <section class="section-formulaire">
                <div class="titre-section">
                    <span>02</span>
                    <div>
                        <h2>Informations du client</h2>
                        <p>Sélectionner le client concerné</p>
                    </div>
                </div>

                <div class="grille-formulaire">

                    <div class="champ">
                        <label>Code client <span>*</span></label>

                        <CustomSelect
                            v-model="formulaire.client"
                            :options="clients"
                            value-key="code_client"
                            :display-keys="['code_client', 'nom_prenom']"
                            :search-keys="[
                                'code_client',
                                'nom_prenom',
                                'contact',
                                'region'
                            ]"
                            placeholder="Rechercher par code, nom ou numéro de téléphone..."
                        />
                    </div>

                    <div class="champ">
                        <label>Nom et prénoms</label>
                        <input
                            :value="clientSelectionne?.nom_prenom ?? ''"
                            type="text"
                            readonly
                        >
                    </div>

                    <div class="champ">
                        <label>Contact</label>
                        <input
                            :value="clientSelectionne?.contact ?? ''"
                            type="text"
                            readonly
                        >
                    </div>

                    <div class="champ">
                        <label>Région</label>
                        <input
                            :value="clientSelectionne?.region ?? ''"
                            type="text"
                            readonly
                        >
                    </div>

                </div>
            </section>

            <!-- 03 - PRODUIT -->

            <section class="section-formulaire">
                <div class="titre-section">
                    <span>03</span>
                    <div>
                        <h2>Informations du produit</h2>
                        <p>Produit et quantité commandée</p>
                    </div>
                </div>

                <div class="grille-formulaire">

                    <div class="champ">
                        <label>Code produit <span>*</span></label>

                        <CustomSelect
                            v-model="formulaire.produit"
                            :options="produits"
                            value-key="code_produit"
                            :display-keys="['code_produit', 'designationprod']"
                            :search-keys="[
                                'code_produit',
                                'designationprod',
                                'stockdisponible',
                                'prix_unitaire_local',
                                'prix_unitaire_externe'
                            ]"
                            placeholder="Rechercher un produit..."
                        />
                    </div>

                    <div class="champ">
                        <label>Désignation</label>
                        <input
                            :value="produitSelectionne?.designationprod ?? ''"
                            type="text"
                            readonly
                        >
                    </div>

                    <div class="champ">
                        <label>Stock disponible</label>
                        <input
                            :value="produitSelectionne?.stockdisponible ?? 0"
                            type="number"
                            readonly
                        >
                    </div>

                    <div class="champ">
                        <label>Prix unitaire local</label>
                        <input
                            :value="monnaie(Number(produitSelectionne?.prix_unitaire_local ?? 0))"
                            type="text"
                            readonly
                        >
                    </div>

                    <div class="champ">
                        <label>Prix unitaire externe</label>
                        <input
                            :value="monnaie(Number(produitSelectionne?.prix_unitaire_externe ?? 0))"
                            type="text"
                            readonly
                        >
                    </div>

                    <div class="champ">
                        <label>Prix unitaire appliqué</label>
                        <input
                            :value="monnaie(prixUnitaire)"
                            type="text"
                            readonly
                        >
                    </div>

                    <div class="champ">
                        <label>Quantité commandée <span>*</span></label>

                        <input
                            v-model.number="formulaire.quantite"
                            type="number"
                            min="1"
                            required
                        >

                        <small
                            v-if="stockInsuffisant"
                            class="texte-erreur"
                        >
                            Stock insuffisant pour cette quantité.
                        </small>
                    </div>

                </div>
            </section>

            <!-- 04 - INFORMATIONS FINANCIÈRES -->

            <section class="section-formulaire">
                <div class="titre-section">
                    <span>04</span>
                    <div>
                        <h2>Informations financières</h2>
                        <p>Calcul des montants du contrat</p>
                    </div>
                </div>

                <div class="grille-formulaire">

                    <div class="champ">
                        <label>Pourcentage de sécurité</label>
                        <input
                            v-model.number="formulaire.pourcentage_securite"
                            type="number"
                            min="0"
                            max="5"
                            step="1"
                        >
                        <small>Valeur autorisée : 0 à 5</small>
                    </div>

                    <div class="champ">
                        <label>Volant de sécurité (%)</label>
                        <input
                            :value="montantVolantSecurite"
                            type="number"
                            readonly
                        >
                    </div>

                    <div class="champ">
                        <label>Montant hors taxe</label>
                        <input
                            :value="monnaie(montantHT)"
                            type="text"
                            readonly
                        >
                    </div>

                    <div class="champ">
                        <label>Remise</label>
                        <input
                            :value="monnaie(montantRemise)"
                            type="text"
                            readonly
                        >
                    </div>

                    <div class="champ">
                        <label>Mode de paiement <span>*</span></label>
                        <select
                            v-model="formulaire.modepaiement"
                            required
                        >
                            <option value="ESPECES">Espèces</option>
                            <option value="CHEQUE">Chèque</option>
                            <option value="VIREMENT">Virement bancaire</option>
                            <option value="MOBILE_MONEY">Mobile Money</option>
                            <option value="WAVE">Wave</option>
                        </select>
                    </div>

                    <div class="champ">
                        <label>Frais de timbre</label>
                        <input
                            v-model.number="formulaire.frais_timbre"
                            type="number"
                            min="0"
                            :disabled="formulaire.modepaiement !== 'ESPECES'"
                        >
                        <small>
                            Applicable uniquement pour les paiements en espèces.
                        </small>
                    </div>

                </div>

                <div class="resume-financier">
                    <div>
                        <span>Montant total du contrat</span>
                        <strong>{{ monnaie(montantTotal) }}</strong>
                    </div>
                </div>
            </section>

            <!-- 05 - SUIVI DU CONTRAT -->

            <section class="section-formulaire">
                <div class="titre-section">
                    <span>05</span>
                    <div>
                        <h2>Suivi du contrat</h2>
                        <p>Informations de livraison et de règlement</p>
                    </div>
                </div>

                <div class="grille-formulaire">

                    <div class="champ">
                        <label>Cumul des versements</label>
                        <input
                            :value="monnaie(cumulVersement)"
                            type="text"
                            readonly
                        >
                    </div>

                    <div class="champ">
                        <label>Reste à payer</label>
                        <input
                            :value="monnaie(resteAPayer)"
                            type="text"
                            readonly
                        >
                    </div>

                    <div class="champ">
                        <label>Cumul des livraisons</label>
                        <input
                            :value="cumulLivraison"
                            type="number"
                            readonly
                        >
                    </div>

                    <div class="champ">
                        <label>Reste à livrer</label>
                        <input
                            :value="resteALivrer"
                            type="number"
                            readonly
                        >
                    </div>

                    <div class="champ">
                        <label>Date de rendez-vous de livraison <span>*</span></label>
                        <input
                            v-model="formulaire.date_rdv_livraison"
                            type="date"
                            required
                        >
                    </div>

                    <div class="champ">
                        <label>État du contrat</label>
                        <input
                            type="text"
                            value="Non honoré"
                            readonly
                        >
                    </div>

                </div>

                <div class="champ">
                    <label>Observation</label>
                    <textarea
                        v-model="formulaire.observation"
                        rows="3"
                        placeholder="Ajouter une observation..."
                    ></textarea>
                </div>
            </section>

            <!-- 06 - RESPONSABLES -->

            <section class="section-formulaire">
                <div class="titre-section">
                    <span>06</span>
                    <div>
                        <h2>Responsables</h2>
                        <p>Personnels responsables du contrat</p>
                    </div>
                </div>

                <div class="grille-formulaire">

                    <div class="champ">
                        <label>CDEX <span>*</span></label>
                        <select v-model="formulaire.cdex" required>
                            <option value="">Sélectionner le CDEX</option>

                            <option
                                v-for="utilisateur in Utilisateurs"
                                :key="utilisateur.id"
                                :value="String(utilisateur.idUtilisateur)"
                            >
                                {{ utilisateur.nom_prenom }}
                            </option>
                        </select>
                    </div>

                    <div class="champ">
                        <label>Directeur de station <span>*</span></label>
                        <select
                            v-model="formulaire.directeur"
                            required
                        >
                            <option value="">
                                Sélectionner le directeur
                            </option>

                            <option
                                v-for="utilisateur in Utilisateurs"
                                :key="utilisateur.id"
                                :value="String(utilisateur.idUtilisateur)"
                            >
                                {{ utilisateur.nom_prenom }}
                            </option>
                        </select>
                    </div>

                    <div class="champ">
                        <label>Utilisateur connecté</label>
                        <input
                            :value="commisVente"
                            type="text"
                            readonly
                        >
                    </div>

                </div>
            </section>

            <!-- ACTIONS -->

            <div class="actions-formulaire">

                <button
                    type="button"
                    class="btn-annuler"
                    @click="retournerListe"
                    :disabled="enregistrement"
                >
                    Annuler
                </button>

                <button
                    type="submit"
                    class="btn-enregistrer"
                    :disabled="enregistrement || stockInsuffisant"
                >
                    {{
                        enregistrement
                            ? 'Enregistrement...'
                            : 'Enregistrer le contrat'
                    }}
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
    min-height: 100vh;
    padding: 25px;
    background: #edf4ee;
    color: #263b2c;
}

/* EN-TÊTE */

.page-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 15px;
    margin-bottom: 25px;
}

.page-header h1 {
    margin-bottom: 6px;
    color: #176b3a;
    font-size: 24px;
}

.page-header p {
    color: #78887c;
    font-size: 13px;
}

.btn-nouveau,
.btn-retour {
    padding: 13px 18px;
    border: none;
    border-radius: 8px;
    font-size: 13px;
    font-weight: 600;
    cursor: pointer;
    transition: .2s;
}

.btn-nouveau,
.btn-enregistrer {
    background: #23834a;
    color: white;
}

.btn-nouveau:hover,
.btn-enregistrer:hover {
    background: #176b3a;
}

.btn-retour {
    background: #e1f0e5;
    color: #176b3a;
}

/* MESSAGES */

.message {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 13px 15px;
    margin-bottom: 15px;
    border-radius: 8px;
    font-size: 13px;
    overflow-wrap: anywhere;
}

.message button {
    margin-left: auto;
    border: none;
    background: transparent;
    font-size: 20px;
    cursor: pointer;
}

.erreur {
    border: 1px solid #f1cccc;
    background: #fff0f0;
    color: #b52b2b;
}

.succes {
    border: 1px solid #c9e9d0;
    background: #e9f8ed;
    color: #176b3a;
}

.chargement {
    padding: 45px;
    text-align: center;
    color: #718276;
}

/* STATISTIQUES */

.statistiques {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 18px;
    margin-bottom: 22px;
}

.stat-card {
    display: flex;
    align-items: center;
    gap: 15px;
    padding: 20px;
    border: 1px solid #e0eae2;
    border-radius: 11px;
    background: white;
    box-shadow: 0 3px 12px rgba(25, 70, 40, .04);
}

.stat-icon {
    display: grid;
    width: 46px;
    height: 46px;
    place-items: center;
    border-radius: 10px;
    font-size: 21px;
}

.stat-icon.vert {
    background: #e4f5e9;
}

.stat-icon.bleu {
    background: #e7f0ff;
}

.stat-icon.orange {
    background: #fff1df;
}

.stat-card span {
    color: #718276;
    font-size: 12px;
}

.stat-card h2 {
    margin-top: 5px;
    color: #176b3a;
    font-size: 24px;
}

/* LISTE DES CONTRATS */

.card-liste {
    padding: 20px;
    border: 1px solid #e0eae2;
    border-radius: 12px;
    background: white;
    box-shadow: 0 3px 12px rgba(25, 70, 40, .04);
}

.outils-contrats {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 15px;
    margin-bottom: 15px;
}

.recherche-contrat {
    display: flex;
    align-items: center;
    gap: 10px;
    width: 420px;
    max-width: 100%;
    padding: 11px 14px;
    border: 1px solid #dce6de;
    border-radius: 8px;
    background: #f7faf7;
}

.recherche-contrat:focus-within {
    border-color: #23834a;
    box-shadow: 0 0 0 3px rgba(35, 131, 74, .08);
}

.recherche-contrat span {
    color: #718276;
    font-size: 21px;
}

.recherche-contrat input {
    width: 100%;
    border: none;
    outline: none;
    background: transparent;
    color: #263b2c;
    font-size: 13px;
}

.calendrier-wrapper {
    position: relative;
}

.btn-calendrier {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 12px 16px;
    border: 1px solid #cfe2d3;
    border-radius: 8px;
    background: #eaf5ed;
    color: #176b3a;
    font-weight: 600;
    cursor: pointer;
}

.menu-calendrier {
    position: absolute;
    z-index: 100;
    top: calc(100% + 8px);
    right: 0;
    width: 240px;
    padding: 7px;
    border: 1px solid #dce6de;
    border-radius: 9px;
    background: white;
    box-shadow: 0 8px 25px rgba(0, 0, 0, .12);
}

.menu-calendrier button {
    display: block;
    width: 100%;
    padding: 11px;
    border: none;
    border-radius: 6px;
    background: white;
    color: #455b4a;
    text-align: left;
    cursor: pointer;
    font-size: 12px;
}

.menu-calendrier button:hover,
.menu-calendrier button.active {
    background: #eaf5ed;
    color: #176b3a;
    font-weight: 700;
}

.periode-active {
    margin-bottom: 18px;
    color: #718276;
    font-size: 12px;
}

.periode-active strong {
    color: #176b3a;
}

/* TABLEAU */

.tableau-responsive {
    width: 100%;
    overflow-x: auto;
}

table {
    width: 100%;
    min-width: 900px;
    border-collapse: collapse;
}

thead {
    background: #f0f7f1;
}

th {
    padding: 15px 12px;
    color: #526e59;
    text-align: left;
    font-size: 12px;
    white-space: nowrap;
}

td {
    padding: 15px 12px;
    border-top: 1px solid #edf1ed;
    color: #526357;
    font-size: 12px;
}

tbody tr:hover {
    background: #f8fbf8;
}

.numero-contrat {
    color: #176b3a;
}

.montant {
    color: #176b3a;
    font-weight: 700;
    white-space: nowrap;
}

.statut-honore,
.statut-non-honore {
    display: inline-block;
    padding: 6px 10px;
    border-radius: 20px;
    font-size: 11px;
    font-weight: 600;
    white-space: nowrap;
}

.statut-honore {
    background: #e4f5e9;
    color: #176b3a;
}

.statut-non-honore {
    background: #fff1df;
    color: #a56a17;
}

.liste-vide {
    padding: 50px 15px;
    color: #718276;
    text-align: center;
}

.liste-vide span {
    font-size: 38px;
}

.liste-vide h3 {
    margin: 12px 0 7px;
    color: #176b3a;
}

.liste-vide p {
    font-size: 12px;
}

.pied-tableau {
    padding-top: 15px;
    margin-top: 15px;
    border-top: 1px solid #edf1ed;
    color: #718276;
    font-size: 12px;
}

/* FORMULAIRE */

.formulaire-contrat {
    display: flex;
    flex-direction: column;
    gap: 20px;
}

.section-formulaire {
    padding: 23px;
    border: 1px solid #e0eae2;
    border-radius: 12px;
    background: white;
    box-shadow: 0 3px 12px rgba(25, 70, 40, .04);
}

.titre-section {
    display: flex;
    align-items: center;
    gap: 13px;
    margin-bottom: 22px;
    padding-bottom: 15px;
    border-bottom: 1px solid #edf1ed;
}

.titre-section > span {
    display: grid;
    width: 38px;
    height: 38px;
    place-items: center;
    border-radius: 9px;
    background: #e4f5e9;
    color: #176b3a;
    font-size: 13px;
    font-weight: 700;
}

.titre-section h2 {
    margin-bottom: 5px;
    color: #176b3a;
    font-size: 16px;
}

.titre-section p {
    color: #89968c;
    font-size: 11px;
}

.grille-formulaire {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 18px;
}

.champ {
    display: flex;
    flex-direction: column;
    gap: 7px;
    margin-bottom: 15px;
}

.champ label {
    color: #405a47;
    font-size: 12px;
    font-weight: 600;
}

.champ label span {
    color: #d94343;
}

.champ input,
.champ select,
.champ textarea {
    width: 100%;
    min-height: 43px;
    padding: 10px 12px;
    border: 1px solid #dce7dd;
    border-radius: 7px;
    outline: none;
    background: white;
    color: #263e2d;
    font-family: inherit;
    font-size: 13px;
    transition: .2s;
}

.champ input:focus,
.champ select:focus,
.champ textarea:focus {
    border-color: #23834a;
    box-shadow: 0 0 0 3px rgba(35, 131, 74, .08);
}

.champ input[readonly],
.champ input:disabled {
    background: #f0f6f1;
    color: #52715a;
}

.champ small {
    color: #89968c;
    font-size: 11px;
}

.texte-erreur {
    color: #c0392b !important;
}

/* RÉSUMÉ FINANCIER */

.resume-financier {
    display: flex;
    justify-content: flex-end;
    margin-top: 12px;
    padding: 20px;
    border-radius: 9px;
    background: #eaf5ed;
}

.resume-financier div {
    display: flex;
    flex-direction: column;
    gap: 7px;
    text-align: right;
}

.resume-financier span {
    color: #52715a;
    font-size: 12px;
}

.resume-financier strong {
    color: #176b3a;
    font-size: 23px;
}

/* ACTIONS */

.actions-formulaire {
    display: flex;
    justify-content: flex-end;
    gap: 12px;
    padding-bottom: 25px;
}

.actions-formulaire button {
    padding: 13px 20px;
    border-radius: 8px;
    font-size: 13px;
    font-weight: 600;
    cursor: pointer;
    transition: .2s;
}

.actions-formulaire button:disabled {
    opacity: .6;
    cursor: not-allowed;
}

.btn-annuler {
    border: 1px solid #dce7dd;
    background: white;
    color: #657468;
}

.btn-annuler:hover {
    background: #f3f6f3;
}

.btn-enregistrer {
    border: none;
}

/* RESPONSIVE */

@media (max-width: 850px) {
    .statistiques {
        grid-template-columns: 1fr;
    }

    .outils-contrats {
        align-items: stretch;
        flex-direction: column;
    }

    .recherche-contrat,
    .btn-calendrier {
        width: 100%;
    }

    .btn-calendrier {
        justify-content: center;
    }

    .menu-calendrier {
        width: 100%;
    }
}

@media (max-width: 650px) {
    .page-contrat {
        padding: 15px;
    }

    .page-header {
        align-items: flex-start;
        flex-direction: column;
    }

    .grille-formulaire {
        grid-template-columns: 1fr;
        gap: 0;
    }

    .section-formulaire {
        padding: 16px;
    }

    .actions-formulaire {
        flex-direction: column-reverse;
    }

    .actions-formulaire button {
        width: 100%;
    }
}

/* SÉLECTION D'UNE DATE PRÉCISE */

.selection-date {
    padding: 12px 8px 8px;
    margin-top: 7px;
    border-top: 1px solid #e5ece6;
    display: flex;
    flex-direction: column;
    gap: 10px;
}

.selection-date label {
    color: #176b3a;
    font-size: 12px;
    font-weight: 700;
}

.selection-date input {
    width: 100%;
    padding: 10px;
    border: 1px solid #cfe2d3;
    border-radius: 7px;
    outline: none;
    background: #f8fbf8;
    color: #263b2c;
    font-family: inherit;
    font-size: 13px;
    cursor: pointer;
}

.selection-date input:focus {
    border-color: #23834a;
    box-shadow: 0 0 0 3px rgba(35, 131, 74, .08);
}

.btn-valider-date {
    width: 100%;
    padding: 10px;
    border: none;
    border-radius: 7px;
    background: #23834a;
    color: white;
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
}

.btn-valider-date:hover {
    background: #176b3a;
}

.btn-valider-date:disabled {
    opacity: .5;
    cursor: not-allowed;
}
</style>
