<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { onBeforeRouteLeave, onBeforeRouteUpdate, useRoute, useRouter } from 'vue-router'
import { bakeAt, imageAt, queueVideo, versionOf, videoDetail, videoOffer } from '../api'
import KeyHint from '../components/KeyHint.vue'
import LeaveDialog from '../components/LeaveDialog.vue'
import RefusalPage from '../components/RefusalPage.vue'
import { useKeys } from '../composables/useKeys'
import type { Ask } from '../leave'
import { modded, plain, shifted } from '../stores/keys'
import {
  type Screen,
  asked,
  backTo,
  chosen,
  composed,
  leaveAsk,
  leaveGuard,
  lengthened,
  motionGroups,
  mostSeconds,
  opened,
  reseeded,
  shapeLine,
  shownPrompt,
  stepped,
  typed,
} from '../video'

/* The make-a-video screen of a render, or of its bake `k` (design spec J10): the still, each
   recipe's motions, the chosen motion's prompt, the seed, the seconds and the clip's shape. `j` `k`
   `↑` `↓` choose a motion, `-` `=` take a second off or add one, ⇧R brings its composed prompt
   back, ⇧N draws a seed, Mod+↵ queues and esc goes back to the still. Leaving with an edited prompt asks first.
   With `?from=<n>` it is *Make another*: filled from video `n`, and esc goes back to its view. */
const props = defineProps<{
  collection: string
  digest: string
  flow: string
  version: string
  seed: string
  k?: string
}>()
const router = useRouter()
const route = useRoute()
/* The video the screen is filled from, read once: the screen is mounted for one address. */
const from = typeof route.query.from === 'string' ? route.query.from : undefined

const held = ref<Screen | null>(null)
/* Why the screen cannot open, and why a press on it was refused. */
const refusal = ref<string | null>(null)
const refused = ref<string | null>(null)
const sending = ref(false)

const place = computed(() => ({
  collection: props.collection,
  digest: props.digest,
  flow: props.flow,
  version: versionOf(props.version),
  seed: props.seed,
}))
const edit = computed(() => (props.k === undefined ? null : Number(props.k)))
const media = computed(() => (edit.value === null ? imageAt(place.value) : bakeAt(place.value, edit.value)))

/* Where *Back* and esc go. */
const source = computed(() => backTo(props, from))

/* *Queue* leaves with no question, and its answer, come after the screen is left, moves no one. */
let queued = false
let gone = false
const asking = ref<Ask | null>(null)
const guard = leaveGuard(
  () => (queued ? null : leaveAsk(held.value)),
  (ask) => (asking.value = ask),
)
onBeforeRouteLeave(guard.leaving)
onBeforeRouteUpdate(guard.leaving)

function change(to: (screen: Screen) => Screen): void {
  if (held.value) held.value = to(held.value)
}

async function newSeed(): Promise<void> {
  refused.value = null
  try {
    const fresh = await videoOffer(place.value, edit.value)
    change((screen) => reseeded(screen, fresh))
  } catch (reason) {
    refused.value = (reason as Error).message
  }
}

async function queue(): Promise<void> {
  if (held.value === null || sending.value) return
  sending.value = true
  refused.value = null
  try {
    const made = await queueVideo(place.value, asked(held.value, edit.value))
    queued = true
    const { collection, digest, flow, version, seed } = props
    const params = { collection, digest, flow, version, seed, n: String(made.k) }
    if (!gone) await router.push({ name: 'video', params })
  } catch (reason) {
    refused.value = (reason as Error).message
  } finally {
    sending.value = false
  }
}

/* The screen's keys wait while the Leave dialog is open: it answers its own. */
const free = () => asking.value === null
const ready = () => free() && held.value !== null

useKeys('screen', [
  {
    id: 'previous-motion',
    keys: plain('KeyK', 'ArrowUp'),
    label: 'previous motion',
    run: () => change((screen) => stepped(screen, -1)),
    when: ready,
  },
  {
    id: 'next-motion',
    keys: plain('KeyJ', 'ArrowDown'),
    label: 'next motion',
    run: () => change((screen) => stepped(screen, 1)),
    when: ready,
  },
  {
    id: 'compose',
    keys: [shifted('KeyR')],
    label: 'use the composed prompt',
    run: () => change(composed),
    when: ready,
  },
  {
    id: 'fewer-seconds',
    keys: plain('Minus'),
    label: 'a second less',
    run: () => change((screen) => lengthened(screen, -1)),
    when: ready,
  },
  {
    id: 'more-seconds',
    keys: plain('Equal'),
    label: 'a second more',
    run: () => change((screen) => lengthened(screen, 1)),
    when: ready,
  },
  { id: 'new-seed', keys: [shifted('KeyN')], label: 'new seed', run: () => void newSeed(), when: ready },
  { id: 'queue', keys: [modded('Enter')], label: 'queue', run: () => void queue(), inField: true, when: ready },
  { id: 'back', keys: plain('Escape'), label: 'back', run: () => void router.push(source.value), when: free },
])

onMounted(async () => {
  try {
    const offer = await videoOffer(place.value, edit.value)
    held.value = opened(offer, from === undefined ? undefined : await videoDetail(place.value, from))
  } catch (reason) {
    refusal.value = (reason as Error).message
  }
})
onUnmounted(() => (gone = true))
</script>

<template>
  <RefusalPage v-if="refusal" :refusal="refusal" />
  <section v-else-if="held" class="large">
    <div class="large__media">
      <img :src="media" :alt="k === undefined ? `seed ${seed}` : `edit ${k} of seed ${seed}`" />
    </div>
    <aside class="large__sheet video" data-make-video>
      <span class="section-label">
        make a video · {{ flow }} · {{ version }} · seed {{ seed
        }}<template v-if="k !== undefined"> · edit {{ k }}</template>
      </span>
      <div class="video__motions" role="group" aria-label="motion">
        <span class="section-label">motions <KeyHint command="next-motion" /><KeyHint command="previous-motion" /></span>
        <div
          v-for="group in motionGroups(held.offer)"
          :key="group.label"
          class="video__motions"
          role="group"
          :aria-label="group.label"
        >
          <span class="section-label">{{ group.label }}</span>
          <button
            v-for="motion in group.motions"
            :key="motion"
            class="btn btn-secondary video__motion"
            :class="{ 'video__motion--on': motion === held.motion }"
            type="button"
            :aria-pressed="motion === held.motion"
            @click="change((screen) => chosen(screen, motion))"
          >
            {{ motion }}
          </button>
        </div>
      </div>
      <textarea
        class="input video__prompt"
        aria-label="prompt"
        data-prompt
        :value="shownPrompt(held)"
        @input="change((screen) => typed(screen, ($event.target as HTMLTextAreaElement).value))"
      />
      <button
        v-if="held.motion in held.edits"
        class="btn btn-secondary video__control"
        type="button"
        data-composed
        @click="change(composed)"
      >
        Use the composed prompt<KeyHint command="compose" />
      </button>
      <div class="video__row">
        <span class="mono video__seed" data-seed>seed {{ held.seed }}</span>
        <button class="btn btn-secondary video__control" type="button" data-new-seed @click="newSeed">
          New seed<KeyHint command="new-seed" />
        </button>
      </div>
      <div class="video__row">
        <span class="mono video__seconds" data-seconds>seconds {{ held.seconds }}</span>
        <button
          class="btn btn-secondary video__control"
          type="button"
          aria-label="a second less"
          data-seconds-less
          :disabled="held.seconds <= held.offer.least"
          @click="change((screen) => lengthened(screen, -1))"
        >
          −<KeyHint command="fewer-seconds" />
        </button>
        <button
          class="btn btn-secondary video__control"
          type="button"
          aria-label="a second more"
          data-seconds-more
          :disabled="held.seconds >= mostSeconds(held)"
          @click="change((screen) => lengthened(screen, 1))"
        >
          +<KeyHint command="more-seconds" />
        </button>
      </div>
      <span class="large__head mono" data-clip>{{ shapeLine(held) }}</span>
      <p v-if="refused" class="large__refusal"><span class="refusal__mark" />{{ refused }}</p>
      <div class="video__row">
        <button class="btn btn-primary" type="button" data-queue @click="queue">
          Queue<KeyHint command="queue" />
        </button>
        <RouterLink class="btn btn-secondary" :to="source">Back<KeyHint command="back" /></RouterLink>
      </div>
    </aside>
    <LeaveDialog
      v-if="asking"
      heading="Leave the video?"
      :ask="asking"
      @stay="guard.answer(false)"
      @leave="guard.answer(true)"
    />
  </section>
</template>
