
<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'

import {
    apiGet,
    apiPost,
    apiPut,
    apiDelete
} from '@/utils/scripts/api'

// ======================================================
// INTERFACES
// ======================================================

interface Utilisateur {
    idUtilisateur: number
    nom_utilisateur: string
    prenom: string
    nom: string
    courriel: string
    est_actif: boolean
    acces_administration: boolean
    is_superuser?: boolean
    roles?: string[]
}

interface Role {
    id: number
    name: string
    permissions?: number[]
}

interface Permission {
    id: number
    name: string
    codename: string
    content_type?: {
        app_label: string
        model: string
    }
}

interface FormulaireUtilisateur {
    nom_utilisateur: string
    prenom: string
    nom: string
    courriel: string
    password: string
    est_actif: boolean
    acces_administration: boolean
}

interface ReponseDroits {
    roles?: number[]
    roles_ids?: number[]
    permissions?: number[]
    permissions_ids?: number[]
}

// ======================================================
// VARIABLES
// ======================================================

const utilisateurs = ref<Utilisateur[]>([])
const rolesDisponibles = ref<Role[]>([])
const permissionsDisponibles = ref<Permission[]>([])

const recherche = ref('')
const filtreStatut = ref('TOUS')

const chargement = ref(false)
const chargementDroits = ref(false)
const enregistrement = ref(false)
const enregistrementDroits = ref(false)

const erreur = ref('')
const succes = ref('')

const afficherFormulaire = ref(false)
const afficherDroits = ref(false)

const modeModification = ref(false)
const utilisateurEnModification = ref<number | null>(null)

const utilisateurSelectionne = ref<Utilisateur | null>(null)

const rolesSelectionnes = ref<number[]>([])
const permissionsSelectionnees = ref<number[]>([])

const formulaire = ref<FormulaireUtilisateur>({
    nom_utilisateur: '',
    prenom: '',
    nom: '',
    courriel: '',
    password: '',
    est_actif: true,
    acces_administration: false
})

// ======================================================
// UTILITAIRES
// ======================================================

function extraireListe<T>(reponse: any, cle?: string): T[] {
    if (Array.isArray(reponse)) return reponse

    if (cle && Array.isArray(reponse?.[cle])) {
        return reponse[cle]
    }

    if (Array.isArray(reponse?.results)) {
        return reponse.results
    }

    if (Array.isArray(reponse?.data)) {
        return reponse.data
    }

    return []
}

function obtenirMessageErreur(error: any): string {
    if (typeof error === 'string') return error

    if (error?.message) return error.message

    if (error?.detail) return error.detail

    if (error && typeof error === 'object') {
        const premiereCle = Object.keys(error)[0]

        if (premiereCle) {
            const valeur = error[premiereCle]

            if (Array.isArray(valeur)) {
                return String(valeur[0])
            }

            return String(valeur)
        }
    }

    return 'Une erreur est survenue.'
}

function reinitialiserMessages(): void {
    erreur.value = ''
    succes.value = ''
}

function reinitialiserFormulaire(): void {
    formulaire.value = {
        nom_utilisateur: '',
        prenom: '',
        nom: '',
        courriel: '',
        password: '',
        est_actif: true,
        acces_administration: false
    }

    modeModification.value = false
    utilisateurEnModification.value = null
}

// ======================================================
// TRADUCTION DES PERMISSIONS
// ======================================================

function libellePermission(permission: Permission): string {
    const actions: Record<string, string> = {
        add: 'Ajouter',
        view: 'Consulter',
        change: 'Modifier',
        delete: 'Supprimer'
    }

    const modeles: Record<string, string> = {
        utilisateur: 'un utilisateur',
        user: 'un utilisateur',
        client: 'un client',
        categorieproduit: 'une catégorie de produit',
        produit: 'un produit',
        detailproduit: 'un tarif de produit',
        contrat: 'un contrat',
        versement: 'un versement',
        livraison: 'une livraison',
        stock: 'le stock',
        profilutilisateur: 'un profil utilisateur',
        group: 'un rôle',
        permission: 'une permission',
        logentry: 'un historique'
    }

    const parties = permission.codename.split('_')

    const action = parties[0]
    const modele = parties.slice(1).join('_')

    const actionFrancaise = actions[action]
    const modeleFrancais = modeles[modele]

    if (actionFrancaise && modeleFrancais) {
        return `${actionFrancaise} ${modeleFrancais}`
    }

    return permission.name || 'Autorisation supplémentaire'
}

function descriptionPermission(permission: Permission): string {
    const descriptions: Record<string, string> = {
        add: 'Autorise la création.',
        view: 'Autorise la consultation.',
        change: 'Autorise la modification.',
        delete: 'Autorise la suppression.'
    }

    const action = permission.codename.split('_')[0]

    return descriptions[action] || 'Autorisation complémentaire.'
}

// ======================================================
// STATISTIQUES
// ======================================================

const totalUtilisateurs = computed(() => utilisateurs.value.length)

const utilisateursActifs = computed(() =>
    utilisateurs.value.filter(u => u.est_actif).length
)

const utilisateursInactifs = computed(() =>
    utilisateurs.value.filter(u => !u.est_actif).length
)

const administrateurs = computed(() =>
    utilisateurs.value.filter(u =>
        u.acces_administration || u.is_superuser
    ).length
)

// ======================================================
// RECHERCHE ET FILTRES
// ======================================================

const utilisateursFiltres = computed(() => {
    let resultat = [...utilisateurs.value]

    const terme = recherche.value.trim().toLowerCase()

    if (terme) {
        resultat = resultat.filter(u =>
            `${u.nom_utilisateur} ${u.prenom} ${u.nom} ${u.courriel}`
                .toLowerCase()
                .includes(terme)
        )
    }

    if (filtreStatut.value === 'ACTIF') {
        resultat = resultat.filter(u => u.est_actif)
    }

    if (filtreStatut.value === 'INACTIF') {
        resultat = resultat.filter(u => !u.est_actif)
    }

    if (filtreStatut.value === 'ADMIN') {
        resultat = resultat.filter(u =>
            u.acces_administration || u.is_superuser
        )
    }

    return resultat
})

// ======================================================
// CHARGEMENT DES UTILISATEURS
// ======================================================

async function chargerUtilisateurs(): Promise<void> {
    chargement.value = true
    erreur.value = ''

    try {
        const reponse = await apiGet<any>('/users/')

        utilisateurs.value = extraireListe<Utilisateur>(
            reponse,
            'utilisateurs'
        )
    } catch (error: any) {
        erreur.value = obtenirMessageErreur(error)
    } finally {
        chargement.value = false
    }
}

// ======================================================
// CHARGEMENT DES ROLES
// ======================================================

async function chargerRoles(): Promise<void> {
    try {
        const reponse = await apiGet<any>('/roles/')

        rolesDisponibles.value = extraireListe<Role>(
            reponse,
            'roles'
        )
    } catch (error) {
        console.error('Erreur chargement des rôles :', error)
    }
}

// ======================================================
// CHARGEMENT DES PERMISSIONS
// ======================================================

async function chargerPermissions(): Promise<void> {
    try {
        const reponse = await apiGet<any>('/permissions/')

        permissionsDisponibles.value = extraireListe<Permission>(
            reponse,
            'permissions'
        )
    } catch (error) {
        console.error('Erreur chargement des permissions :', error)
    }
}

// ======================================================
// OUVRIR LE FORMULAIRE D'AJOUT
// ======================================================

function ouvrirAjout(): void {
    reinitialiserMessages()
    reinitialiserFormulaire()

    afficherFormulaire.value = true
}

// ======================================================
// OUVRIR LE FORMULAIRE DE MODIFICATION
// ======================================================

function modifierUtilisateur(utilisateur: Utilisateur): void {
    reinitialiserMessages()

    modeModification.value = true
    utilisateurEnModification.value = utilisateur.idUtilisateur

    formulaire.value = {
        nom_utilisateur: utilisateur.nom_utilisateur,
        prenom: utilisateur.prenom,
        nom: utilisateur.nom,
        courriel: utilisateur.courriel,
        password: '',
        est_actif: utilisateur.est_actif,
        acces_administration: utilisateur.acces_administration
    }

    afficherFormulaire.value = true
}

// ======================================================
// FERMER LE FORMULAIRE
// ======================================================

function fermerFormulaire(): void {
    afficherFormulaire.value = false
    reinitialiserFormulaire()
    reinitialiserMessages()
}

// ======================================================
// ENREGISTRER UN UTILISATEUR
// ======================================================

async function enregistrerUtilisateur(): Promise<void> {
    reinitialiserMessages()

    if (!formulaire.value.nom_utilisateur.trim()) {
        erreur.value = "Le nom d'utilisateur est obligatoire."
        return
    }

    if (!formulaire.value.prenom.trim()) {
        erreur.value = 'Le prénom est obligatoire.'
        return
    }

    if (!formulaire.value.nom.trim()) {
        erreur.value = 'Le nom est obligatoire.'
        return
    }

    if (!formulaire.value.courriel.trim()) {
        erreur.value = "L'adresse e-mail est obligatoire."
        return
    }

    if (!modeModification.value && !formulaire.value.password.trim()) {
        erreur.value = 'Le mot de passe est obligatoire.'
        return
    }

    enregistrement.value = true

    try {
        const donnees: any = {
            nom_utilisateur: formulaire.value.nom_utilisateur.trim(),
            prenom: formulaire.value.prenom.trim(),
            nom: formulaire.value.nom.trim(),
            courriel: formulaire.value.courriel.trim(),
            est_actif: formulaire.value.est_actif,
            acces_administration: formulaire.value.acces_administration
        }

        if (formulaire.value.password.trim()) {
            donnees.password = formulaire.value.password
        }

        if (modeModification.value && utilisateurEnModification.value) {
            await apiPut(
                `/modifier_utilisateur/${utilisateurEnModification.value}/`,
                donnees
            )

            succes.value = 'Utilisateur modifié avec succès.'
        } else {
            await apiPost('/ajouter_utilisateur/', donnees)

            succes.value = 'Utilisateur ajouté avec succès.'
        }

        fermerFormulaire()

        await chargerUtilisateurs()

    } catch (error: any) {
        erreur.value = obtenirMessageErreur(error)
    } finally {
        enregistrement.value = false
    }
}

// ======================================================
// ACTIVER / DESACTIVER UN UTILISATEUR
// ======================================================

async function changerStatut(utilisateur: Utilisateur): Promise<void> {
    reinitialiserMessages()

    const nouveauStatut = !utilisateur.est_actif

    const confirmation = window.confirm(
        nouveauStatut
            ? `Voulez-vous activer le compte de ${utilisateur.prenom} ${utilisateur.nom} ?`
            : `Voulez-vous désactiver le compte de ${utilisateur.prenom} ${utilisateur.nom} ?`
    )

    if (!confirmation) return

    try {
        await apiPut(
            `/modifier_utilisateur/${utilisateur.idUtilisateur}/`,
            {
                est_actif: nouveauStatut
            }
        )

        succes.value = nouveauStatut
            ? 'Compte activé avec succès.'
            : 'Compte désactivé avec succès.'

        await chargerUtilisateurs()

    } catch (error: any) {
        erreur.value = obtenirMessageErreur(error)
    }
}

// ======================================================
// SUPPRIMER UN UTILISATEUR
// ======================================================

async function supprimerUtilisateur(utilisateur: Utilisateur): Promise<void> {
    reinitialiserMessages()

    const confirmation = window.confirm(
        `Voulez-vous vraiment supprimer l'utilisateur ${utilisateur.nom_utilisateur} ?`
    )

    if (!confirmation) return

    try {
        await apiDelete(
            `/supprimer_utilisateur/${utilisateur.idUtilisateur}/`
        )

        succes.value = 'Utilisateur supprimé avec succès.'

        await chargerUtilisateurs()

    } catch (error: any) {
        erreur.value = obtenirMessageErreur(error)
    }
}

// ======================================================
// OUVRIR LA GESTION DES DROITS
// ======================================================

async function ouvrirGestionDroits(
    utilisateur: Utilisateur
): Promise<void> {
    reinitialiserMessages()

    utilisateurSelectionne.value = utilisateur

    rolesSelectionnes.value = []
    permissionsSelectionnees.value = []

    afficherDroits.value = true
    chargementDroits.value = true

    try {
        const reponse = await apiGet<ReponseDroits>(
            `/droits_utilisateur/${utilisateur.idUtilisateur}/`
        )

        rolesSelectionnes.value =
            reponse.roles_ids ??
            reponse.roles ??
            []

        permissionsSelectionnees.value =
            reponse.permissions_ids ??
            reponse.permissions ??
            []

    } catch (error: any) {
        erreur.value = obtenirMessageErreur(error)
    } finally {
        chargementDroits.value = false
    }
}

// ======================================================
// ENREGISTRER LES DROITS
// ======================================================

async function enregistrerDroits(): Promise<void> {
    if (!utilisateurSelectionne.value) return

    reinitialiserMessages()

    enregistrementDroits.value = true

    try {
        await apiPost(
            `/droits_utilisateur/${utilisateurSelectionne.value.idUtilisateur}/`,
            {
                roles_ids: rolesSelectionnes.value,
                permission_ids: permissionsSelectionnees.value
            }
        )

        afficherDroits.value = false

        succes.value =
            'Les rôles et permissions ont été attribués avec succès.'

        await chargerUtilisateurs()

    } catch (error: any) {
        erreur.value = obtenirMessageErreur(error)
    } finally {
        enregistrementDroits.value = false
    }
}

// ======================================================
// FERMER LA GESTION DES DROITS
// ======================================================

function fermerGestionDroits(): void {
    afficherDroits.value = false
    utilisateurSelectionne.value = null

    rolesSelectionnes.value = []
    permissionsSelectionnees.value = []
}

// ======================================================
// AFFICHER LE NOM DES ROLES
// ======================================================

function obtenirNomsRoles(ids: number[]): string[] {
    return ids
        .map(id => rolesDisponibles.value.find(role => role.id === id)?.name)
        .filter((nom): nom is string => Boolean(nom))
}

// ======================================================
// INITIALISATION
// ======================================================

onMounted(async () => {
    await Promise.all([
        chargerUtilisateurs(),
        chargerRoles(),
        chargerPermissions()
    ])
})
</script>

<template>
    <div class="page-utilisateurs">

        <div class="entete-page">
            <div>
                <h1>Gestion des utilisateurs</h1>
                <p>
                    Gérez les comptes, les rôles et les permissions
                    des utilisateurs du système CNRA.
                </p>
            </div>

            <button class="btn-ajouter" type="button" @click="ouvrirAjout">
                <span>＋</span>
                Nouvel utilisateur
            </button>
        </div>

        <div v-if="erreur" class="message message-erreur">
            {{ erreur }}
            <button type="button" @click="erreur = ''">×</button>
        </div>

        <div v-if="succes" class="message message-succes">
            {{ succes }}
            <button type="button" @click="succes = ''">×</button>
        </div>

        <div class="statistiques">

            <div class="stat-card">
                <div class="stat-icon vert">♙</div>
                <div>
                    <span>Total utilisateurs</span>
                    <strong>{{ totalUtilisateurs }}</strong>
                </div>
            </div>

            <div class="stat-card">
                <div class="stat-icon vert">✓</div>
                <div>
                    <span>Comptes actifs</span>
                    <strong>{{ utilisateursActifs }}</strong>
                </div>
            </div>

            <div class="stat-card">
                <div class="stat-icon orange">!</div>
                <div>
                    <span>Comptes inactifs</span>
                    <strong>{{ utilisateursInactifs }}</strong>
                </div>
            </div>

            <div class="stat-card">
                <div class="stat-icon bleu">♜</div>
                <div>
                    <span>Administrateurs</span>
                    <strong>{{ administrateurs }}</strong>
                </div>
            </div>

        </div>

        <div class="zone-filtres">

            <div class="champ-recherche">
                <span>⌕</span>
                <input
                    v-model="recherche"
                    type="text"
                    placeholder="Rechercher un utilisateur..."
                />
            </div>

            <select v-model="filtreStatut">
                <option value="TOUS">Tous les utilisateurs</option>
                <option value="ACTIF">Comptes actifs</option>
                <option value="INACTIF">Comptes inactifs</option>
                <option value="ADMIN">Administrateurs</option>
            </select>

            <button
                type="button"
                class="btn-actualiser"
                @click="chargerUtilisateurs"
            >
                ↻ Actualiser
            </button>

        </div>

        <div class="tableau-conteneur">

            <div v-if="chargement" class="chargement">
                Chargement des utilisateurs...
            </div>

            <table v-else>
                <thead>
                    <tr>
                        <th>Utilisateur</th>
                        <th>Nom d'utilisateur</th>
                        <th>Adresse e-mail</th>
                        <th>Administration</th>
                        <th>Statut</th>
                        <th>Actions</th>
                    </tr>
                </thead>

                <tbody>
                    <tr
                        v-for="utilisateur in utilisateursFiltres"
                        :key="utilisateur.idUtilisateur"
                    >
                        <td>
                            <div class="identite-utilisateur">
                                <div class="avatar">
                                    {{ (utilisateur.prenom || '?').charAt(0).toUpperCase() }}
                                </div>

                                <div>
                                    <strong>
                                        {{ utilisateur.prenom }}
                                        {{ utilisateur.nom }}
                                    </strong>
                                    <small>
                                        ID : {{ utilisateur.idUtilisateur }}
                                    </small>
                                </div>
                            </div>
                        </td>

                        <td>{{ utilisateur.nom_utilisateur }}</td>
                        <td>{{ utilisateur.courriel }}</td>

                        <td>
                            <span
                                v-if="utilisateur.is_superuser"
                                class="badge badge-super"
                            >
                                Super administrateur
                            </span>

                            <span
                                v-else-if="utilisateur.acces_administration"
                                class="badge badge-admin"
                            >
                                Administrateur
                            </span>

                            <span v-else class="badge badge-normal">
                                Utilisateur
                            </span>
                        </td>

                        <td>
                            <span
                                :class="utilisateur.est_actif
                                    ? 'badge badge-actif'
                                    : 'badge badge-inactif'"
                            >
                                {{ utilisateur.est_actif ? 'Actif' : 'Inactif' }}
                            </span>
                        </td>

                        <td>
                            <div class="actions">
                                <button
                                    type="button"
                                    class="action-droits"
                                    title="Gérer les rôles et permissions"
                                    @click="ouvrirGestionDroits(utilisateur)"
                                >
                                    Droits
                                </button>

                                <button
                                    type="button"
                                    class="action-modifier"
                                    title="Modifier"
                                    @click="modifierUtilisateur(utilisateur)"
                                >
                                    ✎
                                </button>

                                <button
                                    type="button"
                                    :class="utilisateur.est_actif
                                        ? 'action-desactiver'
                                        : 'action-activer'"
                                    :title="utilisateur.est_actif
                                        ? 'Désactiver'
                                        : 'Activer'"
                                    @click="changerStatut(utilisateur)"
                                >
                                    {{ utilisateur.est_actif ? '⏻' : '✓' }}
                                </button>

                                <button
                                    type="button"
                                    class="action-supprimer"
                                    title="Supprimer"
                                    @click="supprimerUtilisateur(utilisateur)"
                                >
                                    ×
                                </button>
                            </div>
                        </td>
                    </tr>

                    <tr v-if="utilisateursFiltres.length === 0">
                        <td colspan="6" class="aucun-resultat">
                            Aucun utilisateur trouvé.
                        </td>
                    </tr>
                </tbody>
            </table>
        </div>

        <!-- MODALE AJOUT / MODIFICATION -->

        <div
            v-if="afficherFormulaire"
            class="modal-overlay"
            @click.self="fermerFormulaire"
        >
            <div class="modal-contenu">

                <div class="modal-entete">
                    <div>
                        <h2>
                            {{ modeModification
                                ? 'Modifier un utilisateur'
                                : 'Ajouter un utilisateur'
                            }}
                        </h2>
                        <p>Renseignez les informations du compte.</p>
                    </div>

                    <button
                        type="button"
                        class="btn-fermer"
                        @click="fermerFormulaire"
                    >
                        ×
                    </button>
                </div>

                <form @submit.prevent="enregistrerUtilisateur">
                    <div class="form-grid">

                        <div class="form-group">
                            <label>Nom d'utilisateur *</label>
                            <input
                                v-model="formulaire.nom_utilisateur"
                                type="text"
                                required
                                placeholder="Ex : jean"
                            />
                        </div>

                        <div class="form-group">
                            <label>Prénom *</label>
                            <input
                                v-model="formulaire.prenom"
                                type="text"
                                required
                                placeholder="Prénom"
                            />
                        </div>

                        <div class="form-group">
                            <label>Nom *</label>
                            <input
                                v-model="formulaire.nom"
                                type="text"
                                required
                                placeholder="Nom"
                            />
                        </div>

                        <div class="form-group">
                            <label>Adresse e-mail *</label>
                            <input
                                v-model="formulaire.courriel"
                                type="email"
                                required
                                placeholder="exemple@cnra.ci"
                            />
                        </div>

                        <div class="form-group full-width">
                            <label>
                                Mot de passe
                                {{ modeModification ? '(facultatif)' : '*' }}
                            </label>

                            <input
                                v-model="formulaire.password"
                                type="password"
                                :required="!modeModification"
                                autocomplete="new-password"
                                :placeholder="modeModification
                                    ? 'Laisser vide pour conserver le mot de passe'
                                    : 'Mot de passe'"
                            />
                        </div>

                        <div class="form-group full-width">
                            <label class="case-option">
                                <input
                                    v-model="formulaire.est_actif"
                                    type="checkbox"
                                />
                                <span>Compte actif</span>
                            </label>

                            <label class="case-option">
                                <input
                                    v-model="formulaire.acces_administration"
                                    type="checkbox"
                                />
                                <span>
                                    Accès à l'administration des utilisateurs
                                    et des rôles
                                </span>
                            </label>
                        </div>

                    </div>

                    <div class="modal-pied">
                        <button
                            type="button"
                            class="btn-annuler"
                            @click="fermerFormulaire"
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
                                        : 'Créer le compte'
                            }}
                        </button>
                    </div>
                </form>
            </div>
        </div>

        <!-- MODALE GESTION DES ROLES ET PERMISSIONS -->

        <div
            v-if="afficherDroits"
            class="modal-overlay"
            @click.self="fermerGestionDroits"
        >
            <div class="modal-contenu modal-droits">

                <div class="modal-entete">
                    <div>
                        <h2>Gestion des droits</h2>

                        <p v-if="utilisateurSelectionne">
                            {{ utilisateurSelectionne.prenom }}
                            {{ utilisateurSelectionne.nom }}

                            <span class="nom-utilisateur">
                                ({{ utilisateurSelectionne.nom_utilisateur }})
                            </span>
                        </p>
                    </div>

                    <button
                        type="button"
                        class="btn-fermer"
                        @click="fermerGestionDroits"
                    >
                        ×
                    </button>
                </div>

                <div v-if="chargementDroits" class="chargement">
                    Chargement des rôles et permissions...
                </div>

                <div v-else class="contenu-droits">

                    <!-- ROLES -->

                    <section class="section-droits">
                        <div class="titre-section">
                            <div>
                                <h3>Rôles</h3>
                                <p>
                                    Sélectionnez un ou plusieurs rôles.
                                </p>
                            </div>

                            <span class="compteur">
                                {{ rolesSelectionnes.length }} sélectionné(s)
                            </span>
                        </div>

                        <div
                            v-if="rolesDisponibles.length === 0"
                            class="aucun-droit"
                        >
                            Aucun rôle disponible.
                        </div>

                        <div class="grille-droits">
                            <label
                                v-for="role in rolesDisponibles"
                                :key="role.id"
                                class="droit-item"
                            >
                                <input
                                    v-model="rolesSelectionnes"
                                    type="checkbox"
                                    :value="role.id"
                                />

                                <span class="droit-infos">
                                    <strong>{{ role.name }}</strong>
                                    <small>
                                        {{ role.permissions?.length ?? 0 }}
                                        permission(s) associée(s)
                                    </small>
                                </span>
                            </label>
                        </div>
                    </section>

                    <!-- PERMISSIONS INDIVIDUELLES -->

                    <section class="section-droits">
                        <div class="titre-section">
                            <div>
                                <h3>Permissions individuelles</h3>
                                <p>
                                    Ajoutez des autorisations indépendantes
                                    des rôles attribués.
                                </p>
                            </div>

                            <span class="compteur">
                                {{ permissionsSelectionnees.length }}
                                sélectionnée(s)
                            </span>
                        </div>

                        <div
                            v-if="permissionsDisponibles.length === 0"
                            class="aucun-droit"
                        >
                            Aucune permission disponible.
                        </div>

                        <div class="liste-permissions">
                            <label
                                v-for="permission in permissionsDisponibles"
                                :key="permission.id"
                                class="permission-item"
                            >
                                <input
                                    v-model="permissionsSelectionnees"
                                    type="checkbox"
                                    :value="permission.id"
                                />

                                <span>
                                    <strong>
                                        {{ libellePermission(permission) }}
                                    </strong>

                                    <small>
                                        {{ descriptionPermission(permission) }}
                                    </small>
                                </span>
                            </label>
                        </div>
                    </section>

                </div>

                <div class="modal-pied">
                    <button
                        type="button"
                        class="btn-annuler"
                        @click="fermerGestionDroits"
                    >
                        Annuler
                    </button>

                    <button
                        type="button"
                        class="btn-enregistrer"
                        :disabled="chargementDroits || enregistrementDroits"
                        @click="enregistrerDroits"
                    >
                        {{
                            enregistrementDroits
                                ? 'Enregistrement...'
                                : 'Enregistrer les droits'
                        }}
                    </button>
                </div>

            </div>
        </div>

    </div>
</template>

<style scoped>
/* PAGE */

.page-utilisateurs {
    width: 100%;
    padding: 20px;
    color: #26352c;
    box-sizing: border-box;
}

.entete-page {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 20px;
    margin-bottom: 25px;
}

.entete-page h1 {
    margin: 0 0 7px;
    color: #176b3a;
    font-size: 25px;
}

.entete-page p {
    margin: 0;
    color: #78847c;
    font-size: 14px;
}

button {
    font-family: inherit;
}

/* BOUTONS */

.btn-ajouter {
    background: #167c45;
    color: white;
    border: none;
    padding: 12px 17px;
    border-radius: 7px;
    cursor: pointer;
    font-weight: 600;
}

.btn-ajouter:hover {
    background: #105d33;
}

.btn-ajouter span {
    font-size: 18px;
    margin-right: 6px;
}

.btn-actualiser {
    padding: 10px 15px;
    background: white;
    border: 1px solid #dce5de;
    border-radius: 6px;
    cursor: pointer;
    color: #376b4a;
}

/* MESSAGES */

.message {
    padding: 12px 15px;
    border-radius: 6px;
    margin-bottom: 15px;
    display: flex;
    justify-content: space-between;
    align-items: center;
}

.message button {
    border: none;
    background: transparent;
    font-size: 20px;
    cursor: pointer;
}

.message-erreur {
    background: #fdeaea;
    color: #a32d2d;
    border: 1px solid #f5caca;
}

.message-succes {
    background: #e7f6eb;
    color: #176b3a;
    border: 1px solid #c5e8ce;
}

/* STATISTIQUES */

.statistiques {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 15px;
    margin-bottom: 25px;
}

.stat-card {
    background: white;
    border: 1px solid #e7eee8;
    border-radius: 9px;
    padding: 17px;
    display: flex;
    align-items: center;
    gap: 13px;
    box-shadow: 0 2px 6px rgba(0, 0, 0, 0.025);
}

.stat-icon {
    width: 42px;
    height: 42px;
    border-radius: 9px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 20px;
    font-weight: bold;
}

.stat-icon.vert {
    background: #e4f4e9;
    color: #167c45;
}

.stat-icon.orange {
    background: #fff0dc;
    color: #d58b20;
}

.stat-icon.bleu {
    background: #e7efff;
    color: #426cb9;
}

.stat-card span {
    display: block;
    font-size: 12px;
    color: #78847c;
    margin-bottom: 5px;
}

.stat-card strong {
    font-size: 23px;
    color: #26352c;
}

/* FILTRES */

.zone-filtres {
    display: flex;
    gap: 12px;
    margin-bottom: 17px;
    flex-wrap: wrap;
}

.champ-recherche {
    flex: 1;
    min-width: 220px;
    display: flex;
    align-items: center;
    gap: 9px;
    border: 1px solid #dce5de;
    background: white;
    border-radius: 6px;
    padding: 0 12px;
}

.champ-recherche span {
    color: #718078;
    font-size: 21px;
}

.champ-recherche input {
    width: 100%;
    border: none;
    outline: none;
    padding: 11px 0;
    background: transparent;
}

.zone-filtres select {
    min-width: 190px;
    border: 1px solid #dce5de;
    border-radius: 6px;
    padding: 10px;
    background: white;
    color: #37483c;
}

/* TABLEAU */

.tableau-conteneur {
    background: white;
    border: 1px solid #e7eee8;
    border-radius: 9px;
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
    text-align: left;
    color: #506157;
    font-size: 12px;
    font-weight: 700;
    padding: 15px 12px;
    white-space: nowrap;
}

td {
    padding: 13px 12px;
    border-top: 1px solid #edf1ed;
    font-size: 13px;
    color: #526158;
}

tbody tr:hover {
    background: #fafdfb;
}

.identite-utilisateur {
    display: flex;
    align-items: center;
    gap: 10px;
}

.identite-utilisateur strong {
    display: block;
    color: #293b30;
    margin-bottom: 4px;
}

.identite-utilisateur small {
    color: #929c95;
    font-size: 11px;
}

.avatar {
    width: 36px;
    height: 36px;
    border-radius: 50%;
    background: #e1f2e6;
    color: #167c45;
    display: flex;
    align-items: center;
    justify-content: center;
    font-weight: 700;
}

.badge {
    display: inline-block;
    padding: 5px 9px;
    border-radius: 20px;
    font-size: 11px;
    font-weight: 600;
    white-space: nowrap;
}

.badge-actif {
    background: #e2f5e8;
    color: #167c45;
}

.badge-inactif {
    background: #fce8e8;
    color: #b53b3b;
}

.badge-admin {
    background: #e6efff;
    color: #3e65a9;
}

.badge-super {
    background: #f0e8ff;
    color: #7040a7;
}

.badge-normal {
    background: #f0f2f0;
    color: #67736a;
}

/* ACTIONS */

.actions {
    display: flex;
    align-items: center;
    gap: 6px;
}

.actions button {
    border: none;
    border-radius: 5px;
    min-width: 30px;
    height: 30px;
    cursor: pointer;
    font-size: 13px;
}

.action-droits {
    padding: 0 9px;
    background: #e5f3e9;
    color: #167c45;
}

.action-modifier {
    background: #eaf0ff;
    color: #4165a7;
}

.action-activer {
    background: #e3f5e8;
    color: #167c45;
}

.action-desactiver {
    background: #fff1df;
    color: #bd7a20;
}

.action-supprimer {
    background: #fde8e8;
    color: #b73535;
}

.aucun-resultat {
    text-align: center;
    padding: 35px;
    color: #87938a;
}

.chargement {
    padding: 35px;
    text-align: center;
    color: #718078;
}

/* MODALES */

.modal-overlay {
    position: fixed;
    inset: 0;
    z-index: 2000;
    background: rgba(15, 30, 20, 0.55);
    display: flex;
    justify-content: center;
    align-items: center;
    padding: 20px;
}

.modal-contenu {
    background: white;
    width: 100%;
    max-width: 650px;
    max-height: 90vh;
    overflow-y: auto;
    border-radius: 10px;
    padding: 23px;
    box-shadow: 0 10px 35px rgba(0, 0, 0, 0.15);
}

.modal-droits {
    max-width: 800px;
}

.modal-entete {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 15px;
    border-bottom: 1px solid #e8eee9;
    padding-bottom: 16px;
    margin-bottom: 20px;
}

.modal-entete h2 {
    margin: 0 0 7px;
    color: #176b3a;
    font-size: 20px;
}

.modal-entete p {
    margin: 0;
    color: #78847c;
    font-size: 13px;
}

.nom-utilisateur {
    color: #167c45;
}

.btn-fermer {
    background: transparent;
    border: none;
    color: #65736a;
    font-size: 27px;
    cursor: pointer;
    line-height: 1;
}

/* FORMULAIRE */

.form-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 17px;
}

.form-group {
    display: flex;
    flex-direction: column;
    gap: 7px;
}

.full-width {
    grid-column: 1 / -1;
}

.form-group label {
    color: #405247;
    font-size: 13px;
    font-weight: 600;
}

.form-group input:not([type="checkbox"]) {
    padding: 11px;
    border: 1px solid #dce5de;
    border-radius: 6px;
    outline: none;
    width: 100%;
    box-sizing: border-box;
}

.form-group input:focus {
    border-color: #167c45;
    box-shadow: 0 0 0 2px rgba(22, 124, 69, 0.08);
}

.case-option {
    display: flex;
    align-items: center;
    gap: 9px;
    margin-bottom: 10px;
    cursor: pointer;
    font-weight: 400 !important;
}

.case-option input {
    accent-color: #167c45;
    width: 16px;
    height: 16px;
}

/* GESTION DES DROITS */

.contenu-droits {
    padding: 5px 0;
}

.section-droits {
    margin-bottom: 25px;
}

.titre-section {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    margin-bottom: 13px;
}

.titre-section h3 {
    color: #176b3a;
    font-size: 16px;
    margin: 0 0 5px;
}

.titre-section p {
    color: #87938a;
    font-size: 12px;
    margin: 0;
}

.compteur {
    background: #e8f5eb;
    color: #167c45;
    padding: 6px 9px;
    border-radius: 20px;
    font-size: 11px;
    white-space: nowrap;
}

.grille-droits {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 9px;
}

.droit-item {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 12px;
    border: 1px solid #e3ebe5;
    border-radius: 7px;
    cursor: pointer;
    transition: background 0.15s;
}

.droit-item:hover,
.permission-item:hover {
    background: #f5faf6;
}

.droit-item input,
.permission-item input {
    width: 16px;
    height: 16px;
    accent-color: #167c45;
    flex-shrink: 0;
}

.droit-infos {
    display: flex;
    flex-direction: column;
    gap: 4px;
}

.droit-infos strong {
    color: #34473a;
    font-size: 13px;
}

.droit-infos small {
    color: #8a968d;
    font-size: 11px;
}

.liste-permissions {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 7px;
    max-height: 300px;
    overflow-y: auto;
    padding: 2px;
}

.permission-item {
    display: flex;
    align-items: flex-start;
    gap: 9px;
    padding: 10px;
    border: 1px solid #e6ece7;
    border-radius: 6px;
    cursor: pointer;
}

.permission-item span {
    display: flex;
    flex-direction: column;
    gap: 4px;
}

.permission-item strong {
    font-size: 12px;
    color: #425448;
}

.permission-item small {
    font-size: 10px;
    color: #8b968e;
    overflow-wrap: anywhere;
}

.aucun-droit {
    padding: 20px;
    text-align: center;
    color: #87938a;
    background: #f7faf7;
    border-radius: 6px;
}

/* PIED DES MODALES */

.modal-pied {
    display: flex;
    justify-content: flex-end;
    gap: 10px;
    border-top: 1px solid #e8eee9;
    margin-top: 22px;
    padding-top: 17px;
}

.btn-annuler,
.btn-enregistrer {
    border: none;
    padding: 11px 16px;
    border-radius: 6px;
    cursor: pointer;
    font-weight: 600;
    font-size: 13px;
}

.btn-annuler {
    background: #edf0ed;
    color: #536057;
}

.btn-enregistrer {
    background: #167c45;
    color: white;
}

.btn-enregistrer:hover {
    background: #105d33;
}

.btn-enregistrer:disabled {
    opacity: 0.6;
    cursor: not-allowed;
}

/* RESPONSIVE */

@media (max-width: 900px) {
    .statistiques {
        grid-template-columns: repeat(2, minmax(0, 1fr));
    }
}

@media (max-width: 600px) {
    .page-utilisateurs {
        padding: 12px;
    }

    .entete-page {
        align-items: flex-start;
        flex-direction: column;
    }

    .statistiques {
        grid-template-columns: 1fr 1fr;
    }

    .stat-card {
        padding: 12px;
    }

    .stat-card strong {
        font-size: 19px;
    }

    .form-grid,
    .grille-droits,
    .liste-permissions {
        grid-template-columns: 1fr;
    }

    .modal-contenu {
        padding: 16px;
    }

    .titre-section {
        align-items: flex-start;
        flex-direction: column;
    }

    .modal-pied {
        flex-direction: column-reverse;
    }

    .modal-pied button {
        width: 100%;
    }
}
</style>
