
<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import { apiGet, apiPost, type Utilisateur } from '@/utils/scripts/api'
import { utilisateur } from '@/utils/scripts/auth'
import { useRoute } from 'vue-router'
import CustomSelect from '@/components/subcomponents/customSelect.vue'

/* =====================================================
   INTERFACES
===================================================== */

interface Client {
    idClient?: number
    id?: number
    code_client: string
    nom_prenom: string
    contact: string
    region: string
}

interface Produit {
    Id_Produit?: number
    id?: number
    code_produit: string
    designationprod: string
    stockdisponible: number
}

interface DetailProduit {
    idDetailproduit: number
    prix_unitaire_local: number
    prix_unitaire_externe: number
}

interface ProduitDetailProduit {
    IdProduitDetailProduit: number
    detail_produit: number | DetailProduit
    produit: number | Produit
    date_debut: string
    date_fin: string
    est_promotion: boolean
}

interface OptionProduitDetail {
    IdProduitDetailProduit: number
    code_produit: string
    designationprod: string
    stockdisponible: number
    prix_unitaire_local: number
    prix_unitaire_externe: number
    est_promotion: boolean
    date_debut: string
    date_fin: string
}

interface Contrat {
    idContrat?: number
    num_contrat: string
    date_contrat: string
    type_vente: string
    mode_paiement: string
    client: number | Client
    produit_detail: number | ProduitDetailProduit
    quantite: number
    prix_unitaire: number
    pourcentage_securite: number
    frais_timbre: number
    montant_total: number
    statut: string
    est_annuler: string
    observation?: string
    cdex: number | Utilisateur
    directeur: number | Utilisateur
    utilisateur: number | Utilisateur
    honore: boolean
    cumul_versement?: number
    reste_a_payer?: number
    cumul_livraison?: number
    reste_a_livrer?: number
}

interface FormulaireContrat {
    date_contrat: string
    heure_contrat: string
    type_vente: string
    mode_paiement: string
    client: string
    produit_detail: string
    quantite: number
    pourcentage_securite: number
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
const utilisateurs = ref<Utilisateur[]>([])

const chargement = ref(false)
const enregistrement = ref(false)

const erreur = ref('')
const succes = ref('')

const afficherFormulaire = ref(false)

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
    | 'PERSONNALISEE'

const rechercheContrat = ref('')
const calendrierOuvert = ref(false)

const periodeSelectionnee = ref<Periode>('AUJOURD_HUI')

const dateDebutSelectionnee = ref('')
const dateFinSelectionnee = ref('')

const periodes: { valeur: Periode; libelle: string }[] = [
    { valeur: 'TOUS', libelle: 'Tous les contrats' },
    { valeur: 'AUJOURD_HUI', libelle: "Aujourd'hui" },
    { valeur: 'SEMAINE', libelle: 'Une semaine' },
    { valeur: 'MOIS', libelle: 'Un mois' },
    { valeur: 'TRIMESTRE', libelle: 'Un trimestre' },
    { valeur: 'SEMESTRE', libelle: 'Un semestre' },
    { valeur: 'ANNEE', libelle: 'Une année' },
    { valeur: 'PERSONNALISEE', libelle: 'Période personnalisée' }
]

/* =====================================================
   DATE ET HEURE DU CONTRAT
===================================================== */

function dateLocaleISO(): string {
    const maintenant = new Date()

    const annee = maintenant.getFullYear()
    const mois = String(maintenant.getMonth() + 1).padStart(2, '0')
    const jour = String(maintenant.getDate()).padStart(2, '0')

    return `${annee}-${mois}-${jour}`
}

function heureLocale(): string {
    const maintenant = new Date()

    const heures = String(maintenant.getHours()).padStart(2, '0')
    const minutes = String(maintenant.getMinutes()).padStart(2, '0')

    return `${heures}:${minutes}`
}

/* =====================================================
   FORMULAIRE CONTRAT
===================================================== */

function creerFormulaireVide(): FormulaireContrat {
    return {
        date_contrat: dateLocaleISO(),
        heure_contrat: heureLocale(),
        type_vente: 'LOCAL',
        mode_paiement: 'ESPECES',
        client: '',
        produit_detail: '',
        quantite: 0,
        pourcentage_securite: 1,
        observation: '',
        cdex: '',
        directeur: ''
    }
}

const formulaire = ref<FormulaireContrat>(creerFormulaireVide())

/* =====================================================
   NUMÉRO AUTOMATIQUE DU CONTRAT
===================================================== */

/*
   Le numéro est calculé à partir des contrats existants.

   Exemples :
   Aucun contrat : CONT-1
   Dernier contrat : CONT-1 -> CONT-2
   Dernier contrat : CONT-8 -> CONT-9
*/

const prochainNumeroContrat = computed(() => {

    let numeroMaximum = 0

    for (const contrat of contrats.value) {

        const numero = String(contrat.num_contrat ?? '').trim()

        const correspondance = numero.match(/^CONT-(\d+)$/i)

        if (correspondance) {

            const valeur = Number(correspondance[1])

            if (valeur > numeroMaximum) {
                numeroMaximum = valeur
            }
        }
    }

    return `CONT-${numeroMaximum + 1}`
})

/* =====================================================
   UTILISATEUR CONNECTÉ
===================================================== */

const commisVente = computed(() => {
    const u = utilisateur.value as any

    if (!u) return 'Utilisateur non identifié'

    const prenom = u.first_name ?? u.prenom ?? ''
    const nom = u.last_name ?? u.nom ?? ''

    return `${prenom} ${nom}`.trim() ||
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
            reponseProduitDetail,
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

        utilisateurs.value = extraireListe<Utilisateur>(
            reponseUtilisateurs
        )

        produit_detail_produit.value =
            extraireListe<ProduitDetailProduit>(
                reponseProduitDetail
            )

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
   SÉLECTION DU CLIENT
===================================================== */

function idClient(client: Client): number {
    return Number(client.idClient ?? client.id ?? 0)
}

const clientSelectionne = computed(() =>
    clients.value.find(
        client =>
            client.code_client === formulaire.value.client
    ) ?? null
)

/* =====================================================
   PRODUITS : PRODUIT DETAIL PRODUIT
===================================================== */

const optionsProduitDetail = computed<OptionProduitDetail[]>(() => {

    return produit_detail_produit.value.map(item => {

        const produit = typeof item.produit === 'object'
            ? item.produit
            : produits.value.find(
                p => Number(p.Id_Produit ?? p.id) === Number(item.produit)
            )

        const detail = typeof item.detail_produit === 'object'
            ? item.detail_produit
            : null

        return {
            IdProduitDetailProduit: item.IdProduitDetailProduit,

            code_produit: produit?.code_produit ?? '',

            designationprod: produit?.designationprod ?? '',

            stockdisponible: Number(
                produit?.stockdisponible ?? 0
            ),

            prix_unitaire_local: Number(
                detail?.prix_unitaire_local ?? 0
            ),

            prix_unitaire_externe: Number(
                detail?.prix_unitaire_externe ?? 0
            ),

            est_promotion: item.est_promotion,

            date_debut: item.date_debut,

            date_fin: item.date_fin
        }
    })
})

const produitDetailSelectionne = computed(() => {

    return optionsProduitDetail.value.find(
        item =>
            item.IdProduitDetailProduit ===
            Number(formulaire.value.produit_detail)
    ) ?? null

})

/* =====================================================
   RESPONSABLES
===================================================== */

const cdexSelectionne = computed(() =>
    utilisateurs.value.find(
        u => Number((u as any).idUtilisateur ?? u.idUtilisateur) ===
            Number(formulaire.value.cdex)
    ) ?? null
)

const directeurSelectionne = computed(() =>
    utilisateurs.value.find(
        u => Number((u as any).idUtilisateur ?? u.idUtilisateur) ===
            Number(formulaire.value.directeur)
    ) ?? null
)

function nomUtilisateur(u: Utilisateur): string {
    const utilisateurData = u as any

    const prenom = utilisateurData.first_name ??
        utilisateurData.prenom ?? ''

    const nom = utilisateurData.last_name ??
        utilisateurData.nom ?? ''

    return `${prenom} ${nom}`.trim() ||
        utilisateurData.username ||
        utilisateurData.nom_utilisateur ||
        `Utilisateur ${utilisateurData.idUtilisateur ?? u.idUtilisateur}`
}

/* =====================================================
   CALCULS FINANCIERS
===================================================== */

const prixUnitaire = computed(() => {

    const produit = produitDetailSelectionne.value

    if (!produit) return 0

    return formulaire.value.type_vente === 'LOCAL'
        ? produit.prix_unitaire_local
        : produit.prix_unitaire_externe
})

const montantHT = computed(() => {

    return (
        prixUnitaire.value *
        Number(formulaire.value.quantite || 0)
    )
})

const montantVolantSecurite = computed(() => {

    const pourcentage = Number(
        formulaire.value.pourcentage_securite || 0
    )

    const quantite = Number(
        formulaire.value.quantite || 0
    )

    return (pourcentage * quantite) / 100
})

const montantRemise = computed(() => {

    return (
        montantVolantSecurite.value *
        prixUnitaire.value
    )
})

const montantTimbre = computed(() => {

    if (formulaire.value.mode_paiement !== 'ESPECES') {
        return 0
    }

    const montant = montantHT.value

    if (montant <= 5000) return 0
    if (montant > 5000 && montant <= 100000) return 100
    if (montant > 100000 && montant <= 500000) return 500
    if (montant > 500000 && montant <= 1000000) return 1000
    if (montant > 1000000 && montant <= 5000000) return 2000
    return 5000
})

const montantTotal = computed(() => {

    return Math.max(
        0,
        montantHT.value -
        montantRemise.value +
        montantTimbre.value
    )
})

/* =====================================================
   SUIVI DU CONTRAT
===================================================== */

const cumulVersement = computed(() => 0)

const resteAPayer = computed(() => {

    return Math.max(
        0,
        montantTotal.value - cumulVersement.value
    )
})

const cumulLivraison = computed(() => 0)

const resteALivrer = computed(() => {

    return Math.max(
        0,
        Number(formulaire.value.quantite || 0) -
        cumulLivraison.value
    )
})

/* =====================================================
   CONTRÔLE DU STOCK
===================================================== */

const stockInsuffisant = computed(() => {

    if (!produitDetailSelectionne.value) return false

    return Number(formulaire.value.quantite) >
        produitDetailSelectionne.value.stockdisponible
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
    () => formulaire.value.produit_detail,
    () => {
        formulaire.value.quantite = 1
    }
)

/* =====================================================
   CLIENT TRANSMIS DEPUIS CLIENTS.VUE
===================================================== */

function chargerClientTransmis() {

    const codeClient = route.query.client

    if (!codeClient || Array.isArray(codeClient)) return

    const clientTrouve = clients.value.find(
        client => client.code_client === String(codeClient)
    )

    if (!clientTrouve) {
        erreur.value = 'Impossible de retrouver le client sélectionné.'
        return
    }

    formulaire.value.client = clientTrouve.code_client

    afficherFormulaire.value = true

    succes.value = `Client ${clientTrouve.nom_prenom} sélectionné.`
}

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
        case 'PERSONNALISEE':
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

    if (!dateContrat) return false

    const date = dateContrat.slice(0, 10)

    if (periodeSelectionnee.value === 'TOUS') {
        return true
    }

    if (periodeSelectionnee.value === 'PERSONNALISEE') {

        if (!dateDebutSelectionnee.value ||
            !dateFinSelectionnee.value) {
            return false
        }

        return (
            date >= dateDebutSelectionnee.value &&
            date <= dateFinSelectionnee.value
        )
    }

    const debut = dateDebutPeriode(
        periodeSelectionnee.value
    )

    if (!debut) return true

    const fin = new Date()

    const dateDebutISO =
        `${debut.getFullYear()}-${String(debut.getMonth() + 1).padStart(2, '0')}-${String(debut.getDate()).padStart(2, '0')}`

    const dateFinISO =
        `${fin.getFullYear()}-${String(fin.getMonth() + 1).padStart(2, '0')}-${String(fin.getDate()).padStart(2, '0')}`

    return date >= dateDebutISO && date <= dateFinISO
}

const contratsFiltres = computed(() => {

    const terme = normaliserTexte(
        rechercheContrat.value
    )

    return [...contrats.value]
        .filter(contrat => {

            const correspondRecherche =
                !terme ||
                normaliserTexte(
                    contrat.num_contrat
                ).includes(terme)

            return (
                correspondRecherche &&
                correspondPeriode(contrat.date_contrat)
            )
        })
        .sort((a, b) =>
            new Date(b.date_contrat).getTime() -
            new Date(a.date_contrat).getTime()
        )
})

function choisirPeriode(periode: Periode) {

    periodeSelectionnee.value = periode

    erreur.value = ''

    if (periode === 'PERSONNALISEE') {
        calendrierOuvert.value = true
        return
    }

    calendrierOuvert.value = false

    dateDebutSelectionnee.value = ''
    dateFinSelectionnee.value = ''
}

function choisirPeriodePersonnalisee() {

    if (!dateDebutSelectionnee.value ||
        !dateFinSelectionnee.value) {

        erreur.value = 'Veuillez sélectionner les deux dates.'
        return
    }

    if (dateDebutSelectionnee.value > dateFinSelectionnee.value) {

        erreur.value = 'La date de début doit être antérieure ou égale à la date de fin.'
        return
    }

    erreur.value = ''

    periodeSelectionnee.value = 'PERSONNALISEE'

    calendrierOuvert.value = false
}

const libellePeriode = computed(() => {

    if (periodeSelectionnee.value === 'PERSONNALISEE') {

        if (!dateDebutSelectionnee.value ||
            !dateFinSelectionnee.value) {
            return 'Période personnalisée non définie'
        }

        return (
            `Du ${dateLisible(dateDebutSelectionnee.value)}` +
            ` au ${dateLisible(dateFinSelectionnee.value)}`
        )
    }

    return periodes.find(
        periode =>
            periode.valeur === periodeSelectionnee.value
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
   INFORMATIONS DES CONTRATS
===================================================== */

function nomClientContrat(contrat: Contrat): string {

    if (typeof contrat.client === 'object' &&
        contrat.client !== null) {

        return contrat.client.nom_prenom
    }

    return clients.value.find(
        client =>
            idClient(client) === Number(contrat.client)
    )?.nom_prenom ?? 'Client inconnu'
}

function nomProduitContrat(contrat: Contrat): string {

    if (typeof contrat.produit_detail === 'object' &&
        contrat.produit_detail !== null) {

        const detail = contrat.produit_detail

        if (typeof detail.produit === 'object') {
            return detail.produit.designationprod
        }
    }

    const detail = produit_detail_produit.value.find(
        item =>
            item.IdProduitDetailProduit ===
            Number(contrat.produit_detail)
    )

    if (detail) {

        if (typeof detail.produit === 'object') {
            return detail.produit.designationprod
        }

        const produit = produits.value.find(
            p => Number(p.Id_Produit ?? p.id) ===
                Number(detail.produit)
        )

        return produit?.designationprod ?? 'Produit inconnu'
    }

    return 'Produit inconnu'
}

function dateLisible(date: string): string {

    if (!date) return 'Non renseignée'

    const valeur = new Date(`${date.slice(0, 10)}T12:00:00`)

    if (Number.isNaN(valeur.getTime())) return date

    return new Intl.DateTimeFormat('fr-FR', {
        day: '2-digit',
        month: '2-digit',
        year: 'numeric'
    }).format(valeur)
}

/* Affichage de l'heure enregistrée avec le contrat */

function heureLisible(dateHeure: string): string {

    if (!dateHeure) return '--:--'

    const correspondance = dateHeure.match(/T(\d{2}):(\d{2})/)

    if (correspondance) {
        return `${correspondance[1]}:${correspondance[2]}`
    }

    return '--:--'
}

/* =====================================================
   NAVIGATION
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
   RÉINITIALISATION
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

    if (!produitDetailSelectionne.value) {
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

    const tauxSecurite = Number(formulaire.value.pourcentage_securite)

    if (
        !Number.isInteger(tauxSecurite) ||
        tauxSecurite < 1 ||
        tauxSecurite > 5
    ) {
        erreur.value = 'Le pourcentage de sécurité doit être un nombre entier compris entre 1 et 5.'
        return
    }

    if (!formulaire.value.date_contrat || !formulaire.value.heure_contrat) {
        erreur.value = 'La date et l’heure du contrat sont obligatoires.'
        return
    }

    const utilisateurConnecte = utilisateur.value as any

    const idUtilisateur = Number(
        utilisateurConnecte?.idUtilisateur ??
        utilisateurConnecte?.id
    )

    if (!idUtilisateur) {
        erreur.value = "Impossible d'identifier l'utilisateur connecté."
        return
    }

    /*
       On combine la date et l'heure dans le champ
       date_contrat envoyé au backend.
    */

    const dateHeureContrat =
        `${formulaire.value.date_contrat}T${formulaire.value.heure_contrat}:00`

    const donnees = {

        num_contrat: prochainNumeroContrat.value,

        date_contrat: dateHeureContrat,

        type_vente: formulaire.value.type_vente,

        mode_paiement: formulaire.value.mode_paiement,

        produit_detail:
            produitDetailSelectionne.value.IdProduitDetailProduit,

        client: idClient(clientSelectionne.value),

        quantite: Number(formulaire.value.quantite),

        prix_unitaire: prixUnitaire.value,

        pourcentage_securite:
            Number(formulaire.value.pourcentage_securite),

        frais_timbre: montantTimbre.value,

        montant_total: montantTotal.value,

        observation: formulaire.value.observation,

        cdex: Number(formulaire.value.cdex),

        directeur: Number(formulaire.value.directeur),

        utilisateur: idUtilisateur,

        statut: 'EN_COURS',

        est_annuler: 'ACTIF'
    }

    enregistrement.value = true

    try {

        const reponse = await apiPost<any>(
            '/contrats/',
            donnees
        )

        const numeroCree =
            reponse?.num_contrat ??
            reponse?.data?.num_contrat ??
            donnees.num_contrat

        const rechargementReussi = await chargerDonnees()

        afficherFormulaire.value = false

        rechercheContrat.value = ''

        periodeSelectionnee.value = 'AUJOURD_HUI'

        dateDebutSelectionnee.value = ''
        dateFinSelectionnee.value = ''

        succes.value = numeroCree
            ? `Contrat ${numeroCree} enregistré avec succès.`
            : 'Contrat enregistré avec succès.'

        if (!rechargementReussi) {
            succes.value += ' La liste n’a pas pu être actualisée.'
        }

        reinitialiserFormulaire()

    } catch (e: any) {

        console.error('Erreur création contrat :', e)

        console.error(
            'Détails de la réponse :',
            e?.response?.data
        )

        erreur.value =
            e?.message ??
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

                <p>
                    {{ afficherFormulaire
                        ? "Enregistrement d'un nouveau contrat de vente"
                        : "Consultation et suivi des contrats de vente"
                    }}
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

                            <!-- PÉRIODE PERSONNALISÉE -->

                            <div
                                v-if="periodeSelectionnee === 'PERSONNALISEE'"
                                class="selection-date"
                            >

                                <label for="date-debut">
                                    Date de début
                                </label>

                                <input
                                    id="date-debut"
                                    v-model="dateDebutSelectionnee"
                                    type="date"
                                    :max="dateFinSelectionnee || undefined"
                                >

                                <label for="date-fin">
                                    Date de fin
                                </label>

                                <input
                                    id="date-fin"
                                    v-model="dateFinSelectionnee"
                                    type="date"
                                    :min="dateDebutSelectionnee || undefined"
                                >

                                <button
                                    type="button"
                                    class="btn-valider-date"
                                    :disabled="
                                        !dateDebutSelectionnee ||
                                        !dateFinSelectionnee ||
                                        dateDebutSelectionnee > dateFinSelectionnee
                                    "
                                    @click="choisirPeriodePersonnalisee"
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
                                <th>Heure</th>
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
                                :key="contrat.idContrat ?? contrat.num_contrat"
                            >

                                <td>
                                    <strong class="numero-contrat">
                                        {{ contrat.num_contrat }}
                                    </strong>
                                </td>

                                <td>
                                    {{ dateLisible(contrat.date_contrat) }}
                                </td>

                                <td>
                                    {{ heureLisible(contrat.date_contrat) }}
                                </td>

                                <td>
                                    {{ nomClientContrat(contrat) }}
                                </td>

                                <td>
                                    {{ nomProduitContrat(contrat) }}
                                </td>

                                <td>
                                    {{ contrat.type_vente }}
                                </td>

                                <td>
                                    {{ contrat.quantite }}
                                </td>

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

            <!-- 01 INFORMATIONS GÉNÉRALES -->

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
                            :value="prochainNumeroContrat"
                            type="text"
                            readonly
                        >

                        <small>Numéro généré automatiquement.</small>
                    </div>

                    <div class="champ">
                        <label>Date du contrat</label>

                        <input
                            v-model="formulaire.date_contrat"
                            type="date"
                            readonly
                        >
                    </div>

                    <div class="champ">
                        <label>Heure du contrat</label>

                        <input
                            v-model="formulaire.heure_contrat"
                            type="time"
                            readonly
                        >
                    </div>

                    <div class="champ">
                        <label>Type de vente <span>*</span></label>

                        <select
                            v-model="formulaire.type_vente"
                            required
                        >
                            <option value="LOCAL">Locale</option>
                            <option value="EXTERNE">Externe</option>
                        </select>
                    </div>

                </div>

            </section>

            <!-- 02 CLIENT -->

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
                            placeholder="Rechercher un client..."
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

            <!-- 03 PRODUIT -->

            <section class="section-formulaire">

                <div class="titre-section">
                    <span>03</span>

                    <div>
                        <h2>Informations du produit</h2>
                        <p>
                            Sélection du produit depuis ProduitDetailProduit
                        </p>
                    </div>
                </div>

                <div class="grille-formulaire">

                    <div class="champ">
                        <label>Produit <span>*</span></label>

                        <CustomSelect
                            v-model="formulaire.produit_detail"
                            :options="optionsProduitDetail"
                            value-key="IdProduitDetailProduit"
                            :display-keys="[
                                'code_produit',
                                'designationprod'
                            ]"
                            :search-keys="[
                                'code_produit',
                                'designationprod',
                                'stockdisponible'
                            ]"
                            placeholder="Rechercher un produit..."
                        />
                    </div>

                    <div class="champ">
                        <label>Désignation</label>

                        <input
                            :value="produitDetailSelectionne?.designationprod ?? ''"
                            type="text"
                            readonly
                        >
                    </div>

                    <div class="champ">
                        <label>Stock disponible</label>

                        <input
                            :value="produitDetailSelectionne?.stockdisponible ?? 0"
                            type="number"
                            readonly
                        >
                    </div>

                    <div class="champ">
                        <label>Prix unitaire local</label>

                        <input
                            :value="monnaie(produitDetailSelectionne?.prix_unitaire_local ?? 0)"
                            type="text"
                            readonly
                        >
                    </div>

                    <div class="champ">
                        <label>Prix unitaire externe</label>

                        <input
                            :value="monnaie(produitDetailSelectionne?.prix_unitaire_externe ?? 0)"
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
                        <label>Promotion</label>

                        <input
                            :value="produitDetailSelectionne?.est_promotion ? 'Oui' : 'Non'"
                            type="text"
                            readonly
                        >
                    </div>

                    <div class="champ">
                        <label>Début de validité</label>

                        <input
                            :value="produitDetailSelectionne?.date_debut ?? ''"
                            type="text"
                            readonly
                        >
                    </div>

                    <div class="champ">
                        <label>Fin de validité</label>

                        <input
                            :value="produitDetailSelectionne?.date_fin ?? ''"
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

            <!-- 04 INFORMATIONS FINANCIÈRES -->

            <section class="section-formulaire">

                <div class="titre-section">
                    <span>04</span>

                    <div>
                        <h2>Informations financières</h2>
                        <p>Calcul automatique des montants du contrat</p>
                    </div>
                </div>

                <div class="grille-formulaire">

                    <div class="champ champ-securite">
                        <label>Pourcentage de sécurité (%) <span>*</span></label>

                        <div class="securite-choix" role="group" aria-label="Choisir le pourcentage de sécurité">
                            <button
                                v-for="taux in [1, 2, 3, 4, 5]"
                                :key="taux"
                                type="button"
                                class="securite-option"
                                :class="{ active: formulaire.pourcentage_securite === taux }"
                                :aria-pressed="formulaire.pourcentage_securite === taux"
                                @click="formulaire.pourcentage_securite = taux"
                            >
                                <strong>{{ taux }}</strong>
                                <span>%</span>
                            </button>
                        </div>

                        <small>Choisissez obligatoirement une valeur entière de 1 à 5 %.</small>
                    </div>

                    <div class="champ">
                        <label>Volant de sécurité (quantité)</label>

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
                            v-model="formulaire.mode_paiement"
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
                            :value="monnaie(montantTimbre)"
                            type="text"
                            readonly
                        >

                        <small>
                            Calcul automatique selon le montant HT.
                            Applicable uniquement aux paiements en espèces.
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

            <!-- 05 SUIVI DU CONTRAT -->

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

            <!-- 06 RESPONSABLES -->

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

                        <select
                            v-model="formulaire.cdex"
                            required
                        >
                            <option value="">
                                Sélectionner le CDEX
                            </option>

                            <option
                                v-for="u in utilisateurs"
                                :key="(u as any).idUtilisateur ?? u.idUtilisateur"
                                :value="String((u as any).idUtilisateur ?? u.idUtilisateur)"
                            >
                                {{ nomUtilisateur(u) }}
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
                                v-for="u in utilisateurs"
                                :key="(u as any).idUtilisateur ?? u.idUtilisateur"
                                :value="String((u as any).idUtilisateur ?? u.idUtilisateur)"
                            >
                                {{ nomUtilisateur(u) }}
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
                    :disabled="
                        enregistrement ||
                        stockInsuffisant ||
                        !produitDetailSelectionne ||
                        !clientSelectionne
                    "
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
    width: 270px;
    padding: 7px;
    border: 1px solid #dce6de;
    border-radius: 9px;
    background: white;
    box-shadow: 0 8px 25px rgba(0, 0, 0, .12);
}

.menu-calendrier > button {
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

.menu-calendrier > button:hover,
.menu-calendrier > button.active {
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

/* PÉRIODE PERSONNALISÉE */

.selection-date {
    display: flex;
    flex-direction: column;
    gap: 10px;
    padding: 12px 8px 8px;
    margin-top: 7px;
    border-top: 1px solid #e5ece6;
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

/* POURCENTAGE DE SÉCURITÉ */

.champ-securite {
    min-width: 0;
}

.securite-choix {
    display: grid;
    grid-template-columns: repeat(5, minmax(0, 1fr));
    gap: 9px;
    margin-top: 4px;
}

.securite-option {
    display: flex;
    align-items: baseline;
    justify-content: center;
    gap: 3px;
    min-height: 48px;
    border: 1px solid #cfe2d3;
    border-radius: 9px;
    background: #f7faf7;
    color: #45624c;
    cursor: pointer;
    transition: background .2s, border-color .2s, color .2s, transform .2s;
}

.securite-option strong {
    font-size: 18px;
    font-weight: 700;
}

.securite-option span {
    font-size: 12px;
    font-weight: 600;
}

.securite-option:hover {
    border-color: #23834a;
    background: #eaf5ed;
    transform: translateY(-1px);
}

.securite-option.active {
    border-color: #23834a;
    background: #23834a;
    color: #fff;
    box-shadow: 0 3px 9px rgba(35, 131, 74, .18);
}

.securite-option:focus-visible {
    outline: 3px solid rgba(35, 131, 74, .22);
    outline-offset: 2px;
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

    .securite-choix {
        gap: 6px;
    }

    .securite-option {
        min-height: 44px;
    }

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
</style>
