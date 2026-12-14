
import { ref } from 'vue'

import {
    apiGet,
    apiPost,
    ApiError,
    enregistrerCle,
    lireCle,
    supprimerCle,
    type Session,
    type Utilisateur
} from './api'

// ==========================================================
// UTILISATEUR CONNECTE
// ==========================================================

export const utilisateur = ref<Utilisateur | null>(null)

// ==========================================================
// OUVRIR UNE SESSION
// ==========================================================

function ouvrirSession(session: Session): void {
    enregistrerCle(
        session.api_key,
        session.api_key_expiration_datetime
    )

    utilisateur.value = session.user
}

// ==========================================================
// FERMER UNE SESSION
// ==========================================================

export function fermerSession(): void {
    supprimerCle()
    utilisateur.value = null
}

// ==========================================================
// CONNEXION
// ==========================================================

export async function connecter(
    donnees: {
        nom_utilisateur: string
        password: string
    }
): Promise<void> {

    const session = await apiPost<Session>(
        '/connexion/',
        {
            nom_utilisateur: donnees.nom_utilisateur,
            password: donnees.password
        }
    )

    ouvrirSession(session)
}

// ==========================================================
// INSCRIPTION
// ==========================================================

export async function inscrire(
    donnees: {
        nom_utilisateur: string
        prenom: string
        nom: string
        courriel?: string
        password: string
    }
): Promise<void> {

    const session = await apiPost<Session>(
        '/inscription/',
        {
            nom_utilisateur: donnees.nom_utilisateur,
            prenom: donnees.prenom,
            nom: donnees.nom,
            courriel: donnees.courriel ?? '',
            password: donnees.password
        }
    )

    ouvrirSession(session)
}

// ==========================================================
// DECONNEXION
// ==========================================================

export async function deconnecter(): Promise<void> {

    try {
        await apiPost('/deconnexion/')
    } finally {
        fermerSession()
    }
}

// ==========================================================
// VERIFICATION DE SESSION
// ==========================================================

export async function verifierSession(): Promise<boolean> {

    const cle = lireCle()

    if (!cle) {
        utilisateur.value = null
        return false
    }

    if (!utilisateur.value) {

        try {
            utilisateur.value = await apiGet<Utilisateur>('/moi/')

        } catch (erreur) {

            if (
                erreur instanceof ApiError &&
                erreur.status === 401
            ) {
                fermerSession()
            }

            return false
        }
    }

    return true
}
