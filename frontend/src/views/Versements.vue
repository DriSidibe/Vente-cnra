
<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { apiGet, apiPost } from '@/utils/scripts/api'
import { utilisateur } from '@/utils/scripts/auth'

interface Client {
    id: number
    codeclient: string
    nom_prenom: string
    contact?: string
    region?: string
}

interface Contrat {
    id: number
    numcontrat: string
    datecontrat: string
    client: number | Client
    montant_total: number | string
    cumul_versement: number | string
    reste_a_payer: number | string
    honore?: boolean
}

interface Personnel {
    id: number
    nom_prenom: string
    fonction?: string
    actif: boolean
}

interface Versement {
    id?: number
    numversement: string
    dateversement: string
    heureversement?: string
    montant_verse: number | string
    modepaiement: string
    numero_cheque?: string
    nom_banque?: string
    numero_ordre_versement?: string
    date_ordre_versement?: string
    lieu?: string
    piece?: string
    numero_piece?: string
    contrat: number | string | Contrat
    personnel?: number | Personnel
    statut?: string
}

type Periode =
    | 'TOUS'
    | 'AUJOURD_HUI'
    | 'SEMAINE'
    | 'MOIS'
    | 'TRIMESTRE'
    | 'SEMESTRE'
    | 'ANNEE'
    | 'DATE_PRECISE'

const contrats = ref<Contrat[]>([])
const clients = ref<Client[]>([])
const personnels = ref<Personnel[]>([])
const versements = ref<Versement[]>([])

const chargement = ref(false)
const enregistrement = ref(false)
const afficherFormulaire = ref(false)

const message = ref('')
const typeMessage = ref<'succes' | 'erreur' | 'info'>('info')

const recherche = ref('')
const periodeSelectionnee = ref<Periode>('TOUS')
const datePreciseSelectionnee = ref('')

const formulaire = ref({
    contrat: '',
    montant_verse: '',
    modepaiement: 'ESPECES',
    numero_cheque: '',
    nom_banque: '',
    numero_ordre_versement: '',
    date_ordre_versement: '',
    lieu: '',
    piece: '',
    numero_piece: '',
    personnel: '',
    observation: ''
})

const lieuxVersement = ['Divo', 'Bouaké', 'Dabou', 'La Mé']

const typesPieces = [
    'CNI',
    'Passeport',
    'Permis de conduire',
    'Carte professionnelle',
    'Autre'
]

const periodes: { valeur: Periode; libelle: string }[] = [
    { valeur: 'TOUS', libelle: 'Toutes les dates' },
    { valeur: 'AUJOURD_HUI', libelle: "Aujourd'hui" },
    { valeur: 'SEMAINE', libelle: 'Cette semaine' },
    { valeur: 'MOIS', libelle: 'Ce mois' },
    { valeur: 'TRIMESTRE', libelle: 'Ce trimestre' },
    { valeur: 'SEMESTRE', libelle: 'Ce semestre' },
    { valeur: 'ANNEE', libelle: 'Cette année' },
    { valeur: 'DATE_PRECISE', libelle: 'Date précise' }
]

function extraireListe<T>(reponse: any): T[] {
    if (Array.isArray(reponse)) return reponse
    if (Array.isArray(reponse?.results)) return reponse.results
    if (Array.isArray(reponse?.data)) return reponse.data
    if (Array.isArray(reponse?.data?.results)) return reponse.data.results
    return []
}

function nombre(valeur: number | string | undefined | null): number {
    const resultat = Number(valeur ?? 0)
    return Number.isFinite(resultat) ? resultat : 0
}

function formaterMontant(valeur: number | string | undefined): string {
    return nombre(valeur).toLocaleString('fr-FR') + ' FCFA'
}

function formaterDate(date?: string): string {
    if (!date) return '—'

    const parties = date.substring(0, 10).split('-')

    if (parties.length !== 3) return date

    return `${parties[2]}/${parties[1]}/${parties[0]}`
}

function nomUtilisateurConnecte(): string {
    const user: any = utilisateur.value

    if (!user) return 'Utilisateur non identifié'

    const nom = `${user.first_name ?? ''} ${user.last_name ?? ''}`.trim()

    return nom || user.username || 'Utilisateur connecté'
}

function obtenirClient(contrat: Contrat): Client | undefined {
    if (typeof contrat.client === 'object' && contrat.client !== null) {
        return contrat.client
    }

    return clients.value.find(
        client => client.id === Number(contrat.client)
    )
}

const contratSelectionne = computed(() => {
    return contrats.value.find(
        contrat => String(contrat.id) === formulaire.value.contrat
    )
})

const clientDuContrat = computed(() => {
    return contratSelectionne.value
        ? obtenirClient(contratSelectionne.value)
        : undefined
})

const contratHonore = computed(() => {
    if (!contratSelectionne.value) return false

    return (
        contratSelectionne.value.honore === true ||
        nombre(contratSelectionne.value.reste_a_payer) <= 0
    )
})

const montantSuperieurAuReste = computed(() => {
    if (!contratSelectionne.value || !formulaire.value.montant_verse) {
        return false
    }

    return nombre(formulaire.value.montant_verse) >
        nombre(contratSelectionne.value.reste_a_payer)
})

const resteApresVersement = computed(() => {
    if (!contratSelectionne.value) return 0

    return Math.max(
        nombre(contratSelectionne.value.reste_a_payer) -
        nombre(formulaire.value.montant_verse),
        0
    )
})

const modeCheque = computed(
    () => formulaire.value.modepaiement === 'CHEQUE'
)

const modeVirement = computed(
    () => formulaire.value.modepaiement === 'VIREMENT'
)

const nombreVersements = computed(() => versements.value.length)

const versementsValides = computed(() => {
    return versements.value.filter(
        v => (v.statut ?? 'VALIDE').toUpperCase() !== 'ANNULE'
    )
})

const totalVerse = computed(() => {
    return versementsValides.value.reduce(
        (total, v) => total + nombre(v.montant_verse),
        0
    )
})

const versementsAnnules = computed(() => {
    return versements.value.filter(
        v => (v.statut ?? '').toUpperCase() === 'ANNULE'
    ).length
})

function afficherMessage(
    texte: string,
    type: 'succes' | 'erreur' | 'info'
) {
    message.value = texte
    typeMessage.value = type

    window.setTimeout(() => {
        message.value = ''
    }, 5000)
}

async function chargerDonnees() {
    chargement.value = true

    try {
        const [
            repContrats,
            repClients,
            repPersonnels,
            repVersements
        ] = await Promise.all([
            apiGet('/contrats/'),
            apiGet('/clients/'),
            apiGet('/personnels/'),
            apiGet('/versements/')
        ])

        contrats.value = extraireListe<Contrat>(repContrats)
        clients.value = extraireListe<Client>(repClients)

        personnels.value = extraireListe<Personnel>(repPersonnels)
            .filter(p => p.actif !== false)

        versements.value = extraireListe<Versement>(repVersements)

    } catch (erreur) {
        console.error(erreur)
        afficherMessage(
            'Impossible de charger les données.',
            'erreur'
        )
    } finally {
        chargement.value = false
    }
}

function ouvrirFormulaire() {
    formulaire.value = {
        contrat: '',
        montant_verse: '',
        modepaiement: 'ESPECES',
        numero_cheque: '',
        nom_banque: '',
        numero_ordre_versement: '',
        date_ordre_versement: '',
        lieu: '',
        piece: '',
        numero_piece: '',
        personnel: '',
        observation: ''
    }

    message.value = ''
    afficherFormulaire.value = true

    // Afficher le formulaire complet dès le clic.
    setTimeout(() => {
        document.querySelector('.formulaire-conteneur')
            ?.scrollIntoView({ behavior: 'smooth', block: 'start' })
    }, 100)
}

function fermerFormulaire() {
    afficherFormulaire.value = false
}

function selectionnerContrat() {
    formulaire.value.montant_verse = ''
}

function choisirPeriode(periode: Periode) {
    periodeSelectionnee.value = periode

    if (periode !== 'DATE_PRECISE') {
        datePreciseSelectionnee.value = ''
    }
}

function correspondPeriode(dateTexte: string, periode: Periode): boolean {
    if (periode === 'TOUS') return true
    if (!dateTexte) return false

    const date = new Date(dateTexte.substring(0, 10) + 'T00:00:00')
    const aujourdHui = new Date()

    if (Number.isNaN(date.getTime())) return false

    const jour = new Date(
        aujourdHui.getFullYear(),
        aujourdHui.getMonth(),
        aujourdHui.getDate()
    )

    if (periode === 'DATE_PRECISE') {
        return datePreciseSelectionnee.value === dateTexte.substring(0, 10)
    }

    if (periode === 'AUJOURD_HUI') {
        return date.getTime() === jour.getTime()
    }

    if (periode === 'SEMAINE') {
        const debut = new Date(jour)
        const jourSemaine = debut.getDay()

        debut.setDate(
            debut.getDate() - (jourSemaine === 0 ? 6 : jourSemaine - 1)
        )

        const fin = new Date(debut)
        fin.setDate(fin.getDate() + 6)

        return date >= debut && date <= fin
    }

    if (periode === 'MOIS') {
        return date.getMonth() === jour.getMonth() &&
            date.getFullYear() === jour.getFullYear()
    }

    if (periode === 'TRIMESTRE') {
        return Math.floor(date.getMonth() / 3) ===
            Math.floor(jour.getMonth() / 3) &&
            date.getFullYear() === jour.getFullYear()
    }

    if (periode === 'SEMESTRE') {
        return Math.floor(date.getMonth() / 6) ===
            Math.floor(jour.getMonth() / 6) &&
            date.getFullYear() === jour.getFullYear()
    }

    if (periode === 'ANNEE') {
        return date.getFullYear() === jour.getFullYear()
    }

    return true
}

function reinitialiserCalendrier() {
    periodeSelectionnee.value = 'TOUS'
    datePreciseSelectionnee.value = ''
}

function libellePeriode(): string {
    if (periodeSelectionnee.value === 'DATE_PRECISE') {
        return datePreciseSelectionnee.value
            ? formaterDate(datePreciseSelectionnee.value)
            : 'Choisir une date'
    }

    return periodes.find(
        p => p.valeur === periodeSelectionnee.value
    )?.libelle ?? 'Toutes les dates'
}

const versementsFiltres = computed(() => {
    const terme = recherche.value.toLowerCase().trim()

    return versements.value
        .filter(v => {
            const contratId = typeof v.contrat === 'object'
                ? v.contrat.id
                : Number(v.contrat)

            const contrat = contrats.value.find(c => c.id === contratId)
            const client = contrat ? obtenirClient(contrat) : undefined

            const texte = [
                v.numversement,
                contrat?.numcontrat,
                client?.codeclient,
                client?.nom_prenom,
                v.modepaiement,
                v.lieu,
                v.statut
            ].join(' ').toLowerCase()

            return !terme || texte.includes(terme)
        })
        .filter(v => correspondPeriode(
            v.dateversement,
            periodeSelectionnee.value
        ))
        .sort((a, b) => {
            return `${b.dateversement}${b.heureversement ?? ''}`.localeCompare(
                `${a.dateversement}${a.heureversement ?? ''}`
            )
        })
})

function validerFormulaire(): boolean {
    if (!formulaire.value.contrat) {
        afficherMessage('Sélectionne un numéro de contrat.', 'erreur')
        return false
    }

    if (contratHonore.value) {
        afficherMessage(
            'Ce contrat est honoré. Il ne peut plus recevoir de versement.',
            'info'
        )
        return false
    }

    if (nombre(formulaire.value.montant_verse) <= 0) {
        afficherMessage('Saisis un montant supérieur à zéro.', 'erreur')
        return false
    }

    if (montantSuperieurAuReste.value) {
        afficherMessage(
            'Le montant dépasse le reste à payer.',
            'erreur'
        )
        return false
    }

    if (modeCheque.value &&
        (!formulaire.value.numero_cheque.trim() ||
         !formulaire.value.nom_banque.trim())) {
        afficherMessage(
            'Renseigne le numéro du chèque et la banque.',
            'erreur'
        )
        return false
    }

    if (modeVirement.value &&
        (!formulaire.value.numero_ordre_versement.trim() ||
         !formulaire.value.nom_banque.trim() ||
         !formulaire.value.date_ordre_versement)) {
        afficherMessage(
            "Renseigne le numéro d'ordre, la banque et la date d'ordre.",
            'erreur'
        )
        return false
    }

    if (!formulaire.value.lieu) {
        afficherMessage('Choisis le lieu de versement.', 'erreur')
        return false
    }

    if (!formulaire.value.piece ||
        !formulaire.value.numero_piece.trim()) {
        afficherMessage(
            'Renseigne la pièce et son numéro.',
            'erreur'
        )
        return false
    }

    if (!formulaire.value.personnel) {
        afficherMessage('Sélectionne le CSAF.', 'erreur')
        return false
    }

    return true
}

async function faireVersement() {
    if (!validerFormulaire()) return

    enregistrement.value = true

    try {
        const donnees: Record<string, any> = {
            contrat: Number(formulaire.value.contrat),
            montant_verse: Number(formulaire.value.montant_verse),
            modepaiement: formulaire.value.modepaiement,
            lieu: formulaire.value.lieu,
            piece: formulaire.value.piece,
            numero_piece: formulaire.value.numero_piece.trim(),
            personnel: Number(formulaire.value.personnel),
            observation: formulaire.value.observation.trim()
        }

        if (modeCheque.value) {
            donnees.numero_cheque = formulaire.value.numero_cheque.trim()
            donnees.nom_banque = formulaire.value.nom_banque.trim()
        }

        if (modeVirement.value) {
            donnees.numero_ordre_versement =
                formulaire.value.numero_ordre_versement.trim()
            donnees.nom_banque = formulaire.value.nom_banque.trim()
            donnees.date_ordre_versement =
                formulaire.value.date_ordre_versement
        }

        // Django génère le numéro, la date et l'heure.
        const reponse: any = await apiPost('/versements/', donnees)
        const resultat = reponse?.data ?? reponse

        afficherMessage(
            `Versement ${resultat?.numversement ?? ''} enregistré avec succès.`,
            'succes'
        )

        fermerFormulaire()
        await chargerDonnees()

    } catch (erreur: any) {
        console.error(erreur)

        const detail =
            erreur?.response?.data?.detail ||
            erreur?.response?.data?.montant_verse?.[0] ||
            erreur?.response?.data?.non_field_errors?.[0]

        afficherMessage(
            detail || "Erreur lors de l'enregistrement du versement.",
            'erreur'
        )
    } finally {
        enregistrement.value = false
    }
}

function nomPersonnel(versement: Versement): string {
    const id = typeof versement.personnel === 'object'
        ? versement.personnel?.id
        : Number(versement.personnel)

    return personnels.value.find(p => p.id === id)?.nom_prenom ??
        (typeof versement.personnel === 'object'
            ? versement.personnel?.nom_prenom
            : undefined) ?? '—'
}

function nomClientVersement(versement: Versement): string {
    const id = typeof versement.contrat === 'object'
        ? versement.contrat.id
        : Number(versement.contrat)

    const contrat = contrats.value.find(c => c.id === id)

    return contrat ? obtenirClient(contrat)?.nom_prenom ?? '—' : '—'
}

function numeroContratVersement(versement: Versement): string {
    if (typeof versement.contrat === 'object') {
        return versement.contrat.numcontrat
    }

    return contrats.value.find(
        c => c.id === Number(versement.contrat)
    )?.numcontrat ?? String(versement.contrat)
}

onMounted(chargerDonnees)
</script>

<template>
    <main class="page-versement">

        <header class="entete-page">
            <div>
                <span class="surtitre">GESTION FINANCIÈRE</span>
                <h1>Gestion des versements</h1>
                <p>Enregistrement et suivi des paiements des contrats CNRA.</p>
            </div>

            <button class="btn-principal" @click="ouvrirFormulaire">
                ＋ Faire un versement
            </button>
        </header>

        <div
            v-if="message"
            class="notification"
            :class="`notification-${typeMessage}`"
        >
            {{ message }}
            <button @click="message = ''">×</button>
        </div>

        <!-- STATISTIQUES -->
        <section class="statistiques">
            <article class="stat-card">
                <span class="stat-icon vert">▤</span>
                <div>
                    <small>Nombre de versements</small>
                    <strong>{{ nombreVersements }}</strong>
                </div>
            </article>

            <article class="stat-card">
                <span class="stat-icon bleu">₣</span>
                <div>
                    <small>Montant total encaissé</small>
                    <strong>{{ formaterMontant(totalVerse) }}</strong>
                </div>
            </article>

            <article class="stat-card">
                <span class="stat-icon orange">!</span>
                <div>
                    <small>Versements annulés</small>
                    <strong>{{ versementsAnnules }}</strong>
                </div>
            </article>
        </section>

        <!-- FORMULAIRE COMPLET -->
        <section v-if="afficherFormulaire" class="formulaire-conteneur">

            <div class="formulaire-entete">
                <div>
                    <span class="surtitre">NOUVELLE OPÉRATION</span>
                    <h2>Enregistrer un versement</h2>
                </div>

                <button class="btn-fermer" @click="fermerFormulaire">
                    ×
                </button>
            </div>

            <form @submit.prevent="faireVersement">

                <!-- PARTIE 1 -->
                <section class="section-formulaire">
                    <h3><span>01</span> Informations du versement</h3>

                    <div class="grille-champs">
                        <div class="champ">
                            <label>Numéro de versement</label>
                            <input
                                value="Généré automatiquement après l'enregistrement"
                                disabled
                            >
                        </div>

                        <div class="champ">
                            <label>Date et heure</label>
                            <input
                                value="Automatiques à l'enregistrement"
                                disabled
                            >
                        </div>

                        <div class="champ champ-large">
                            <label>Numéro du contrat <b>*</b></label>
                            <select
                                v-model="formulaire.contrat"
                                required
                                @change="selectionnerContrat"
                            >
                                <option value="">Sélectionner un contrat</option>
                                <option
                                    v-for="contrat in contrats"
                                    :key="contrat.id"
                                    :value="String(contrat.id)"
                                >
                                    {{ contrat.numcontrat }}
                                </option>
                            </select>
                        </div>
                    </div>
                </section>

                <!-- INFORMATIONS DU CONTRAT -->
                <section v-if="contratSelectionne" class="bloc-contrat">
                    <div class="bloc-contrat-entete">
                        <div>
                            <span class="surtitre">FICHE DU CONTRAT</span>
                            <h3>{{ contratSelectionne.numcontrat }}</h3>
                        </div>

                        <span
                            class="statut-contrat"
                            :class="contratHonore ? 'honore' : 'en-cours'"
                        >
                            {{ contratHonore ? 'Contrat honoré' : 'Contrat en cours' }}
                        </span>
                    </div>

                    <div class="grille-infos">
                        <div>
                            <small>Code client</small>
                            <strong>{{ clientDuContrat?.codeclient ?? '—' }}</strong>
                        </div>

                        <div>
                            <small>Nom du client</small>
                            <strong>{{ clientDuContrat?.nom_prenom ?? '—' }}</strong>
                        </div>

                        <div>
                            <small>Date d'émission</small>
                            <strong>{{ formaterDate(contratSelectionne.datecontrat) }}</strong>
                        </div>

                        <div>
                            <small>Montant total</small>
                            <strong>{{ formaterMontant(contratSelectionne.montant_total) }}</strong>
                        </div>

                        <div>
                            <small>Cumul versement</small>
                            <strong>{{ formaterMontant(contratSelectionne.cumul_versement) }}</strong>
                        </div>

                        <div>
                            <small>Reste à payer</small>
                            <strong class="reste">
                                {{ formaterMontant(contratSelectionne.reste_a_payer) }}
                            </strong>
                        </div>
                    </div>

                    <div v-if="contratHonore" class="message-honore">
                        <strong>✓ Contrat honoré !</strong>
                        <p>Ce contrat a été entièrement réglé. Aucun autre versement ne peut être effectué.</p>
                    </div>
                </section>

                <!-- PARTIE 2 : TOUJOURS VISIBLE -->
                <section class="section-formulaire">
                    <h3><span>02</span> Informations du paiement</h3>

                    <div class="grille-champs">
                        <div class="champ">
                            <label>Montant à payer (FCFA) <b>*</b></label>
                            <input
                                v-model="formulaire.montant_verse"
                                type="number"
                                min="1"
                                step="1"
                                placeholder="Ex : 250000"
                                required
                            >

                            <small v-if="montantSuperieurAuReste" class="erreur-texte">
                                Le montant dépasse le reste à payer.
                            </small>

                            <small v-else-if="!contratSelectionne">
                                Sélectionne un contrat pour vérifier le montant disponible.
                            </small>
                        </div>

                        <div class="champ">
                            <label>Mode de paiement <b>*</b></label>
                            <select v-model="formulaire.modepaiement" required>
                                <option value="ESPECES">Espèces</option>
                                <option value="CHEQUE">Chèque</option>
                                <option value="VIREMENT">Virement bancaire</option>
                                <option value="MOBILE_MONEY">Mobile Money</option>
                            </select>
                        </div>

                        <template v-if="modeCheque">
                            <div class="champ">
                                <label>Numéro du chèque <b>*</b></label>
                                <input
                                    v-model="formulaire.numero_cheque"
                                    placeholder="Numéro du chèque"
                                    required
                                >
                            </div>

                            <div class="champ">
                                <label>Nom de la banque <b>*</b></label>
                                <input
                                    v-model="formulaire.nom_banque"
                                    placeholder="Nom de la banque"
                                    required
                                >
                            </div>
                        </template>

                        <template v-if="modeVirement">
                            <div class="champ">
                                <label>Numéro d'ordre de versement <b>*</b></label>
                                <input
                                    v-model="formulaire.numero_ordre_versement"
                                    placeholder="Numéro d'ordre"
                                    required
                                >
                            </div>

                            <div class="champ">
                                <label>Nom de la banque <b>*</b></label>
                                <input
                                    v-model="formulaire.nom_banque"
                                    placeholder="Nom de la banque"
                                    required
                                >
                            </div>

                            <div class="champ">
                                <label>Date d'ordre de versement <b>*</b></label>
                                <input
                                    v-model="formulaire.date_ordre_versement"
                                    type="date"
                                    required
                                >
                            </div>
                        </template>

                        <div class="champ">
                            <label>Lieu de versement <b>*</b></label>
                            <select v-model="formulaire.lieu" required>
                                <option value="">Choisir le lieu</option>
                                <option
                                    v-for="lieu in lieuxVersement"
                                    :key="lieu"
                                    :value="lieu"
                                >
                                    {{ lieu }}
                                </option>
                            </select>
                        </div>

                        <div class="champ">
                            <label>Pièce justificative <b>*</b></label>
                            <select v-model="formulaire.piece" required>
                                <option value="">Choisir une pièce</option>
                                <option
                                    v-for="piece in typesPieces"
                                    :key="piece"
                                    :value="piece"
                                >
                                    {{ piece }}
                                </option>
                            </select>
                        </div>

                        <div class="champ">
                            <label>Numéro de pièce <b>*</b></label>
                            <input
                                v-model="formulaire.numero_piece"
                                placeholder="Numéro de la pièce"
                                required
                            >
                        </div>
                    </div>

                    <div
                        v-if="contratSelectionne && formulaire.montant_verse && !montantSuperieurAuReste"
                        class="apercu-paiement"
                    >
                        <span>Reste après ce versement</span>
                        <strong>{{ formaterMontant(resteApresVersement) }}</strong>
                    </div>
                </section>

                <!-- PARTIE 3 : TOUJOURS VISIBLE -->
                <section class="section-formulaire">
                    <h3><span>03</span> Responsables de l'opération</h3>

                    <div class="grille-champs">
                        <div class="champ">
                            <label>Caissier</label>
                            <input :value="nomUtilisateurConnecte()" disabled>
                            <small>Utilisateur actuellement connecté.</small>
                        </div>

                        <div class="champ">
                            <label>CSAF <b>*</b></label>
                            <select v-model="formulaire.personnel" required>
                                <option value="">Sélectionner un personnel</option>
                                <option
                                    v-for="personnel in personnels"
                                    :key="personnel.id"
                                    :value="String(personnel.id)"
                                >
                                    {{ personnel.nom_prenom }}
                                    {{ personnel.fonction ? ' — ' + personnel.fonction : '' }}
                                </option>
                            </select>
                        </div>

                        <div class="champ champ-large">
                            <label>Observation</label>
                            <textarea
                                v-model="formulaire.observation"
                                rows="3"
                                placeholder="Observation éventuelle..."
                            ></textarea>
                        </div>
                    </div>
                </section>

                <!-- BOUTONS TOUJOURS VISIBLES -->
                <div class="actions-formulaire">
                    <button
                        type="button"
                        class="btn-secondaire"
                        @click="fermerFormulaire"
                    >
                        Fermer
                    </button>

                    <button
                        type="submit"
                        class="btn-principal"
                        :disabled="
                            enregistrement ||
                            !contratSelectionne ||
                            contratHonore ||
                            montantSuperieurAuReste
                        "
                    >
                        {{ enregistrement ? 'Enregistrement...' : '✓ Enregistrer le versement' }}
                    </button>
                </div>

                <p v-if="!contratSelectionne" class="aide-formulaire">
                    Sélectionne un contrat pour pouvoir enregistrer le versement.
                </p>
            </form>
        </section>

        <!-- LISTE DES VERSEMENTS -->
        <section class="liste-conteneur">
            <div class="liste-entete">
                <div>
                    <span class="surtitre">HISTORIQUE</span>
                    <h2>Liste des versements</h2>
                    <p>Consulte les opérations enregistrées.</p>
                </div>

                <button
                    class="btn-actualiser"
                    @click="chargerDonnees"
                    :disabled="chargement"
                >
                    ↻ Actualiser
                </button>
            </div>

            <div class="filtres">
                <input
                    v-model="recherche"
                    class="recherche"
                    placeholder="Rechercher un versement, contrat ou client..."
                >

                <div class="filtre-date">
                    <select
                        :value="periodeSelectionnee"
                        @change="choisirPeriode(($event.target as HTMLSelectElement).value as Periode)"
                    >
                        <option
                            v-for="periode in periodes"
                            :key="periode.valeur"
                            :value="periode.valeur"
                        >
                            {{ periode.libelle }}
                        </option>
                    </select>

                    <input
                        v-if="periodeSelectionnee === 'DATE_PRECISE'"
                        v-model="datePreciseSelectionnee"
                        type="date"
                    >

                    <button
                        v-if="periodeSelectionnee !== 'TOUS'"
                        class="btn-reset"
                        @click="reinitialiserCalendrier"
                    >
                        ×
                    </button>
                </div>
            </div>

            <div class="periode-active">
                Période : <strong>{{ libellePeriode() }}</strong>
                <span>{{ versementsFiltres.length }} résultat(s)</span>
            </div>

            <div v-if="chargement" class="etat-vide">
                Chargement des versements...
            </div>

            <div v-else-if="versementsFiltres.length === 0" class="etat-vide">
                <strong>Aucun versement trouvé</strong>
                <p>Les versements apparaîtront ici après leur enregistrement.</p>
            </div>

            <div v-else class="table-responsive">
                <table>
                    <thead>
                        <tr>
                            <th>N° VERSEMENT</th>
                            <th>DATE / HEURE</th>
                            <th>CONTRAT</th>
                            <th>CLIENT</th>
                            <th>MONTANT</th>
                            <th>MODE</th>
                            <th>LIEU</th>
                            <th>CSAF</th>
                            <th>STATUT</th>
                        </tr>
                    </thead>

                    <tbody>
                        <tr
                            v-for="v in versementsFiltres"
                            :key="v.numversement"
                        >
                            <td><strong class="numero">{{ v.numversement }}</strong></td>
                            <td>
                                {{ formaterDate(v.dateversement) }}
                                <small>{{ v.heureversement || '—' }}</small>
                            </td>
                            <td>{{ numeroContratVersement(v) }}</td>
                            <td>{{ nomClientVersement(v) }}</td>
                            <td class="montant">{{ formaterMontant(v.montant_verse) }}</td>
                            <td>{{ v.modepaiement }}</td>
                            <td>{{ v.lieu || '—' }}</td>
                            <td>{{ nomPersonnel(v) }}</td>
                            <td>
                                <span
                                    class="badge-statut"
                                    :class="(v.statut ?? 'VALIDE').toUpperCase() === 'ANNULE'
                                        ? 'annule'
                                        : 'valide'"
                                >
                                    {{ (v.statut ?? 'VALIDE').toUpperCase() === 'ANNULE'
                                        ? 'Annulé'
                                        : 'Validé' }}
                                </span>
                            </td>
                        </tr>
                    </tbody>
                </table>
            </div>
        </section>
    </main>
</template>

<style scoped>
* {
    box-sizing: border-box;
}

.page-versement {
    width: 100%;
    min-height: 100%;
    padding: 24px;
    background: #f5f8f5;
    color: #24352b;
}

.entete-page,
.formulaire-entete,
.liste-entete {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 18px;
}

.entete-page {
    margin-bottom: 25px;
}

.surtitre {
    display: block;
    color: #25834b;
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 1.2px;
    margin-bottom: 7px;
}

h1, h2, h3, p {
    margin-top: 0;
}

.entete-page h1 {
    font-size: 27px;
    margin-bottom: 6px;
    color: #183c28;
}

.entete-page p,
.liste-entete p {
    color: #78877d;
    font-size: 13px;
    margin-bottom: 0;
}

.btn-principal {
    border: 0;
    border-radius: 9px;
    padding: 12px 18px;
    color: white;
    background: #21864a;
    font-size: 13px;
    font-weight: 700;
    cursor: pointer;
    transition: .2s;
}

.btn-principal:hover {
    background: #176d3a;
}

.btn-principal:disabled {
    opacity: .5;
    cursor: not-allowed;
}

.statistiques {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 16px;
    margin-bottom: 24px;
}

.stat-card {
    display: flex;
    align-items: center;
    gap: 14px;
    background: white;
    padding: 20px;
    border: 1px solid #e6eee7;
    border-radius: 13px;
}

.stat-icon {
    width: 43px;
    height: 43px;
    display: grid;
    place-items: center;
    border-radius: 12px;
    font-size: 20px;
    font-weight: 800;
}

.vert { background: #e5f5e9; color: #23824a; }
.bleu { background: #e9f2ff; color: #3272bd; }
.orange { background: #fff3e2; color: #c27a20; }

.stat-card small {
    display: block;
    color: #7b8980;
    margin-bottom: 7px;
    font-size: 12px;
}

.stat-card strong {
    font-size: 19px;
    color: #1d3f2b;
}

.formulaire-conteneur,
.liste-conteneur {
    background: white;
    border: 1px solid #e5ece6;
    border-radius: 14px;
    padding: 23px;
    margin-bottom: 24px;
    box-shadow: 0 3px 15px #193d2708;
}

.formulaire-conteneur {
    animation: apparition .3s ease;
}

@keyframes apparition {
    from { opacity: 0; transform: translateY(12px); }
    to { opacity: 1; transform: translateY(0); }
}

.formulaire-entete {
    padding-bottom: 18px;
    border-bottom: 1px solid #edf1ed;
    margin-bottom: 22px;
}

.formulaire-entete h2,
.liste-entete h2 {
    color: #1b402b;
    font-size: 20px;
    margin-bottom: 0;
}

.btn-fermer {
    border: 0;
    background: #f0f4f0;
    color: #52645a;
    width: 35px;
    height: 35px;
    border-radius: 9px;
    font-size: 23px;
    cursor: pointer;
}

.section-formulaire {
    margin: 24px 0;
}

.section-formulaire h3 {
    display: flex;
    align-items: center;
    gap: 10px;
    color: #244832;
    font-size: 15px;
    margin-bottom: 17px;
}

.section-formulaire h3 span {
    width: 27px;
    height: 27px;
    display: grid;
    place-items: center;
    border-radius: 8px;
    color: #23834a;
    background: #e7f5ea;
    font-size: 12px;
}

.grille-champs {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 17px;
}

.champ {
    display: flex;
    flex-direction: column;
    gap: 7px;
    min-width: 0;
}

.champ-large {
    grid-column: 1 / -1;
}

.champ label {
    color: #405348;
    font-size: 12px;
    font-weight: 700;
}

.champ label b {
    color: #d94b4b;
}

.champ input,
.champ select,
.champ textarea,
.filtre-date select,
.filtre-date input,
.recherche {
    width: 100%;
    min-width: 0;
    border: 1px solid #dce6dd;
    border-radius: 8px;
    padding: 11px 12px;
    color: #304638;
    background: white;
    outline: none;
    font: inherit;
    font-size: 13px;
}

.champ input:focus,
.champ select:focus,
.champ textarea:focus {
    border-color: #31945a;
    box-shadow: 0 0 0 3px #31945a18;
}

.champ input:disabled {
    background: #f3f6f3;
    color: #7d8980;
}

.champ small {
    color: #8a968d;
    font-size: 11px;
}

.erreur-texte {
    color: #c83e3e !important;
}

.bloc-contrat {
    border: 1px solid #dcecdf;
    border-radius: 12px;
    padding: 19px;
    background: #f9fcf9;
    margin: 20px 0;
}

.bloc-contrat-entete {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    margin-bottom: 18px;
}

.bloc-contrat-entete h3 {
    color: #1d6338;
    margin-bottom: 0;
    font-size: 18px;
}

.statut-contrat,
.badge-statut {
    padding: 6px 10px;
    border-radius: 20px;
    font-size: 11px;
    font-weight: 700;
}

.honore, .valide {
    color: #197342;
    background: #e4f6e9;
}

.en-cours {
    color: #94621d;
    background: #fff3dc;
}

.grille-infos {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 17px;
}

.grille-infos small {
    display: block;
    color: #7b8980;
    font-size: 11px;
    margin-bottom: 6px;
}

.grille-infos strong {
    color: #294a34;
    font-size: 14px;
    overflow-wrap: anywhere;
}

.grille-infos .reste {
    color: #21864a;
}

.message-honore {
    margin-top: 18px;
    padding: 14px;
    border-radius: 9px;
    background: #e7f7ec;
    border: 1px solid #b9e4c5;
    color: #176d3a;
}

.message-honore strong {
    font-size: 13px;
}

.message-honore p {
    font-size: 12px;
    margin: 5px 0 0;
}

.apercu-paiement {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    padding: 14px 16px;
    border-radius: 9px;
    background: #edf8ef;
    color: #356445;
    margin-top: 17px;
    font-size: 13px;
}

.apercu-paiement strong {
    color: #1b7a40;
    font-size: 16px;
}

.actions-formulaire {
    display: flex;
    justify-content: flex-end;
    gap: 10px;
    padding-top: 18px;
    border-top: 1px solid #edf1ed;
}

.btn-secondaire,
.btn-actualiser {
    padding: 11px 16px;
    border: 1px solid #dce6dd;
    border-radius: 8px;
    background: white;
    color: #53665a;
    font-weight: 600;
    font-size: 12px;
    cursor: pointer;
}

.aide-formulaire {
    margin: 12px 0 0;
    text-align: right;
    font-size: 11px;
    color: #8b968e;
}

.liste-entete {
    margin-bottom: 20px;
}

.filtres {
    display: flex;
    align-items: center;
    gap: 12px;
    margin-bottom: 14px;
}

.recherche {
    flex: 1;
}

.filtre-date {
    display: flex;
    gap: 7px;
    align-items: center;
}

.filtre-date select {
    min-width: 155px;
}

.filtre-date input {
    max-width: 160px;
}

.btn-reset {
    width: 32px;
    height: 32px;
    border: 0;
    border-radius: 7px;
    background: #f1f5f1;
    color: #65756a;
    font-size: 20px;
    cursor: pointer;
}

.periode-active {
    display: flex;
    justify-content: space-between;
    gap: 10px;
    color: #859087;
    font-size: 11px;
    margin: 12px 0;
}

.periode-active strong {
    color: #31804b;
}

.table-responsive {
    width: 100%;
    overflow-x: auto;
}

table {
    width: 100%;
    border-collapse: collapse;
    white-space: nowrap;
}

thead {
    background: #f3f8f4;
}

th {
    padding: 13px 12px;
    color: #65766a;
    font-size: 10px;
    text-align: left;
}

td {
    padding: 14px 12px;
    border-bottom: 1px solid #edf1ed;
    font-size: 12px;
    color: #506157;
}

td small {
    display: block;
    color: #8b978e;
    margin-top: 4px;
}

.numero {
    color: #21834a;
}

.montant {
    color: #1b7040;
    font-weight: 800;
}

.annule {
    color: #b13c3c;
    background: #ffeded;
}

.etat-vide {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    min-height: 170px;
    gap: 8px;
    color: #819087;
    font-size: 13px;
}

.etat-vide strong {
    color: #43584a;
}

.notification {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    padding: 13px 16px;
    border-radius: 9px;
    margin-bottom: 18px;
    font-size: 13px;
}

.notification button {
    border: 0;
    background: transparent;
    font-size: 20px;
    cursor: pointer;
}

.notification-succes {
    color: #176d3a;
    background: #e7f7ec;
}

.notification-erreur {
    color: #a52d2d;
    background: #fff0f0;
}

.notification-info {
    color: #315e91;
    background: #edf5ff;
}

@media (max-width: 900px) {
    .statistiques {
        grid-template-columns: repeat(2, minmax(0, 1fr));
    }

    .stat-card:last-child {
        grid-column: 1 / -1;
    }

    .filtres {
        align-items: stretch;
        flex-direction: column;
    }
}

@media (max-width: 600px) {
    .page-versement {
        padding: 13px;
    }

    .entete-page,
    .liste-entete {
        align-items: flex-start;
        flex-direction: column;
    }

    .entete-page .btn-principal,
    .liste-entete .btn-actualiser {
        width: 100%;
    }

    .statistiques,
    .grille-champs,
    .grille-infos {
        grid-template-columns: 1fr;
    }

    .stat-card:last-child,
    .champ-large {
        grid-column: auto;
    }

    .formulaire-conteneur,
    .liste-conteneur {
        padding: 15px;
    }

    .bloc-contrat-entete {
        align-items: flex-start;
        flex-direction: column;
    }

    .actions-formulaire {
        flex-direction: column-reverse;
    }

    .actions-formulaire button {
        width: 100%;
    }

    .filtre-date {
        display: grid;
        grid-template-columns: 1fr;
    }

    .filtre-date select,
    .filtre-date input {
        width: 100%;
        max-width: none;
    }

    .periode-active {
        flex-direction: column;
    }
}
</style>
