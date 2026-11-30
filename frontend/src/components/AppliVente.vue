
<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { RouterLink, RouterView, useRouter } from 'vue-router'
import { deconnecter, utilisateur } from '@/utils/scripts/auth'

const router = useRouter()

// État du menu
const menuOuvert = ref(true)

// Détection de la largeur de l'écran
const estMobile = ref(window.innerWidth <= 650)

// Mise à jour lors du redimensionnement
function verifierEcran() {
    estMobile.value = window.innerWidth <= 650

    if (!estMobile.value) {
        menuOuvert.value = true
    } else {
        menuOuvert.value = false
    }
}

// Ouvrir / fermer le menu
function basculerMenu() {
    menuOuvert.value = !menuOuvert.value
}

// Fermer le menu après navigation sur mobile
function fermerMenuMobile() {
    if (estMobile.value) {
        menuOuvert.value = false
    }
}

const liens = [
    { route: 'tableau-de-bord', icone: '🏠', texte: 'Tableau de bord' },
    { route: 'ventes', icone: '🛒', texte: 'Ventes' },
    { route: 'produits', icone: '📦', texte: 'Produits' },
    { route: 'categories', icone: '🌐', texte: 'Catégories' },
    { route: 'clients', icone: '👥', texte: 'Clients' },
    { route: 'stock', icone: '📊', texte: 'Stock' },
    { route: 'rapports', icone: '📑', texte: 'Rapports' },
    { route: 'utilisateurs', icone: '👤', texte: 'Utilisateurs' },
    { route: 'parametres', icone: '⚙️', texte: 'Paramètres' },
]

const nomAffiche = computed(() => {
    const u = utilisateur.value
    if (!u) return ''
    return `${u.first_name} ${u.last_name}`.trim() || u.username
})

async function seDeconnecter() {
    try {
        await deconnecter()
    } catch (erreur) {
        console.error('Erreur lors de la déconnexion :', erreur)
    }

    router.push({ name: 'connexion' })
}

// Fermer le menu quand la route change sur mobile
watch(
    () => router.currentRoute.value.fullPath,
    () => fermerMenuMobile()
)

// Écouter le redimensionnement de l'écran
window.addEventListener('resize', verifierEcran)
</script>

<template>
    <div class="dashboard" :class="{ 'menu-ferme': !menuOuvert }">

        <!-- Fond sombre sur mobile -->
        <div
            v-if="estMobile && menuOuvert"
            class="overlay"
            @click="basculerMenu"
        ></div>

        <!-- Barre latérale -->
        <aside class="sidebar" :class="{ 'sidebar-fermee': !menuOuvert }">

            <div class="logo">
                <span class="logo-icon">🛒</span>
                <div class="logo-text">
                    Boutique Plus
                    <small>Gestion Commerciale</small>
                </div>
            </div>

            <nav>
                <RouterLink
                    v-for="lien in liens"
                    :key="lien.route"
                    :to="{ name: lien.route }"
                    exact-active-class="active"
                    @click="fermerMenuMobile"
                    :title="lien.texte"
                >
                    <span class="nav-icon">{{ lien.icone }}</span>
                    <span class="nav-text">{{ lien.texte }}</span>
                </RouterLink>

                <a
                    class="logout"
                    href="#"
                    @click.prevent="seDeconnecter"
                >
                    <span class="nav-icon">⏻</span>
                    <span class="nav-text">Déconnexion</span>
                </a>
            </nav>
        </aside>

        <!-- Contenu principal -->
        <main class="main">

            <header class="topbar">

                <button
                    class="menu"
                    type="button"
                    @click="basculerMenu"
                    :aria-expanded="menuOuvert"
                    aria-label="Ouvrir ou fermer le menu"
                    :title="menuOuvert ? 'Fermer le menu' : 'Ouvrir le menu'"
                >
                    ☰
                </button>

                <div class="user-actions">
                    <span class="notification">🔔</span>
                    <span class="admin">{{ nomAffiche }} ▼</span>
                </div>

            </header>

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
    background: #edf1f8;
    color: #172033;
    display: flex;
    min-height: 100vh;
}

/* SIDEBAR */
.sidebar {
    width: 245px;
    height: 100vh;
    background: linear-gradient(180deg, #17243c, #101a2c);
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

.logo {
    min-height: 85px;
    padding: 22px 20px;
    font-size: 20px;
    font-weight: bold;
    border-bottom: 1px solid #344158;
    display: flex;
    align-items: center;
    gap: 12px;
    white-space: nowrap;
}

.logo-icon {
    font-size: 23px;
}

.logo small {
    display: block;
    font-size: 11px;
    margin-top: 7px;
    color: #cbd5e1;
    font-weight: normal;
}

.sidebar nav {
    margin-top: 20px;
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
    padding: 15px 22px;
    text-decoration: none;
    cursor: pointer;
    transition: .3s;
    white-space: nowrap;
}

.nav-icon {
    min-width: 22px;
    text-align: center;
    font-size: 18px;
}

.nav-text {
    font-size: 14px;
}

.sidebar nav a:hover,
.sidebar nav .active {
    background: #0875ff;
}

.logout {
    margin-top: auto;
    border-top: 1px solid #344158;
    padding: 18px 22px !important;
}

/* SIDEBAR FERMÉE SUR ORDINATEUR */
.sidebar.sidebar-fermee {
    width: 0;
    overflow: hidden;
    border: none;
}

.sidebar.sidebar-fermee .logo,
.sidebar.sidebar-fermee nav {
    visibility: hidden;
}

/* CONTENU PRINCIPAL */
.main {
    margin-left: 245px;
    width: calc(100% - 245px);
    min-width: 0;
    transition: margin-left .3s ease, width .3s ease;
}

.menu-ferme .main {
    margin-left: 0;
    width: 100%;
}

/* TOPBAR */
.topbar {
    height: 65px;
    background: rgba(255,255,255,.85);
    backdrop-filter: blur(15px);
    border-bottom: 1px solid #dce3ef;
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 0 30px;
    position: sticky;
    top: 0;
    z-index: 900;
}

.menu {
    font-size: 26px;
    cursor: pointer;
    color: #17243c;
    border: none;
    background: transparent;
    padding: 5px 10px;
    border-radius: 6px;
}

.menu:hover {
    background: #edf1f8;
}

.user-actions {
    display: flex;
    align-items: center;
    gap: 25px;
}

.notification {
    font-size: 22px;
    cursor: pointer;
}

.admin {
    font-weight: bold;
    font-size: 13px;
    cursor: pointer;
}

/* OVERLAY MOBILE */
.overlay {
    position: fixed;
    inset: 0;
    background: rgba(0, 0, 0, .45);
    z-index: 999;
}

/* SCROLLBAR */
.sidebar nav {
    scrollbar-width: thin;
    scrollbar-color: rgba(255,255,255,.25) transparent;
}

.sidebar nav::-webkit-scrollbar {
    width: 6px;
}

.sidebar nav::-webkit-scrollbar-thumb {
    background: rgba(255,255,255,.25);
    border-radius: 10px;
}

/* RESPONSIVE */
@media screen and (max-width: 650px) {
    .sidebar {
        width: 245px;
        transform: translateX(-100%);
    }

    .sidebar:not(.sidebar-fermee) {
        transform: translateX(0);
    }

    .sidebar.sidebar-fermee {
        width: 245px;
        transform: translateX(-100%);
    }

    .sidebar.sidebar-fermee .logo,
    .sidebar.sidebar-fermee nav {
        visibility: visible;
    }

    .main,
    .menu-ferme .main {
        margin-left: 0;
        width: 100%;
    }

    .topbar {
        padding: 0 15px;
    }

    .user-actions {
        gap: 12px;
    }

    .admin {
        font-size: 11px;
    }
}

@media screen and (max-width: 380px) {
    .admin {
        max-width: 120px;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
    }
}
</style>
