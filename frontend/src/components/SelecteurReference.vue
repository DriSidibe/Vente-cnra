
<script setup lang="ts">
import { computed, ref, watch } from 'vue'

interface Client {
    id: number
    codeclient: string
    nom_prenom: string
    contact: string
    region: string
}

interface Produit {
    id: number
    codeproduit: string
    designationprod: string
    prix_unitaire_local: number
    prix_unitaire_externe: number
    stockdisponible: number
}

const props = defineProps<{
    visible: boolean
    type: 'client' | 'produit'
    clients: Client[]
    produits: Produit[]
}>()

const emit = defineEmits<{
    (event: 'close'): void
    (event: 'select', element: Client | Produit): void
}>()

const recherche = ref('')

watch(() => props.visible, visible => {
    if (visible) recherche.value = ''
})

function normaliser(valeur: unknown): string {
    return String(valeur ?? '')
        .toLocaleLowerCase('fr-FR')
        .normalize('NFD')
        .replace(/[\u0300-\u036f]/g, '')
        .trim()
}

const clientsFiltres = computed(() => {
    const terme = normaliser(recherche.value)

    return props.clients.filter(client =>
        !terme || [
            client.codeclient,
            client.nom_prenom,
            client.contact,
            client.region
        ].some(valeur => normaliser(valeur).includes(terme))
    )
})

const produitsFiltres = computed(() => {
    const terme = normaliser(recherche.value)

    return props.produits.filter(produit =>
        !terme || [
            produit.codeproduit,
            produit.designationprod,
            produit.stockdisponible,
            produit.prix_unitaire_local,
            produit.prix_unitaire_externe
        ].some(valeur => normaliser(valeur).includes(terme))
    )
})

function choisirClient(client: Client) {
    emit('select', client)
}

function choisirProduit(produit: Produit) {
    emit('select', produit)
}
</script>

<template>
    <Teleport to="body">
        <div
            v-if="visible"
            class="selecteur-fond"
            @click.self="emit('close')"
            @keydown.esc="emit('close')"
        >
            <section
                class="selecteur-fenetre"
                role="dialog"
                aria-modal="true"
                :aria-label="type === 'client'
                    ? 'Sélectionner un client'
                    : 'Sélectionner un produit'"
            >
                <header class="selecteur-entete">
                    <div>
                        <h2>
                            {{ type === 'client'
                                ? 'Sélectionner un client'
                                : 'Sélectionner un produit' }}
                        </h2>

                        <p v-if="type === 'client'">
                            Rechercher par code, nom, prénom, contact ou région
                        </p>

                        <p v-else>
                            Rechercher par code produit ou désignation
                        </p>
                    </div>

                    <button
                        type="button"
                        class="fermer-selecteur"
                        aria-label="Fermer"
                        @click="emit('close')"
                    >
                        ×
                    </button>
                </header>

                <div class="selecteur-recherche">
                    <span>⌕</span>

                    <input
                        v-model="recherche"
                        type="search"
                        autofocus
                        :placeholder="type === 'client'
                            ? 'Code, nom, prénom, contact...'
                            : 'Code produit, désignation...'"
                    >
                </div>

                <!-- LISTE DES CLIENTS -->

                <div
                    v-if="type === 'client'"
                    class="selecteur-table-wrapper"
                >
                    <table class="selecteur-table">
                        <thead>
                            <tr>
                                <th>Code client</th>
                                <th>Nom et prénoms</th>
                                <th>Contact</th>
                                <th>Région</th>
                                <th></th>
                            </tr>
                        </thead>

                        <tbody>
                            <tr
                                v-for="client in clientsFiltres"
                                :key="client.id"
                            >
                                <td>
                                    <strong>{{ client.codeclient }}</strong>
                                </td>

                                <td>{{ client.nom_prenom }}</td>
                                <td>{{ client.contact }}</td>
                                <td>{{ client.region || '—' }}</td>

                                <td>
                                    <button
                                        type="button"
                                        class="choisir-ligne"
                                        @click="choisirClient(client)"
                                    >
                                        Choisir
                                    </button>
                                </td>
                            </tr>
                        </tbody>
                    </table>

                    <p
                        v-if="clientsFiltres.length === 0"
                        class="selecteur-vide"
                    >
                        Aucun client ne correspond à votre recherche.
                    </p>

                    <footer>
                        {{ clientsFiltres.length }} client(s)
                    </footer>
                </div>

                <!-- LISTE DES PRODUITS -->

                <div
                    v-else
                    class="selecteur-table-wrapper"
                >
                    <table class="selecteur-table">
                        <thead>
                            <tr>
                                <th>Code produit</th>
                                <th>Désignation</th>
                                <th>Stock disponible</th>
                                <th>Prix local</th>
                                <th>Prix externe</th>
                                <th></th>
                            </tr>
                        </thead>

                        <tbody>
                            <tr
                                v-for="produit in produitsFiltres"
                                :key="produit.id"
                            >
                                <td>
                                    <strong>{{ produit.codeproduit }}</strong>
                                </td>

                                <td>{{ produit.designationprod }}</td>
                                <td>{{ produit.stockdisponible }}</td>

                                <td>
                                    {{ Number(produit.prix_unitaire_local || 0).toLocaleString('fr-FR') }}
                                    F CFA
                                </td>

                                <td>
                                    {{ Number(produit.prix_unitaire_externe || 0).toLocaleString('fr-FR') }}
                                    F CFA
                                </td>

                                <td>
                                    <button
                                        type="button"
                                        class="choisir-ligne"
                                        @click="choisirProduit(produit)"
                                    >
                                        Choisir
                                    </button>
                                </td>
                            </tr>
                        </tbody>
                    </table>

                    <p
                        v-if="produitsFiltres.length === 0"
                        class="selecteur-vide"
                    >
                        Aucun produit ne correspond à votre recherche.
                    </p>

                    <footer>
                        {{ produitsFiltres.length }} produit(s)
                    </footer>
                </div>
            </section>
        </div>
    </Teleport>
</template>

<style scoped>
.selecteur-fond {
    position: fixed;
    inset: 0;
    z-index: 2000;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 20px;
    background: rgba(13, 31, 19, .55);
}

.selecteur-fenetre {
    width: min(1050px, 100%);
    max-height: min(85vh, 760px);
    display: flex;
    flex-direction: column;
    overflow: hidden;
    border-radius: 13px;
    background: #fff;
    box-shadow: 0 18px 55px rgba(0, 0, 0, .22);
}

.selecteur-entete {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 15px;
    padding: 22px 24px 16px;
    border-bottom: 1px solid #e7eee8;
}

.selecteur-entete h2 {
    color: #176b3a;
    font-size: 19px;
    margin: 0 0 6px;
}

.selecteur-entete p {
    color: #78887c;
    font-size: 12px;
    margin: 0;
}

.fermer-selecteur {
    border: 0;
    background: transparent;
    color: #657468;
    font-size: 27px;
    line-height: 1;
    cursor: pointer;
}

.selecteur-recherche {
    display: flex;
    align-items: center;
    gap: 10px;
    margin: 17px 22px;
    padding: 11px 13px;
    border: 1px solid #dce7dd;
    border-radius: 8px;
    background: #f7faf7;
    color: #23834a;
}

.selecteur-recherche span {
    font-size: 21px;
}

.selecteur-recherche input {
    width: 100%;
    border: 0;
    outline: 0;
    background: transparent;
    color: #263e2d;
    font-size: 13px;
}

.selecteur-table-wrapper {
    overflow: auto;
    padding: 0 22px 18px;
}

.selecteur-table {
    width: 100%;
    min-width: 680px;
    border-collapse: collapse;
}

.selecteur-table th {
    position: sticky;
    top: 0;
    background: #eff7f0;
    color: #526e59;
    text-align: left;
    font-size: 11px;
    white-space: nowrap;
}

.selecteur-table th,
.selecteur-table td {
    padding: 12px 10px;
    border-bottom: 1px solid #edf1ed;
    font-size: 12px;
}

.selecteur-table td {
    color: #526357;
}

.selecteur-table td strong {
    color: #176b3a;
}

.selecteur-table tbody tr:hover {
    background: #f7fbf7;
}

.choisir-ligne {
    border: 0;
    border-radius: 6px;
    padding: 8px 12px;
    background: #23834a;
    color: white;
    font-size: 11px;
    font-weight: 600;
    cursor: pointer;
    white-space: nowrap;
}

.choisir-ligne:hover {
    background: #176b3a;
}

.selecteur-vide {
    padding: 28px 10px;
    text-align: center;
    color: #78887c;
    font-size: 13px;
}

.selecteur-table-wrapper footer {
    padding-top: 12px;
    color: #78887c;
    font-size: 11px;
}

@media (max-width: 600px) {
    .selecteur-fond {
        padding: 8px;
    }

    .selecteur-fenetre {
        max-height: 92vh;
    }

    .selecteur-entete {
        padding: 17px;
    }

    .selecteur-recherche {
        margin: 12px;
    }

    .selecteur-table-wrapper {
        padding: 0 12px 14px;
    }
}
</style>
