
<script setup lang="ts">
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { RouterLink, RouterView, useRouter, useRoute } from 'vue-router'
import { deconnecter, utilisateur } from '@/utils/scripts/auth'

const router = useRouter()
const route = useRoute()

// ==========================================================
// ETATS
// ==========================================================

const menuOuvert = ref(true)
const estMobile = ref(false)
const menuDeroulantOuvert = ref<string | null>(null)

// ==========================================================
// GESTION DU MENU RESPONSIVE
// ==========================================================

function verifierEcran() {
    const mobile = window.innerWidth <= 650

    if (mobile !== estMobile.value) {
        estMobile.value = mobile
        menuOuvert.value = !mobile
    }
}

function basculerMenu() {
    menuOuvert.value = !menuOuvert.value
}

function fermerMenuMobile() {
    if (estMobile.value) {
        menuOuvert.value = false
    }
}

// ==========================================================
// MENUS DEROULANTS
// ==========================================================

function basculerSousMenu(routeParent: string) {
    menuDeroulantOuvert.value =
        menuDeroulantOuvert.value === routeParent
            ? null
            : routeParent
}

// ==========================================================
// NAVIGATION
// ==========================================================

const liens = [
    {
        route: 'tableau-de-bord',
        icone: '🏠',
        texte: 'Tableau de bord'
    },
    {
        route: 'ventes',
        icone: '📃',
        texte: 'Vente',
        enfants: [
            { route: 'clients', texte: 'Clients' },
            { route: 'contrats', texte: 'Contrats' }
        ]
    },
    {
        route: 'versements',
        icone: '💵',
        texte: 'Versements'
    },
    {
        route: 'stock',
        icone: '📦',
        texte: 'Stock'
    },
    {
        route: 'livraisons',
        icone: '🚚',
        texte: 'Livraisons',
        enfants: [
            { route: 'bon-de-livraison', texte: 'Bon de livraison' }
        ]
    },
    {
        route: 'rapports',
        icone: '📊',
        texte: 'Rapports'
    },
    {
        route: 'parametres',
        icone: '⚙️',
        texte: 'Paramètres',
        enfants: [
            { route: 'produits', texte: 'Produits' },
            { route: 'utilisateurs', texte: 'Utilisateurs' },
            { route: 'personnels', texte: 'Personnels' }
        ]
    }
]

// ==========================================================
// IDENTITE UTILISATEUR
// ==========================================================

const nomAffiche = computed(() => {
    const u = utilisateur.value

    if (!u) {
        return 'Utilisateur'
    }

    const nomComplet = `${u.prenom ?? ''} ${u.nom ?? ''}`.trim()

    return nomComplet || u.nom_utilisateur || 'Utilisateur'
})

// ==========================================================
// DECONNEXION
// ==========================================================

async function seDeconnecter() {
    try {
        await deconnecter()
    } catch (erreur) {
        console.error(
            'Erreur lors de la déconnexion :',
            erreur
        )
    } finally {
        await router.replace({ name: 'connexion' })
    }
}

// ==========================================================
// OUVERTURE AUTOMATIQUE DU SOUS-MENU ACTIF
// ==========================================================

function actualiserSousMenu() {
    const nomRoute = String(route.name ?? '')

    const parent = liens.find(lien =>
        lien.enfants?.some(
            enfant => enfant.route === nomRoute
        )
    )

    menuDeroulantOuvert.value = parent?.route ?? null
}

// ==========================================================
// SURVEILLANCE DE LA NAVIGATION
// ==========================================================

watch(
    () => route.fullPath,
    () => {
        fermerMenuMobile()
        actualiserSousMenu()
    }
)

// ==========================================================
// CYCLE DE VIE
// ==========================================================

onMounted(() => {
    verifierEcran()
    actualiserSousMenu()

    window.addEventListener('resize', verifierEcran)
})

onUnmounted(() => {
    window.removeEventListener('resize', verifierEcran)
})
</script>

<template>
    <div
        class="dashboard"
        :class="{ 'menu-ferme': !menuOuvert }"
    >

        <!-- FOND SOMBRE SUR MOBILE -->
        <div
            v-if="estMobile && menuOuvert"
            class="overlay"
            @click="basculerMenu"
        ></div>

        <!-- BARRE LATERALE -->
        <aside
            class="sidebar"
            :class="{ 'sidebar-fermee': !menuOuvert }"
        >

            <!-- LOGO SYG VENTE -->
            <div class="logo-container">
                <img
                    src="/logo-syg-vente.png"
                    alt="Logo SYG Vente - CNRA"
                    class="logo-syg"
                />
            </div>

            <!-- NAVIGATION -->
            <nav>

                <template
                    v-for="lien in liens"
                    :key="lien.route"
                >

                    <!-- RUBRIQUES AVEC SOUS-MENUS -->
                    <template v-if="lien.enfants">

                        <button
                            type="button"
                            class="nav-dropdown"
                            :class="{
                                'dropdown-active':
                                    menuDeroulantOuvert === lien.route
                            }"
                            @click="basculerSousMenu(lien.route)"
                            :aria-expanded="
                                menuDeroulantOuvert === lien.route
                            "
                        >

                            <span class="nav-icon">
                                {{ lien.icone }}
                            </span>

                            <span class="nav-text">
                                {{ lien.texte }}
                            </span>

                            <span class="fleche">
                                {{
                                    menuDeroulantOuvert === lien.route
                                        ? '▲'
                                        : '▼'
                                }}
                            </span>

                        </button>

                        <!-- SOUS-MENU -->
                        <div
                            v-if="menuDeroulantOuvert === lien.route"
                            class="sous-menu"
                        >

                            <RouterLink
                                v-for="enfant in lien.enfants"
                                :key="enfant.route"
                                :to="{ name: enfant.route }"
                                active-class="sous-menu-active"
                                @click="fermerMenuMobile"
                            >

                                <span class="sous-menu-point">
                                    •
                                </span>

                                <span class="nav-text">
                                    {{ enfant.texte }}
                                </span>

                            </RouterLink>

                        </div>

                    </template>

                    <!-- RUBRIQUES SIMPLES -->
                    <RouterLink
                        v-else
                        :to="{ name: lien.route }"
                        exact-active-class="active"
                        :title="lien.texte"
                        @click="fermerMenuMobile"
                    >

                        <span class="nav-icon">
                            {{ lien.icone }}
                        </span>

                        <span class="nav-text">
                            {{ lien.texte }}
                        </span>

                    </RouterLink>

                </template>

                <!-- DECONNEXION -->
                <button
                    type="button"
                    class="logout"
                    @click="seDeconnecter"
                >

                    <span class="nav-icon">
                        ⏻
                    </span>

                    <span class="nav-text">
                        Déconnexion
                    </span>

                </button>

            </nav>

        </aside>

        <!-- CONTENU PRINCIPAL -->
        <main class="main">

            <!-- BARRE SUPERIEURE -->
            <header class="topbar">

                <button
                    class="menu"
                    type="button"
                    @click="basculerMenu"
                    :aria-expanded="menuOuvert"
                    aria-label="Ouvrir ou fermer le menu"
                    :title="
                        menuOuvert
                            ? 'Fermer le menu'
                            : 'Ouvrir le menu'
                    "
                >
                    ☰
                </button>

                <div class="user-actions">

                    <!-- NOTIFICATIONS -->
                    <button
                        type="button"
                        class="notification"
                        title="Notifications"
                        aria-label="Notifications"
                    >
                        🔔
                    </button>

                    <!-- UTILISATEUR CONNECTE -->
                    <span class="admin">
                        {{ nomAffiche }} ▼
                    </span>

                </div>

            </header>

            <!-- PAGES -->
            <RouterView />

        </main>

    </div>
</template>

<style scoped>
* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
    font-family: Roboto, Arial, sans-serif;
}

.dashboard {
    background: #edf4ee;
    color: #172d20;
    display: flex;
    min-height: 100vh;
}

/* ==========================================================
   BARRE LATERALE
========================================================== */

.sidebar {
    width: 255px;
    height: 100vh;
    background: #174e30;
    color: white;
    position: fixed;
    top: 0;
    left: 0;
    display: flex;
    flex-direction: column;
    padding-bottom: 15px;
    z-index: 1000;
    transition: width .3s ease, transform .3s ease;
}

/* ==========================================================
   LOGO
========================================================== */

.logo-container {
    display: flex;
    justify-content: center;
    align-items: center;
    width: 100%;
    margin-bottom: 10px;
    flex-direction: column;
    margin-top: 20px;
    padding: 0 15px;
}

.logo-syg {
    display: block;
    width: 50%;
    max-width: 420px;
    height: auto;
    object-fit: contain;
}

/* ==========================================================
   NAVIGATION
========================================================== */

.sidebar nav {
    margin-top: 18px;
    display: flex;
    flex-direction: column;
    flex: 1;
    overflow-y: auto;
}

.sidebar nav a {
    display: flex;
    align-items: center;
    gap: 14px;
    color: white;
    padding: 14px 20px;
    text-decoration: none;
    cursor: pointer;
    transition: .25s;
    white-space: nowrap;
}

.nav-icon {
    min-width: 23px;
    text-align: center;
    font-size: 18px;
}

.nav-text {
    font-size: 14px;
}

/* ==========================================================
   LIENS PRINCIPAUX
========================================================== */

.sidebar nav > a:hover,
.sidebar nav > a.active {
    background: rgba(255, 255, 255, .17);
    border-left: 4px solid #b7edc7;
}

/* ==========================================================
   MENUS DEROULANTS
========================================================== */

.nav-dropdown {
    width: 100%;
    display: flex;
    align-items: center;
    gap: 14px;
    padding: 14px 20px;
    color: white;
    background: transparent;
    border: none;
    font-family: inherit;
    font-size: 14px;
    cursor: pointer;
    text-align: left;
    transition: .25s;
    white-space: nowrap;
}

.nav-dropdown:hover,
.nav-dropdown.dropdown-active {
    background: rgba(255, 255, 255, .17);
    border-left: 4px solid #b7edc7;
}

.fleche {
    margin-left: auto;
    font-size: 10px;
    transition: transform .25s ease;
}

/* ==========================================================
   SOUS-MENUS
========================================================== */

.sous-menu {
    display: flex;
    flex-direction: column;
    padding: 3px 0 8px 30px;
    animation: apparition .2s ease;
}

.sous-menu a {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 11px 12px !important;
    color: #e0f0e5 !important;
    font-size: 13px;
    border-radius: 5px;
}

.sous-menu a:hover,
.sous-menu a.sous-menu-active {
    background: rgba(255, 255, 255, .15);
    color: white !important;
}

.sous-menu-point {
    font-size: 18px;
    color: #a7e6bb;
}

/* ==========================================================
   ANIMATION
========================================================== */

@keyframes apparition {
    from {
        opacity: 0;
        transform: translateY(-5px);
    }

    to {
        opacity: 1;
        transform: translateY(0);
    }
}

/* ==========================================================
   DECONNEXION
========================================================== */

.logout {
    display: flex;
    align-items: center;
    gap: 14px;
    width: 100%;
    margin-top: auto;
    border: none;
    border-top: 1px solid rgba(255, 255, 255, .2);
    padding: 18px 22px;
    color: white;
    background: transparent;
    font-size: 14px;
    text-align: left;
    cursor: pointer;
}

.logout:hover {
    background: rgba(255, 255, 255, .15);
}

/* ==========================================================
   SIDEBAR FERMEE
========================================================== */

.sidebar.sidebar-fermee {
    width: 0;
    overflow: hidden;
    border: none;
}

.sidebar.sidebar-fermee .logo-container,
.sidebar.sidebar-fermee nav {
    visibility: hidden;
}

/* ==========================================================
   CONTENU PRINCIPAL
========================================================== */

.main {
    margin-left: 255px;
    width: calc(100% - 255px);
    min-width: 0;
    transition: margin-left .3s ease, width .3s ease;
}

.menu-ferme .main {
    margin-left: 0;
    width: 100%;
}

/* ==========================================================
   BARRE SUPERIEURE
========================================================== */

.topbar {
    height: 68px;
    background: rgba(255, 255, 255, .92);
    backdrop-filter: blur(15px);
    border-bottom: 1px solid #d7e6da;
    display: flex;
    align-items: center;
    gap: 18px;
    padding: 0 25px;
    position: sticky;
    top: 0;
    z-index: 900;
}

.menu {
    font-size: 25px;
    cursor: pointer;
    color: #176b3a;
    border: none;
    background: transparent;
    padding: 5px 10px;
    border-radius: 6px;
}

.menu:hover {
    background: #edf4ee;
}

/* ==========================================================
   ACTIONS UTILISATEUR
========================================================== */

.user-actions {
    display: flex;
    align-items: center;
    gap: 22px;
    margin-left: auto;
}

.notification {
    font-size: 21px;
    cursor: pointer;
    border: none;
    background: transparent;
}

.admin {
    font-weight: bold;
    font-size: 13px;
    cursor: pointer;
}

/* ==========================================================
   FOND MOBILE
========================================================== */

.overlay {
    position: fixed;
    inset: 0;
    background: rgba(0, 0, 0, .45);
    z-index: 999;
}

/* ==========================================================
   SCROLLBAR
========================================================== */

.sidebar nav {
    scrollbar-width: thin;
    scrollbar-color: rgba(255, 255, 255, .3) transparent;
}

.sidebar nav::-webkit-scrollbar {
    width: 6px;
}

.sidebar nav::-webkit-scrollbar-thumb {
    background: rgba(255, 255, 255, .3);
    border-radius: 10px;
}

/* ==========================================================
   RESPONSIVE
========================================================== */

@media screen and (max-width: 650px) {

    .sidebar {
        width: 255px;
        transform: translateX(-100%);
    }

    .sidebar:not(.sidebar-fermee) {
        transform: translateX(0);
    }

    .sidebar.sidebar-fermee {
        width: 255px;
        transform: translateX(-100%);
    }

    .sidebar.sidebar-fermee .logo-container,
    .sidebar.sidebar-fermee nav {
        visibility: visible;
    }

    .main,
    .menu-ferme .main {
        margin-left: 0;
        width: 100%;
    }

    .topbar {
        padding: 0 12px;
        gap: 10px;
    }

    .user-actions {
        gap: 12px;
    }

    .admin {
        font-size: 11px;
        max-width: 130px;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
    }
}
</style>
