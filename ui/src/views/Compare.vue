<script setup lang="ts">
import { computed, onMounted, ref, useTemplateRef } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { clipAt, comparison, imageAt, photoUrl, versionOf } from '../api'
import { imageName } from '../cells'
import RefusalPage from '../components/RefusalPage.vue'
import { useKeys } from '../composables/useKeys'
import { usePair } from '../composables/usePair'
import { isControl, plain } from '../stores/keys'
import type { CompareSide, Comparison } from '../types'
import { compareBack, together } from '../video'

/* Compare (design spec J5·9): what was picked on the left, what compare started
   from on the right, at one height, each headed by its flow, version and seed, a
   video's with its number, and nothing else. A video side plays its clip, muted:
   two start and start again together, one beside an image loops, `space` pauses
   and plays, and under *reduce motion* they stand paused. `\` swaps the sides in
   place; esc goes back to the view compare started from. */
const props = defineProps<{
  collection: string
  digest: string
  flow: string
  version: string
  seed: string
  withFlow?: string
  withVersion?: string
  withSeed?: string
}>()
const router = useRouter()
const route = useRoute()
/* A video side is named by query: `n` the one compare started from, `withN` the one picked. */
const named = (name: string): string | undefined => {
  const held = route.query[name]
  return typeof held === 'string' ? held : undefined
}
const n = named('n')
const withN = named('withN')
const pair = ref<Comparison | null>(null)
const refusal = ref<string | null>(null)
const swapped = ref(false)

/* A side is a render, or the photograph where it is null. */
const sides = computed<[string, CompareSide | null][]>(() => {
  const held = pair.value
  if (!held) return []
  const both: [string, CompareSide | null][] = [
    ['left', held.left],
    ['right', held.right],
  ]
  return swapped.value ? both.reverse() : both
})

/* The pair, as wide as the screen allows and as tall as it less the app bar, the
   page's padding and the heads; a ratio stays with its side when `\` swaps them. */
const { ratios, loaded, width } = usePair([1, 1], '100%', '(100vh - 88px)')
const at = (label: string) => (label === 'left' ? 0 : 1)

/* The render this was opened from: the address without the other side. */
const large = computed(() => ({
  collection: props.collection,
  digest: props.digest,
  flow: props.flow,
  version: props.version,
  seed: props.seed,
}))

const image = (side: CompareSide | null) =>
  side === null
    ? photoUrl(large.value)
    : imageAt({ ...large.value, flow: side.flow, version: side.version, seed: side.seed })

const clip = (side: CompareSide, k: number) =>
  clipAt({ ...large.value, flow: side.flow, version: side.version, seed: side.seed }, String(k))

const videos = computed(() => sides.value.filter(([, side]) => side !== null && side.video !== null).length)
/* The sides' element, whose videos are played together. */
const held = useTemplateRef<HTMLElement>('pairEl')
const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches
const playing = together(() => [...(held.value?.querySelectorAll('video') ?? [])], reduced)

useKeys('screen', [
  {
    id: 'play',
    keys: plain('Space'),
    label: 'play or pause',
    run: () => playing.toggle(),
    when: () => videos.value > 0 && !isControl(document.activeElement),
  },
  {
    id: 'swap',
    keys: plain('Backslash'),
    label: 'swap in place',
    run: () => (swapped.value = !swapped.value),
  },
  {
    id: 'back',
    keys: plain('Escape'),
    label: 'back',
    run: () => void router.push(compareBack(large.value, n)),
  },
])

onMounted(async () => {
  try {
    const other =
      props.withFlow && props.withVersion && props.withSeed
        ? {
            flow: props.withFlow,
            version: versionOf(props.withVersion),
            seed: props.withSeed,
            video: withN === undefined ? undefined : Number(withN),
          }
        : null
    pair.value = await comparison({ ...large.value, version: versionOf(props.version) }, other, n)
  } catch (reason) {
    refusal.value = (reason as Error).message
  }
})
</script>

<template>
  <RefusalPage v-if="refusal" :refusal="refusal" />
  <section v-else-if="pair" class="compare" data-compare-view>
    <div ref="pairEl" class="compare__sides" :style="{ width }">
      <figure
        v-for="[label, side] in sides"
        :key="label"
        class="compare__side"
        :style="{ flexGrow: ratios[at(label)] }"
        :data-side="label"
      >
        <figcaption class="section-label">{{ imageName(side) }}</figcaption>
        <video
          v-if="side !== null && side.video !== null"
          :src="clip(side, side.video)"
          :aria-label="imageName(side)"
          :loop="videos === 1"
          muted
          playsinline
          preload="auto"
          @loadedmetadata="loaded(at(label), $event)"
          @canplay="playing.ready()"
          @error="playing.ready()"
          @ended="playing.ended()"
        />
        <img v-else :src="image(side)" :alt="imageName(side)" @load="loaded(at(label), $event)" />
      </figure>
    </div>
  </section>
</template>
