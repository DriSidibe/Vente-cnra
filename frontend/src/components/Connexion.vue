
<script setup lang="ts">
import { onBeforeUnmount, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { connecter } from '@/utils/scripts/auth'

const route = useRoute()
const router = useRouter()

// ==========================================================
// ETATS
// ==========================================================

const enCours = ref(false)
const erreur = ref('')

let minuteur: ReturnType<typeof setTimeout> | undefined

const credentials = ref({
    nom_utilisateur: '',
    password: ''
})

// ==========================================================
// NOTIFICATIONS
// ==========================================================

function closeNotification() {
    if (minuteur) {
        clearTimeout(minuteur)
        minuteur = undefined
    }

    erreur.value = ''
}

function showError(message: string) {
    closeNotification()

    erreur.value = message

    minuteur = setTimeout(() => {
        closeNotification()
    }, 6000)
}

onBeforeUnmount(() => {
    if (minuteur) {
        clearTimeout(minuteur)
    }
})

// ==========================================================
// CONNEXION
// ==========================================================

async function login() {
    if (enCours.value) return

    closeNotification()
    enCours.value = true

    try {
        await connecter({
            nom_utilisateur: credentials.value.nom_utilisateur,
            password: credentials.value.password
        })

        // Redirection uniquement vers une adresse interne
        const redirect = route.query.redirect

        const interne =
            typeof redirect === 'string' &&
            /^\/(?!\/)/.test(redirect)

        await router.replace(
            interne
                ? redirect
                : { name: 'tableau-de-bord' }
        )

    } catch (e) {
        showError(
            e instanceof Error
                ? e.message
                : 'Une erreur est survenue lors de la connexion.'
        )

    } finally {
        enCours.value = false
    }
}
</script>

<template>
    <div class="page-connexion">

        <!-- NOTIFICATION D'ERREUR -->
        <div
            v-if="erreur"
            class="notification error show"
            role="alert"
            aria-live="assertive"
        >
            <div class="notification-icon">
                ⚠️
            </div>

            <div class="notification-content">
                <strong>Erreur de connexion</strong>
                <p>{{ erreur }}</p>
            </div>

            <button
                type="button"
                class="close-notification"
                aria-label="Fermer la notification"
                @click="closeNotification"
            >
                ×
            </button>

            <div class="notification-progress"></div>
        </div>

        <div class="container">

            <div class="login-box">

                <!-- IDENTITÉ CNRA -->
                <div class="logo-container">

                    <img
                        src="/logo-syg-vente.png"
                        alt="Logo SYG Vente - Les produits du CNRA à portée de main"
                        class="logo-syg"
                    />

                </div>

                <!-- FORMULAIRE DE CONNEXION -->
                <form
                    class="form"
                    @submit.prevent="login"
                >

                    <h2>Bienvenue !</h2>

                    <p class="subtitle">
                        Connectez-vous à votre espace de gestion
                    </p>

                    <!-- NOM UTILISATEUR -->
                    <div class="form-group">

                        <label for="nom_utilisateur">
                            Nom d'utilisateur
                        </label>

                        <input
                            id="nom_utilisateur"
                            type="text"
                            name="nom_utilisateur"
                            placeholder="Votre nom d'utilisateur"
                            v-model.trim="credentials.nom_utilisateur"
                            autocomplete="username"
                            required
                            :disabled="enCours"
                        >

                    </div>

                    <!-- MOT DE PASSE -->
                    <div class="form-group">

                        <label for="password">
                            Mot de passe
                        </label>

                        <input
                            id="password"
                            type="password"
                            name="password"
                            placeholder="Votre mot de passe"
                            v-model="credentials.password"
                            autocomplete="current-password"
                            required
                            :disabled="enCours"
                        >

                    </div>

                    <!-- BOUTON CONNEXION -->
                    <button
                        type="submit"
                        class="submit-btn"
                        :disabled="enCours"
                    >

                        <span v-if="!enCours">
                            Se connecter
                        </span>

                        <span v-else>
                            Connexion en cours...
                        </span>

                    </button>

                </form>

                <!-- PIED DE PAGE -->
                <p class="footer">
                    © 2026 CNRA
                    <br>
                    Nous inventons aujourd'hui l'agriculture de demain
                </p>

            </div>

        </div>

    </div>
</template>

<style scoped>
* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
    font-family: 'Roboto', Arial, sans-serif;
}

/* ==========================================================
   PAGE
========================================================== */

.page-connexion {
    min-height: 100vh;
    background: linear-gradient(
        135deg,
        #176b3a,
        #104b2b,
        #092f1c
    );
    display: flex;
    justify-content: center;
    align-items: center;
    padding: 20px;
}

/* ==========================================================
   CONTENEUR
========================================================== */

.container {
    width: 100%;
    max-width: 450px;
}

/* ==========================================================
   CARTE DE CONNEXION
========================================================== */

.login-box {
    background: rgba(255, 255, 255, 0.97);
    padding: 38px 35px;
    border-radius: 18px;
    box-shadow: 0 15px 45px rgba(0, 0, 0, 0.25);
}

/* ==========================================================
   LOGO
========================================================== */

.logo-container {
    display: flex;
    justify-content: center;
    align-items: center;
    width: 100%;
    margin-bottom: 25px;
    flex-direction: column;
}

.logo-syg {
    display: block;
    width: 40%;
    max-width: 420px;
    min-width: 130px;
    height: auto;
    object-fit: contain;
}

/* ==========================================================
   FORMULAIRE
========================================================== */

.form h2 {
    color: #17472c;
    font-size: 24px;
    margin-bottom: 7px;
}

.subtitle {
    color: #718276;
    font-size: 14px;
    margin-bottom: 25px;
}

/* ==========================================================
   CHAMPS
========================================================== */

.form-group {
    margin-bottom: 19px;
}

.form-group label {
    display: block;
    margin-bottom: 8px;
    font-weight: 600;
    color: #17472c;
    font-size: 14px;
}

.form-group input {
    width: 100%;
    height: 48px;
    padding: 0 14px;
    border: 1px solid #d5e4d9;
    border-radius: 8px;
    outline: none;
    font-size: 14px;
    transition: .3s;
    background: #fff;
}

.form-group input:focus {
    border-color: #23834a;
    box-shadow: 0 0 0 3px rgba(35, 131, 74, .12);
}

.form-group input::placeholder {
    color: #a0aea3;
}

.form-group input:disabled {
    background: #f2f5f3;
    cursor: not-allowed;
}

/* ==========================================================
   BOUTON
========================================================== */

.submit-btn {
    width: 100%;
    height: 49px;
    border: none;
    border-radius: 8px;
    background: linear-gradient(
        135deg,
        #23834a,
        #176b3a
    );
    color: white;
    font-size: 15px;
    font-weight: 700;
    cursor: pointer;
    transition: .3s;
    margin-top: 10px;
}

.submit-btn:hover:not(:disabled) {
    transform: translateY(-2px);
    box-shadow: 0 6px 15px rgba(23, 107, 58, .25);
}

.submit-btn:disabled {
    opacity: .7;
    cursor: not-allowed;
}

/* ==========================================================
   PIED DE PAGE
========================================================== */

.footer {
    text-align: center;
    color: #87968b;
    font-size: 11px;
    line-height: 1.7;
    margin-top: 28px;
}

/* ==========================================================
   NOTIFICATIONS
========================================================== */

.notification {
    position: fixed;
    top: 25px;
    right: 25px;
    width: 350px;
    min-height: 85px;
    background: white;
    display: flex;
    align-items: center;
    gap: 15px;
    padding: 18px;
    border-radius: 12px;
    box-shadow: 0 8px 30px rgba(0, 0, 0, .15);
    transform: translateX(120%);
    opacity: 0;
    transition: all .5s ease;
    z-index: 9999;
    overflow: hidden;
}

.notification.show {
    transform: translateX(0);
    opacity: 1;
}

.notification-icon {
    width: 45px;
    height: 45px;
    min-width: 45px;
    display: flex;
    justify-content: center;
    align-items: center;
    background: #e53935;
    border-radius: 50%;
    font-size: 25px;
}

.notification-content {
    flex: 1;
    min-width: 0;
}

.notification-content strong {
    display: block;
    color: #17472c;
    font-size: 15px;
    margin-bottom: 5px;
}

.notification-content p {
    color: #718276;
    font-size: 13px;
    line-height: 1.4;
    overflow-wrap: anywhere;
}

.close-notification {
    margin-left: auto;
    border: none;
    background: none;
    font-size: 22px;
    color: #718276;
    cursor: pointer;
}

.notification-progress {
    position: absolute;
    bottom: 0;
    left: 0;
    width: 100%;
    height: 4px;
    background: #e53935;
    animation: progress 6s linear forwards;
}

@keyframes progress {
    from {
        width: 100%;
    }

    to {
        width: 0;
    }
}

/* ==========================================================
   RESPONSIVE
========================================================== */

@media (max-width: 480px) {

    .login-box {
        padding: 30px 22px;
    }

    .notification {
        width: calc(100% - 30px);
        right: 15px;
        top: 15px;
    }

    .logo-syg {
        width: 55%;
    }
}
</style>
