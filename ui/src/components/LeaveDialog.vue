<script setup lang="ts">
import { onMounted, ref } from 'vue'
import type { Ask } from '../leave'

/* The dialog that asks before a screen is left with work on it: what is at stake over what
   stands. *Leave this stage?* unless `heading` says otherwise. *Stay* holds the focus and the
   native dialog's own `esc` closes it as *Stay*; *Leave* lets the screen go. It declares no
   command. */
withDefaults(defineProps<{ ask: Ask; heading?: string }>(), { heading: 'Leave this stage?' })
const emit = defineEmits<{ stay: []; leave: [] }>()
const dialog = ref<HTMLDialogElement | null>(null)
const stay = ref<HTMLButtonElement | null>(null)

onMounted(() => {
  dialog.value?.showModal()
  stay.value?.focus()
})
</script>

<template>
  <dialog
    ref="dialog"
    class="render-dialog leave-dialog"
    :aria-label="heading"
    data-leave-dialog
    @close="emit('stay')"
  >
    <header class="render-dialog__head">
      <h2 class="render-dialog__title">{{ heading }}</h2>
    </header>
    <p class="leave-dialog__point" data-leave-point>{{ ask.title }}</p>
    <p class="leave-dialog__standing mono" data-leave-standing>
      {{ ask.standing }}<template v-if="ask.saved"> · {{ ask.saved }}</template>
    </p>
    <footer class="render-dialog__actions">
      <button ref="stay" class="btn btn-secondary" type="button" data-leave-stay @click="emit('stay')">
        Stay
      </button>
      <button class="btn btn-secondary" type="button" data-leave-leave @click="emit('leave')">
        Leave
      </button>
    </footer>
  </dialog>
</template>
