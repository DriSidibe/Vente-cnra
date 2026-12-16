
const API_URL = "/vente";
const COOKIE_CLE = "api_key";

// ==========================================================
// INTERFACE UTILISATEUR
// ==========================================================

export interface Utilisateur {
    idUtilisateur: number;
    nom_utilisateur: string;
    prenom: string;
    nom: string;
    courriel: string;
    est_actif: boolean;
    acces_administration: boolean;
}

// ==========================================================
// INTERFACE SESSION
// ==========================================================

export interface Session {
    user: Utilisateur;
    api_key: string;
    api_key_expiration_datetime: string;
}

// ==========================================================
// ERREUR API
// ==========================================================

export class ApiError extends Error {
    status: number;

    constructor(message: string, status: number) {
        super(message);
        this.name = "ApiError";
        this.status = status;
    }
}

// ==========================================================
// GESTION DE LA CLE API
// ==========================================================

export function lireCle(): string {
    for (const cookie of document.cookie.split("; ")) {
        const [nom, ...valeurs] = cookie.split("=");

        if (nom === COOKIE_CLE && valeurs.length) {
            return decodeURIComponent(valeurs.join("="));
        }
    }

    return "";
}

export function enregistrerCle(
    cle: string,
    expiration: string
): void {
    const expires = new Date(expiration).toUTCString();

    document.cookie =
        `${COOKIE_CLE}=${encodeURIComponent(cle)};expires=${expires};path=/;SameSite=Lax`;
}

export function supprimerCle(): void {
    document.cookie =
        `${COOKIE_CLE}=;expires=Thu, 01 Jan 1970 00:00:00 GMT;path=/;SameSite=Lax`;
}

// ==========================================================
// GESTION DE L'EXPIRATION DE SESSION
// ==========================================================

let surSessionExpiree = () => {};

export function definirSurSessionExpiree(
    action: () => void
): void {
    surSessionExpiree = action;
}

// ==========================================================
// REQUETES API
// ==========================================================

async function requete<T>(
    chemin: string,
    options: RequestInit = {}
): Promise<T> {

    const cle = lireCle();

    const headers = new Headers(options.headers);

    if (
        !(options.body instanceof FormData) &&
        options.body !== undefined
    ) {
        headers.set("Content-Type", "application/json");
    }

    if (cle) {
        headers.set("X-API-Key", cle);
    }

    let reponse: Response;

    try {
        reponse = await fetch(API_URL + chemin, {
            ...options,
            headers,
        });

    } catch {
        throw new ApiError(
            "Le serveur est injoignable.",
            0
        );
    }

    if (!reponse.ok) {

        const erreur = await reponse.json().catch(() => ({}));

        if (reponse.status === 401 && cle) {
            surSessionExpiree();
        }

        throw new ApiError(
            erreur.error ||
            erreur.detail ||
            "Erreur API : " + reponse.status,
            reponse.status
        );
    }

    if (reponse.status === 204) {
        return undefined as T;
    }

    return reponse.json();
}

// ==========================================================
// GET
// ==========================================================

export function apiGet<T>(chemin: string): Promise<T> {
    return requete<T>(chemin);
}

// ==========================================================
// POST
// ==========================================================

export function apiPost<T>(
    chemin: string,
    donnees: object = {}
): Promise<T> {

    return requete<T>(chemin, {
        method: "POST",
        body: JSON.stringify(donnees),
    });
}


// ==========================================================
// CONNEXION
// ==========================================================

export function connexion(
    nom_utilisateur: string,
    password: string
): Promise<Session> {

    return apiPost<Session>("/connexion/", {
        nom_utilisateur,
        password,
    });
}

// ==========================================================
// POST FORMULAIRE
// ==========================================================

export function apiPostForm<T>(
    chemin: string,
    donnees: FormData
): Promise<T> {

    return requete<T>(chemin, {
        method: "POST",
        body: donnees,
    });
}

// ==========================================================
// PUT
// ==========================================================

export function apiPut<T>(
    chemin: string,
    donnees: object | FormData
): Promise<T> {

    return requete<T>(chemin, {
        method: "PUT",
        body: donnees instanceof FormData
            ? donnees
            : JSON.stringify(donnees),
    });
}

// ==========================================================
// DELETE
// ==========================================================

export function apiDelete<T>(
    chemin: string
): Promise<T> {

    return requete<T>(chemin, {
        method: "DELETE",
    });
}
