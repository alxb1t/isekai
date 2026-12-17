<script setup lang="ts">
import { planOf, progress, reasons, waiting } from '../bars'
import KeyHint from './KeyHint.vue'
import { storeToRefs } from 'pinia'
import { computed } from 'vue'
import { useDrawerStore } from '../stores/drawer'
import { collectionsOf, useLiveStore } from '../stores/live'
import { noun } from '../words'

/* The Render bar (design spec J2): the images short of their count and the bakes queued, its
   collection's and every other's, with Render; or, while a session runs, its
   totals, the images short outside its plan, and the drawer's button. Its button
   keeps `data-render`; a disabled one has its reason beside it. A count the render
   stage refuses keeps Render, disabled, so the reason is never silent. `rendering`
   is a session running for this bar's own collection; its plan is that of any session
   this surface runs. With `videos` the bar holds the video group after the render's,
   in the slot, which is told whether Render leaves it the accent. */
const props = defineProps<{
  images: number
  others: number
  bakes: number
  otherBakes: number
  disabled: string | null
  refused: string | null
  rendering: boolean
  videos?: boolean
}>()
defineEmits<{ open: [] }>()

const live = useLiveStore()
const drawer = useDrawerStore()
const { jobs, renderRunning } = storeToRefs(live)
const { renderTotals } = live
const render = computed(() => jobs.value.render)
const plan = computed(() => planOf(render.value))
const left = computed(() => waiting({ images: props.images + props.others, plan: plan.value }))
/* The images done over the images asked; null slides the line. */
const filled = computed(() => progress(plan.value))
/* The render's part offers Render, or reports a running session, or draws nothing. */
const offering = computed(
  () =>
    plan.value === null &&
    (props.images + props.others + props.bakes + props.otherBakes > 0 ||
      (props.refused !== null && !props.rendering)),
)
const reporting = computed(() => !offering.value && (props.rendering || plan.value !== null))
const filming = computed(() => jobs.value.video?.state === 'running')

/* The one Session button, as `⌃;` while both sessions run, else on the running one. */
function openSession(): void {
  const held = render.value
  if (filming.value) {
    if (renderRunning.value) drawer.toggle()
    else drawer.openVideo()
  } else if (held?.session) drawer.openOn(collectionsOf(held), held.session.id)
}
</script>

<template>
  <!-- With a video group each group draws its own line, so the bar draws none. -->
  <div
    class="prepare-bar"
    :class="{
      running: !videos && (rendering || plan !== null),
      'prepare-bar--sized': !videos && filled !== null,
    }"
    :style="videos || filled === null ? undefined : { '--progress': `${filled * 100}%` }"
    data-render-bar
  >
    <div
      v-if="offering || reporting"
      class="prepare-bar__group"
      :class="{
        'prepare-bar__group--solo': !videos,
        'prepare-bar__group--running': videos && (rendering || plan !== null),
        'prepare-bar__group--sized': videos && filled !== null,
      }"
      :style="videos && filled !== null ? { '--progress': `${filled * 100}%` } : undefined"
    >
      <template v-if="offering">
        <span v-if="images > 0" class="prepare-bar__cells mono">
          {{ images }} {{ noun(images, 'image') }} ready to render
        </span>
        <span v-if="bakes > 0" class="prepare-bar__cells mono" data-render-bakes>
          {{ bakes }} {{ noun(bakes, 'bake') }} queued
        </span>
        <span v-if="others + otherBakes > 0" class="prepare-bar__cells mono" data-render-others>
          +{{ others + otherBakes }} in other collections
        </span>
        <span
          v-for="reason in reasons(disabled, refused)"
          :key="reason"
          class="hub__reason"
          data-render-reason
          >{{ reason }}</span
        >
        <button
          class="btn btn-primary"
          type="button"
          data-render
          :disabled="disabled !== null"
          @click="$emit('open')"
        >
          Render<KeyHint command="render" />
        </button>
      </template>
      <template v-else>
        <span class="prepare-bar__cells mono">{{ renderTotals(render) }}</span>
        <span v-if="left" class="prepare-bar__cells mono">{{ left }}</span>
      </template>
    </div>
    <slot v-if="videos" :accent="!offering" />
    <button
      v-if="filming || (reporting && render?.session)"
      class="btn btn-secondary"
      type="button"
      data-session-open
      @click="openSession"
    >
      Session<KeyHint command="drawer" />
    </button>
  </div>
</template>
