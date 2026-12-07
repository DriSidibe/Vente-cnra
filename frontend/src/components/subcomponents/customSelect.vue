
<script setup lang="ts">
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'

interface Option {
    [key: string]: any
}

const props = withDefaults(defineProps<{
    options: Option[]
    modelValue: string | number
    valueKey: string
    displayKeys: string[]
    searchKeys?: string[]
    placeholder?: string
    disabled?: boolean
}>(), {
    searchKeys: () => [],
    placeholder: 'Rechercher ou sélectionner...',
    disabled: false
})

const emit = defineEmits<{
    (e: 'update:modelValue', value: string | number): void
    (e: 'select', option: Option): void
    (e: 'focus'): void
    (e: 'blur'): void
}>()

const selectRef = ref<HTMLElement | null>(null)
const menuOuvert = ref(false)
const recherche = ref('')

// Normaliser les textes et les nombres
function normaliser(valeur: unknown): string {
    return String(valeur ?? '')
        .toLowerCase()
        .normalize('NFD')
        .replace(/[\u0300-\u036f]/g, '')
        .trim()
}

// Construire le libellé d'une option
function libelleOption(option: Option): string {
    return props.displayKeys
        .map(key => option[key])
        .filter(valeur =>
            valeur !== null &&
            valeur !== undefined &&
            valeur !== ''
        )
        .join(' - ')
}

// Retrouver l'option sélectionnée
const optionSelectionnee = computed(() =>
    props.options.find(option =>
        String(option[props.valueKey]) === String(props.modelValue)
    ) ?? null
)

// Libellé de l'option sélectionnée
const libelleSelectionne = computed(() =>
    optionSelectionnee.value
        ? libelleOption(optionSelectionnee.value)
        : ''
)

// Filtrer les options
const optionsFiltrees = computed(() => {
    const terme = normaliser(recherche.value)

    if (!terme) {
        return props.options
    }

    const champsRecherche = props.searchKeys.length
        ? props.searchKeys
        : props.displayKeys

    return props.options.filter(option =>
        champsRecherche.some(key =>
            normaliser(option[key]).includes(terme)
        )
    )
})

// Ouvrir ou fermer le menu en cliquant sur le champ
function basculerMenu() {
    if (props.disabled) return

    if (menuOuvert.value) {
        fermerMenu()
    } else {
        menuOuvert.value = true
        recherche.value = ''
        emit('focus')
    }
}

// Fermer le menu
function fermerMenu() {
    if (!menuOuvert.value) return

    menuOuvert.value = false
    recherche.value = ''
    emit('blur')
}

// Sélectionner ou désélectionner une option
function selectionner(option: Option) {
    const valeur = option[props.valueKey]

    if (typeof valeur !== 'string' && typeof valeur !== 'number') {
        return
    }

    // Si l'option est déjà sélectionnée, on la désélectionne
    if (String(valeur) === String(props.modelValue)) {
        emit('update:modelValue', '')
    } else {
        // Sinon, on remplace la sélection actuelle
        emit('update:modelValue', valeur)
        emit('select', option)
    }

    fermerMenu()
}

// Fermer en cliquant en dehors du composant
function fermerMenuExterieur(event: MouseEvent) {
    const cible = event.target

    if (
        cible instanceof Node &&
        selectRef.value &&
        !selectRef.value.contains(cible)
    ) {
        fermerMenu()
    }
}

// Fermer avec Échap
function gererToucheEchap(event: KeyboardEvent) {
    if (event.key === 'Escape') {
        fermerMenu()
    }
}

onMounted(() => {
    document.addEventListener('click', fermerMenuExterieur)
    document.addEventListener('keydown', gererToucheEchap)
})

onBeforeUnmount(() => {
    document.removeEventListener('click', fermerMenuExterieur)
    document.removeEventListener('keydown', gererToucheEchap)
})
</script>

<template>
    <div
        ref="selectRef"
        class="custom-select"
        :class="{ disabled: disabled }"
    >
        <!-- Champ du menu -->
        <input
            type="text"
            class="custom-select-input"
            :value="menuOuvert ? recherche : libelleSelectionne"
            :placeholder="placeholder"
            :disabled="disabled"
            autocomplete="off"
            @click="basculerMenu"
            @input="recherche = ($event.target as HTMLInputElement).value"
            @keydown.esc="fermerMenu"
        >

        <!-- Flèche du menu -->
        <span
            class="fleche-select"
            :class="{ ouverte: menuOuvert }"
        >
            ▾
        </span>

        <!-- Liste des options -->
        <div
            v-if="menuOuvert"
            class="custom-select-options"
        >
            <button
                v-for="(option, index) in optionsFiltrees"
                :key="String(option[valueKey] ?? index)"
                type="button"
                class="custom-select-option"
                :class="{
                    selectionnee:
                        String(option[valueKey]) === String(modelValue)
                }"
                @mousedown.prevent="selectionner(option)"
            >
                <span>{{ libelleOption(option) }}</span>

                <span
                    v-if="String(option[valueKey]) === String(modelValue)"
                    class="icone-selection"
                >
                    ✓
                </span>
            </button>

            <!-- Aucun résultat -->
            <div
                v-if="optionsFiltrees.length === 0"
                class="aucun-resultat"
            >
                Aucun résultat trouvé.
            </div>
        </div>
    </div>
</template>

<style scoped>
.custom-select {
    position: relative;
    width: 100%;
}

.custom-select-input {
    width: 100%;
    padding: 11px 38px 11px 12px;
    border: 1px solid #d1d5db;
    border-radius: 7px;
    outline: none;
    background: white;
    font-size: 14px;
    color: #333;
    box-sizing: border-box;
    cursor: pointer;
    transition: border-color 0.2s, box-shadow 0.2s;
}

.custom-select-input:focus {
    border-color: #23834a;
    box-shadow: 0 0 0 2px rgba(35, 131, 74, 0.12);
}

.custom-select-input::placeholder {
    color: #9ca3af;
}

.fleche-select {
    position: absolute;
    right: 13px;
    top: 50%;
    transform: translateY(-50%);
    color: #6b7280;
    pointer-events: none;
    transition: transform 0.2s;
}

.fleche-select.ouverte {
    transform: translateY(-50%) rotate(180deg);
}

.custom-select-options {
    position: absolute;
    top: calc(100% + 5px);
    left: 0;
    width: 100%;
    max-height: 230px;
    overflow-y: auto;
    background: white;
    border: 1px solid #d1d5db;
    border-radius: 7px;
    box-shadow: 0 5px 15px rgba(0, 0, 0, 0.12);
    z-index: 1000;
}

.custom-select-option {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
    width: 100%;
    padding: 11px 12px;
    border: none;
    background: white;
    text-align: left;
    font-size: 14px;
    color: #374151;
    cursor: pointer;
    transition: background 0.15s;
}

.custom-select-option:hover {
    background: #edf7f0;
    color: #176b3a;
}

.custom-select-option.selectionnee {
    background: #e4f2e8;
    color: #176b3a;
    font-weight: 600;
}

.icone-selection {
    color: #23834a;
    font-weight: bold;
}

.aucun-resultat {
    padding: 13px;
    text-align: center;
    color: #9ca3af;
    font-size: 13px;
}

.custom-select.disabled {
    opacity: 0.6;
    pointer-events: none;
}
</style>
