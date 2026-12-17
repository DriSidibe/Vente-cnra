
<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { apiGet, apiPost, apiPut, apiDelete } from '@/utils/scripts/api'
import { utilisateur } from '@/utils/scripts/auth'

/* =====================================================
   INTERFACES
===================================================== */

interface CategorieProduit {
    idCategorie: number
    nom_categorie?: string
    designation?: string
    libelle?: string
    nom?: string
}

interface Produit {
    Id_Produit: number
    categorie: number | CategorieProduit
    utilisateur: number
    code_produit: string
    designation: string
    description: string | null
    stock_disponible: number
    seuil_alerte: number
    actif: boolean
}

interface FormulaireProduit {
    categorie: string
    code_produit: string
    designation: string
    description: string
    stock_disponible: number
    seuil_alerte: number
    actif: boolean
}


interface DetailProduit {
    idDetailProduit: number
    id_Produit: number
    date_debut: string | undefined
    date_fin: string | null
    prix_unitaire_externe: number
    prix_unitaire_local: number
    est_promotion: boolean
}


/* =====================================================
   VARIABLES
===================================================== */

const produits = ref<Produit[]>([])
const categories = ref<CategorieProduit[]>([])

const chargement = ref(false)
const enregistrement = ref(false)

const erreur = ref('')
const succes = ref('')

const recherche = ref('')
const filtreStatut = ref('TOUS')

const afficherFormulaire = ref(false)
const modeModification = ref(false)
const produitEnModification = ref<number | null>(null)

const in_promotion = ref(false)

const formulaire = ref<FormulaireProduit>({
    categorie: '',
    code_produit: '',
    designation: '',
    description: '',
    stock_disponible: 0,
    seuil_alerte: 0,
    actif: true
})

const detailFormulaire = ref<DetailProduit>({
    idDetailProduit: 0,
    id_Produit: 0,
    date_debut: new Date().toISOString().split('T')[0],
    date_fin: null,
    prix_unitaire_externe: 0,
    prix_unitaire_local: 0,
    est_promotion: false
})

const listeDetail = ref<DetailProduit[]>([])


/* =====================================================
   UTILISATEUR CONNECTÉ
===================================================== */

const utilisateurConnecte = computed(() => utilisateur.value)

const idUtilisateur = computed(() => {
    const u = utilisateurConnecte.value as any

    return Number(
        u?.idUtilisateur ??
        u?.id ??
        u?.pk ??
        0
    )
})

const nomUtilisateur = computed(() => {
    const u = utilisateurConnecte.value as any

    return (
        u?.nom_prenom ??
        `${u?.first_name ?? ''} ${u?.last_name ?? ''}`.trim() ??
        u?.username ??
        ''
    )
})

/* =====================================================
   GÉNÉRATION AUTOMATIQUE DU CODE PRODUIT
===================================================== */

const prochainCodeProduit = computed(() => {
    let maximum = 0

    produits.value.forEach(produit => {
        const correspondance = produit.code_produit?.match(/^PROD-(\d+)$/i)

        if (correspondance) {
            maximum = Math.max(maximum, Number(correspondance[1]))
        }
    })

    return `PROD-${maximum + 1}`
})

/* =====================================================
   CATÉGORIE SÉLECTIONNÉE
===================================================== */

const categorieSelectionnee = computed(() => {
    return categories.value.find(
        categorie =>
            String(categorie.idCategorie) === formulaire.value.categorie
    ) ?? null
})

function nomCategorie(categorie: CategorieProduit | number | null | undefined): string {
    if (!categorie) return 'Non renseignée'

    if (typeof categorie === 'number') {
        const resultat = categories.value.find(
            c => c.idCategorie === categorie
        )

        return resultat
            ? nomCategorie(resultat)
            : `Catégorie ${categorie}`
    }

    return (
        categorie.nom_categorie ??
        categorie.designation ??
        categorie.libelle ??
        categorie.nom ??
        `Catégorie ${categorie.idCategorie}`
    )
}

/* =====================================================
   STATISTIQUES
===================================================== */

const totalProduits = computed(() => produits.value.length)

const produitsActifs = computed(() =>
    produits.value.filter(p => p.actif).length
)

const produitsInactifs = computed(() =>
    produits.value.filter(p => !p.actif).length
)

const produitsStockFaible = computed(() =>
    produits.value.filter(
        p => p.stock_disponible <= p.seuil_alerte
    ).length
)

/* =====================================================
   RECHERCHE ET FILTRES
===================================================== */

const produitsFiltres = computed(() => {
    const rechercheTexte = recherche.value.toLowerCase().trim()

    return produits.value.filter(produit => {
        const correspondRecherche =
            produit.code_produit?.toLowerCase().includes(rechercheTexte) ||
            produit.designation?.toLowerCase().includes(rechercheTexte) ||
            nomCategorie(produit.categorie).toLowerCase().includes(rechercheTexte)

        const correspondStatut =
            filtreStatut.value === 'TOUS' ||
            (filtreStatut.value === 'ACTIF' && produit.actif) ||
            (filtreStatut.value === 'INACTIF' && !produit.actif) ||
            (
                filtreStatut.value === 'STOCK_FAIBLE' &&
                produit.stock_disponible <= produit.seuil_alerte
            )

        return correspondRecherche && correspondStatut
    })
})

/* =====================================================
   CHARGEMENT DES DONNÉES
===================================================== */

function extraireListe<T>(reponse: any): T[] {
    if (Array.isArray(reponse)) return reponse
    if (Array.isArray(reponse?.results)) return reponse.results
    if (Array.isArray(reponse?.data)) return reponse.data
    if (Array.isArray(reponse?.data?.results)) return reponse.data.results

    return []
}

async function chargerProduits(): Promise<void> {
    try {
        const reponse = await apiGet<any>('/produit/0/')

        produits.value = extraireListe<Produit>(reponse)

        

    } catch (e: any) {
        console.error('Erreur chargement produits :', e)
        erreur.value = e?.message ?? 'Impossible de charger les produits.'
    }
}

async function chargerCategories(): Promise<void> {
    try {
        const reponse = await apiGet<any>('/categorie_produit/0/')

        categories.value = extraireListe<CategorieProduit>(reponse)

    } catch (e: any) {
        console.error('Erreur chargement catégories :', e)
        erreur.value =
            'Impossible de charger les catégories. Vérifiez la route API des catégories.'
    }
}

async function chargerDonnees(): Promise<void> {
    chargement.value = true
    erreur.value = ''

    await Promise.all([
        chargerProduits(),
        chargerCategories()
    ])

    chargement.value = false
}

/* =====================================================
   RÉINITIALISATION DU FORMULAIRE
===================================================== */

function reinitialiserFormulaire(): void {
    formulaire.value = {
        categorie: '',
        code_produit: prochainCodeProduit.value,
        designation: '',
        description: '',
        stock_disponible: 0,
        seuil_alerte: 0,
        actif: true
    }

    detailFormulaire.value = {
        idDetailProduit: 0,
        id_Produit: 0,
        date_debut: new Date().toISOString().split('T')[0],
        date_fin: null,
        prix_unitaire_externe: 0,
        prix_unitaire_local: 0,
        est_promotion: false
    }

    modeModification.value = false
    produitEnModification.value = null
}

/* =====================================================
   NOUVEAU PRODUIT
===================================================== */

function nouveauProduit(): void {
    erreur.value = ''
    succes.value = ''

    reinitialiserFormulaire()

    afficherFormulaire.value = true
}

/* =====================================================
   MODIFICATION D'UN PRODUIT
===================================================== */

async function modifierProduit(produit: Produit): Promise<void> {
    erreur.value = ''
    succes.value = ''

    modeModification.value = true
    produitEnModification.value = produit.Id_Produit

    const _reponse = await apiGet<any>(`/detail_produit/${produitEnModification.value}/p/`)

    listeDetail.value = extraireListe<DetailProduit>(_reponse)
    const detail = listeDetail.value.at(-1)
    

    detailFormulaire.value = {
        idDetailProduit: detail?.idDetailProduit ?? 0,
        id_Produit: detail?.id_Produit ?? produit.Id_Produit,
        date_debut: detail?.date_debut ?? '0001-01-01',
        date_fin: detail?.date_fin ?? null,
        prix_unitaire_externe: detail?.prix_unitaire_externe ?? 0,
        prix_unitaire_local: detail?.prix_unitaire_local ?? 0,
        est_promotion: detail?.est_promotion ?? false
    }

    in_promotion.value = detailFormulaire.value.est_promotion

      

    formulaire.value = {
        categorie: String(
            typeof produit.categorie === 'object'
                ? produit.categorie.idCategorie
                : produit.categorie
        ),
        code_produit: produit.code_produit,
        designation: produit.designation,
        description: produit.description ?? '',
        stock_disponible: produit.stock_disponible,
        seuil_alerte: produit.seuil_alerte,
        actif: produit.actif
    }

    afficherFormulaire.value = true
}

/* =====================================================
   ANNULATION
===================================================== */

function retournerListe(): void {
    afficherFormulaire.value = false
    erreur.value = ''
    succes.value = ''

    reinitialiserFormulaire()
}

/* =====================================================
   VALIDATION DU FORMULAIRE
===================================================== */

function validerFormulaire(): boolean {
    if (!formulaire.value.categorie) {
        erreur.value = 'Veuillez sélectionner une catégorie.'
        return false
    }

    if (!formulaire.value.designation.trim()) {
        erreur.value = 'Veuillez renseigner la désignation du produit.'
        return false
    }

    if (!Number.isInteger(formulaire.value.stock_disponible) ||
        formulaire.value.stock_disponible < 0) {
        erreur.value = 'Le stock disponible doit être un entier positif ou nul.'
        return false
    }

    if (!Number.isInteger(formulaire.value.seuil_alerte) ||
        formulaire.value.seuil_alerte < 0) {
        erreur.value = 'Le seuil d’alerte doit être un entier positif ou nul.'
        return false
    }

    if (!idUtilisateur.value) {
        erreur.value = "Impossible d'identifier l'utilisateur connecté."
        return false
    }

    return true
}

/* =====================================================
   ENREGISTREMENT ET MODIFICATION
===================================================== */

async function enregistrerProduit(): Promise<void> {
    erreur.value = ''
    succes.value = ''

    if (!validerFormulaire()) return

    const donnees = {
        categorie: Number(formulaire.value.categorie),

        utilisateur: idUtilisateur.value,

        code_produit: formulaire.value.code_produit,

        designation: formulaire.value.designation.trim(),

        description: formulaire.value.description.trim() || null,

        stock_disponible: Number(formulaire.value.stock_disponible),

        seuil_alerte: Number(formulaire.value.seuil_alerte),

        actif: formulaire.value.actif
    }

    const donnees_detail_produit = {
        id_Produit: formulaire.value.code_produit,
        date_debut: detailFormulaire.value.date_debut,
        date_fin: detailFormulaire.value.date_fin,
        prix_unitaire_externe: detailFormulaire.value.prix_unitaire_externe,
        prix_unitaire_local: detailFormulaire.value.prix_unitaire_local,
        est_promotion: detailFormulaire.value.est_promotion
    }

    enregistrement.value = true

    try {
        if (modeModification.value && produitEnModification.value !== null) {
            await apiPut<any>(
                `/produit/${produitEnModification.value}/`,
                donnees
            )

            await apiPut<any>(
                `/detail_produit/0/a/`,
                donnees_detail_produit
            )

            succes.value = 'Produit modifié avec succès.'

        } else {
            await apiPost<any>(
                '/produit/0/',
                donnees
            )
            await apiPost<any>(
                `/detail_produit/0/a/`,
                donnees_detail_produit
            )


            succes.value = 'Produit enregistré avec succès.'
        }

        await chargerProduits()

        afficherFormulaire.value = false
        reinitialiserFormulaire()

    } catch (e: any) {
        console.error('Erreur enregistrement produit :', e)
        console.error('Détails :', e?.response?.data)

        erreur.value =
            e?.message ??
            "Une erreur est survenue lors de l'enregistrement du produit."

    } finally {
        enregistrement.value = false
    }
}

/* =====================================================
   SUPPRESSION D'UN PRODUIT
===================================================== */

async function supprimerProduit(produit: Produit): Promise<void> {
    const confirmation = window.confirm(
        `Voulez-vous vraiment supprimer le produit ${produit.code_produit} - ${produit.designation} ?`
    )

    if (!confirmation) return

    erreur.value = ''
    succes.value = ''

    try {
        await apiDelete<any>(
            `/produit/${produit.Id_Produit}/`
        )

        succes.value = `Le produit ${produit.code_produit} a été supprimé.`

        await chargerProduits()

    } catch (e: any) {
        console.error('Erreur suppression produit :', e)

        erreur.value =
            e?.message ??
            'Impossible de supprimer ce produit.'
    }
}

/* =====================================================
   FORMATAGE
===================================================== */

function dateHeureActuelle(): string {
    return new Intl.DateTimeFormat('fr-FR', {
        day: '2-digit',
        month: '2-digit',
        year: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit',
        hourCycle: 'h23'
    }).format(new Date()).replace(',', '')
}

function stockFaible(produit: Produit): boolean {
    return produit.stock_disponible <= produit.seuil_alerte
}

function changePromotion(){
    in_promotion.value = !in_promotion.value;
    detailFormulaire.value.date_debut = new Date().toISOString().split('T')[0]
    detailFormulaire.value.date_fin = null
}

/* =====================================================
   INITIALISATION
===================================================== */

onMounted(async () => {
    await chargerDonnees()
})
</script>

<template>
    <div class="page-produit">

        <!-- EN-TÊTE -->

        <div class="page-header">
            <div>
                <h1>
                    {{ afficherFormulaire
                        ? (modeModification ? 'Modifier un produit' : 'Nouveau produit')
                        : 'Gestion des produits'
                    }}
                </h1>

                <p>
                    {{ afficherFormulaire
                        ? 'Enregistrement des informations du produit'
                        : 'Consultation et gestion des produits du stock'
                    }}
                </p>
            </div>

            <button
                v-if="!afficherFormulaire"
                type="button"
                class="btn-nouveau"
                @click="nouveauProduit"
            >
                ＋ Nouveau produit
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

        <!-- LISTE DES PRODUITS -->

        <div v-else-if="!afficherFormulaire">

            <!-- STATISTIQUES -->

            <div class="statistiques">

                <div class="stat-card">
                    <div class="stat-icon vert">📦</div>
                    <div>
                        <span>Total des produits</span>
                        <h2>{{ totalProduits }}</h2>
                    </div>
                </div>

                <div class="stat-card">
                    <div class="stat-icon bleu">✓</div>
                    <div>
                        <span>Produits actifs</span>
                        <h2>{{ produitsActifs }}</h2>
                    </div>
                </div>

                <div class="stat-card">
                    <div class="stat-icon gris">○</div>
                    <div>
                        <span>Produits inactifs</span>
                        <h2>{{ produitsInactifs }}</h2>
                    </div>
                </div>

                <div class="stat-card">
                    <div class="stat-icon orange">⚠</div>
                    <div>
                        <span>Stocks faibles</span>
                        <h2>{{ produitsStockFaible }}</h2>
                    </div>
                </div>

            </div>

            <!-- LISTE -->

            <section class="card-liste">

                <div class="outils-produits">

                    <div class="recherche">
                        <span>⌕</span>

                        <input
                            v-model="recherche"
                            type="search"
                            placeholder="Rechercher par code, désignation ou catégorie..."
                        >
                    </div>

                    <select v-model="filtreStatut" class="filtre">
                        <option value="TOUS">Tous les produits</option>
                        <option value="ACTIF">Produits actifs</option>
                        <option value="INACTIF">Produits inactifs</option>
                        <option value="STOCK_FAIBLE">Stocks faibles</option>
                    </select>

                </div>

                <!-- TABLEAU -->

                <div
                    v-if="produitsFiltres.length > 0"
                    class="tableau-responsive"
                >

                    <table>
                        <thead>
                            <tr>
                                <th>Code produit</th>
                                <th>Désignation</th>
                                <th>Catégorie</th>
                                <th>Stock disponible</th>
                                <th>Seuil d'alerte</th>
                                <th>État du stock</th>
                                <th>Statut</th>
                                <th>Actions</th>
                            </tr>
                        </thead>

                        <tbody>
                            <tr
                                v-for="produit in produitsFiltres"
                                :key="produit.Id_Produit"
                            >

                                <td>
                                    <strong class="code-produit">
                                        {{ produit.code_produit }}
                                    </strong>
                                </td>

                                <td>
                                    <strong>{{ produit.designation }}</strong>

                                    <small
                                        v-if="produit.description"
                                        class="description"
                                    >
                                        {{ produit.description }}
                                    </small>
                                </td>

                                <td>
                                    {{ nomCategorie(produit.categorie) }}
                                </td>

                                <td>
                                    <strong>{{ produit.stock_disponible }}</strong>
                                </td>

                                <td>
                                    {{ produit.seuil_alerte }}
                                </td>

                                <td>
                                    <span
                                        v-if="stockFaible(produit)"
                                        class="badge-stock-faible"
                                    >
                                        ⚠ Stock faible
                                    </span>

                                    <span
                                        v-else
                                        class="badge-stock-normal"
                                    >
                                        ✓ Stock normal
                                    </span>
                                </td>

                                <td>
                                    <span
                                        :class="produit.actif ? 'badge-actif' : 'badge-inactif'"
                                    >
                                        {{ produit.actif ? 'Actif' : 'Inactif' }}
                                    </span>
                                </td>

                                <td>
                                    <div class="actions-tableau">

                                        <button
                                            type="button"
                                            class="btn-modifier"
                                            title="Modifier"
                                            @click="modifierProduit(produit)"
                                        >
                                            ✎
                                        </button>

                                        <button
                                            type="button"
                                            class="btn-supprimer"
                                            title="Supprimer"
                                            @click="supprimerProduit(produit)"
                                        >
                                            🗑
                                        </button>

                                    </div>
                                </td>

                            </tr>
                        </tbody>
                    </table>

                </div>

                <div v-else class="liste-vide">
                    <span>📦</span>
                    <h3>Aucun produit trouvé</h3>
                    <p>
                        Aucun produit ne correspond à votre recherche.
                    </p>
                </div>

                <div class="pied-tableau">
                    {{ produitsFiltres.length }} produit(s) affiché(s)
                </div>

            </section>

        </div>

        <!-- FORMULAIRE -->

        <form
            v-else
            class="formulaire-produit"
            @submit.prevent="enregistrerProduit"
        >

            <!-- INFORMATIONS GÉNÉRALES -->

            <section class="section-formulaire">

                <div class="titre-section">
                    <span>01</span>

                    <div>
                        <h2>Informations générales</h2>
                        <p>Informations d'identification du produit</p>
                    </div>
                </div>

                <div class="grille-formulaire">

                    <div class="champ">
                        <label>Code produit</label>

                        <input
                            v-model="formulaire.code_produit"
                            type="text"
                            readonly
                        >

                        <small>
                            Généré automatiquement par l'application.
                        </small>
                    </div>

                    <div class="champ">
                        <label>Date et heure</label>

                        <input
                            :value="dateHeureActuelle()"
                            type="text"
                            readonly
                        >
                    </div>

                    <div class="champ">
                        <label>Catégorie <span>*</span></label>

                        <select
                            v-model="formulaire.categorie"
                            required
                        >
                            <option value="">
                                Sélectionner une catégorie
                            </option>

                            <option
                                v-for="categorie in categories"
                                :key="categorie.idCategorie"
                                :value="String(categorie.idCategorie)"
                            >
                                {{ nomCategorie(categorie) }}
                            </option>
                        </select>
                    </div>

                    <div class="champ">
                        <label>Désignation <span>*</span></label>

                        <input
                            v-model="formulaire.designation"
                            type="text"
                            maxlength="150"
                            placeholder="Nom du produit"
                            required
                        >
                    </div>

                    <div class="champ champ-complet">
                        <label>Description</label>

                        <textarea
                            v-model="formulaire.description"
                            rows="4"
                            placeholder="Description du produit..."
                        ></textarea>
                    </div>

                </div>

            </section>

         

            <section class="section-formulaire">

                <div class="titre-section">
                    <span>02</span>
                    
                    <div>
                        <h2>Détails</h2>
                        <p>Détails sur les prix du produit</p>
                    </div>
                </div>

                <div class="grille-formulaire">

                    <div class="champ">
                        <label>Prix unitaire local</label>

                        <input
                            v-model="detailFormulaire.prix_unitaire_local"
                            type="number"
                            
                        >
                    </div>

                    <div class="champ">
                        <label>Prix unitaire externe</label>

                        <input
                            v-model="detailFormulaire.prix_unitaire_externe"
                            type="number"
                            
                        >
                    </div>

                    <div v-if="in_promotion" class="champ">
                        <label>Début de la promotion</label>

                        <input
                            v-model="detailFormulaire.date_debut"
                            type="date"
                            disabled
                        >
                    </div>

                    <div v-if="in_promotion" class="champ">
                        <label>Fin de la promotion</label>

                        <input
                            v-model="detailFormulaire.date_fin"
                            type="date"
                            
                        >
                    </div>
                    <div class="champ" style="display: flex; align-items: center; flex-direction: row;">
                        
                        <input
                            v-model="detailFormulaire.est_promotion"
                            type="checkbox"
                            @change="changePromotion()"
                        >
                        <p>Est promotion</p>
                    </div>
                </div>

            </section>

            <!-- GESTION DU STOCK -->

            <section class="section-formulaire">

                <div class="titre-section">
                    <span>03</span>

                    <div>
                        <h2>Gestion du stock</h2>
                        <p>Définition du stock disponible et du seuil d'alerte</p>
                    </div>
                </div>

                <div class="grille-formulaire">

                    <div class="champ">
                        <label>Stock disponible <span>*</span></label>

                        <input
                            v-model.number="formulaire.stock_disponible"
                            type="number"
                            min="0"
                            step="1"
                            required
                        >

                        <small>
                            Quantité actuellement disponible.
                        </small>
                    </div>

                    <div class="champ">
                        <label>Seuil d'alerte <span>*</span></label>

                        <input
                            v-model.number="formulaire.seuil_alerte"
                            type="number"
                            min="0"
                            step="1"
                            required
                        >

                        <small>
                            Une alerte sera signalée lorsque le stock sera inférieur ou égal à cette valeur.
                        </small>
                    </div>

                </div>

                <div
                    class="apercu-stock"
                    :class="{
                        faible: formulaire.stock_disponible <= formulaire.seuil_alerte
                    }"
                >
                    <div>
                        <span>État prévisionnel du stock</span>

                        <strong>
                            {{
                                formulaire.stock_disponible <= formulaire.seuil_alerte
                                    ? '⚠ Stock faible'
                                    : '✓ Stock normal'
                            }}
                        </strong>
                    </div>

                    <div>
                        <span>Stock disponible</span>
                        <strong>{{ formulaire.stock_disponible }}</strong>
                    </div>

                </div>

            </section>

            <!-- STATUT -->

            <section class="section-formulaire">

                <div class="titre-section">
                    <span>03</span>

                    <div>
                        <h2>Statut du produit</h2>
                        <p>Activation ou désactivation du produit</p>
                    </div>
                </div>

                <label class="choix-actif">
                    <input
                        v-model="formulaire.actif"
                        type="checkbox"
                    >

                    <span>
                        <strong>Produit actif</strong>
                        <small>
                            Un produit actif peut être utilisé dans les opérations de vente.
                        </small>
                    </span>
                </label>

            </section>

            <!-- UTILISATEUR -->

            <section class="section-formulaire">

                <div class="titre-section">
                    <span>04</span>

                    <div>
                        <h2>Utilisateur responsable</h2>
                        <p>Utilisateur connecté à l'application</p>
                    </div>
                </div>

                <div class="champ">
                    <label>Utilisateur</label>

                    <input
                        :value="nomUtilisateur || 'Utilisateur connecté'"
                        type="text"
                        readonly
                    >
                </div>

            </section>

            <!-- ACTIONS -->

            <div class="actions-formulaire">

                <button
                    type="button"
                    class="btn-annuler"
                    :disabled="enregistrement"
                    @click="retournerListe"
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
                                : 'Enregistrer le produit'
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

.page-produit {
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

.btn-nouveau {
    background: #23834a;
    color: white;
}

.btn-nouveau:hover {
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
    grid-template-columns: repeat(4, minmax(0, 1fr));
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
    flex-shrink: 0;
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

.stat-icon.gris {
    background: #edf0ed;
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

/* LISTE */

.card-liste {
    padding: 20px;
    border: 1px solid #e0eae2;
    border-radius: 12px;
    background: white;
    box-shadow: 0 3px 12px rgba(25, 70, 40, .04);
}

.outils-produits {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 15px;
    margin-bottom: 20px;
}

.recherche {
    display: flex;
    align-items: center;
    gap: 10px;
    width: 520px;
    max-width: 100%;
    padding: 11px 14px;
    border: 1px solid #dce6de;
    border-radius: 8px;
    background: #f7faf7;
}

.recherche:focus-within {
    border-color: #23834a;
    box-shadow: 0 0 0 3px rgba(35, 131, 74, .08);
}

.recherche span {
    color: #718276;
    font-size: 21px;
}

.recherche input {
    width: 100%;
    border: none;
    outline: none;
    background: transparent;
    color: #263b2c;
    font-size: 13px;
}

.filtre {
    min-height: 43px;
    padding: 10px 13px;
    border: 1px solid #dce6de;
    border-radius: 8px;
    outline: none;
    background: white;
    color: #405a47;
    font-size: 12px;
}

/* TABLEAU */

.tableau-responsive {
    width: 100%;
    overflow-x: auto;
}

table {
    width: 100%;
    min-width: 1050px;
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
    padding: 14px 12px;
    border-top: 1px solid #edf1ed;
    color: #526357;
    font-size: 12px;
}

tbody tr:hover {
    background: #f8fbf8;
}

.code-produit {
    color: #176b3a;
}

.description {
    display: block;
    max-width: 180px;
    margin-top: 5px;
    color: #89968c;
    overflow: hidden;
    text-overflow: ellipsis;
}

.badge-stock-faible,
.badge-stock-normal,
.badge-actif,
.badge-inactif {
    display: inline-block;
    padding: 6px 10px;
    border-radius: 20px;
    font-size: 11px;
    font-weight: 600;
    white-space: nowrap;
}

.badge-stock-faible {
    background: #fff1df;
    color: #a56a17;
}

.badge-stock-normal,
.badge-actif {
    background: #e4f5e9;
    color: #176b3a;
}

.badge-inactif {
    background: #edf0ed;
    color: #69766b;
}

.actions-tableau {
    display: flex;
    gap: 7px;
}

.actions-tableau button {
    display: grid;
    width: 32px;
    height: 32px;
    place-items: center;
    border: none;
    border-radius: 7px;
    cursor: pointer;
    transition: .2s;
}

.btn-modifier {
    background: #e7f0ff;
    color: #2763a5;
}

.btn-modifier:hover {
    background: #d5e5ff;
}

.btn-supprimer {
    background: #fff0f0;
    color: #bd3535;
}

.btn-supprimer:hover {
    background: #ffdddd;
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

.formulaire-produit {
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
    flex-shrink: 0;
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

.champ-complet {
    grid-column: 1 / -1;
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

.champ input[readonly] {
    background: #f0f6f1;
    color: #52715a;
}

.champ textarea {
    resize: vertical;
}

.champ small {
    color: #89968c;
    font-size: 11px;
}

/* APERÇU STOCK */

.apercu-stock {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 15px;
    padding: 18px;
    margin-top: 10px;
    border-radius: 9px;
    background: #eaf5ed;
}

.apercu-stock.faible {
    background: #fff3e3;
}

.apercu-stock div {
    display: flex;
    flex-direction: column;
    gap: 7px;
}

.apercu-stock span {
    color: #627668;
    font-size: 12px;
}

.apercu-stock strong {
    color: #176b3a;
    font-size: 15px;
}

.apercu-stock.faible strong {
    color: #a56a17;
}

/* STATUT */

.choix-actif {
    display: flex;
    align-items: center;
    gap: 13px;
    padding: 15px;
    border: 1px solid #dce7dd;
    border-radius: 8px;
    cursor: pointer;
}

.choix-actif input {
    width: 18px;
    height: 18px;
    accent-color: #23834a;
    cursor: pointer;
}

.choix-actif span {
    display: flex;
    flex-direction: column;
    gap: 5px;
}

.choix-actif strong {
    color: #405a47;
    font-size: 13px;
}

.choix-actif small {
    color: #89968c;
    font-size: 11px;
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
    background: #23834a;
    color: white;
}

.btn-enregistrer:hover {
    background: #176b3a;
}

/* RESPONSIVE */

@media (max-width: 1100px) {
    .statistiques {
        grid-template-columns: repeat(2, minmax(0, 1fr));
    }
}

@media (max-width: 750px) {
    .outils-produits {
        align-items: stretch;
        flex-direction: column;
    }

    .recherche,
    .filtre {
        width: 100%;
    }
}

@media (max-width: 650px) {
    .page-produit {
        padding: 15px;
    }

    .page-header {
        align-items: flex-start;
        flex-direction: column;
    }

    .statistiques {
        grid-template-columns: 1fr;
    }

    .grille-formulaire {
        grid-template-columns: 1fr;
        gap: 0;
    }

    .champ-complet {
        grid-column: auto;
    }

    .section-formulaire {
        padding: 16px;
    }

    .apercu-stock {
        align-items: flex-start;
        flex-direction: column;
    }

    .actions-formulaire {
        flex-direction: column-reverse;
    }

    .actions-formulaire button {
        width: 100%;
    }
}
</style>
