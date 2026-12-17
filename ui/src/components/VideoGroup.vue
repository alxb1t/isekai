<script setup lang="ts">
import { computed } from 'vue'
import { storeToRefs } from 'pinia'
import { progress } from '../bars'
import { useCollectionStore } from '../stores/collection'
import { useLiveStore } from '../stores/live'
import { videoCounts } from '../videoSession'
import { noun } from '../words'
import KeyHint from './KeyHint.vue'

/* The hub bar's video group (ui spec *The shell shows both sessions*), after the render's:
   the videos queued here and in other collections with *Make videos*, or, while a video
   session runs, its totals under its own line. `accent` is whether the bar's Render
   leaves the accent to it. */
defineProps<{ accent: boolean }>()

const store = useCollectionStore()
const live = useLiveStore()
const { videoOffer } = storeToRefs(store)
const { jobs } = storeToRefs(live)
const { videoTotals } = live
const running = computed(() => (jobs.value.video?.state === 'running' ? jobs.value.video : null))
/* The videos reported over the videos asked; null draws no line. */
const filled = computed(() => {
  const session = running.value?.session
  return session ? progress({ done: videoCounts(session).reported, of: session.of }) : null
})
</script>

<template>
  <div
    class="prepare-bar__group"
    :class="{ 'prepare-bar__group--running prepare-bar__group--sized': filled !== null }"
    :style="filled === null ? undefined : { '--progress': `${filled * 100}%` }"
    data-video-group
  >
    <span v-if="running" class="prepare-bar__cells mono">{{ videoTotals(running) }}</span>
    <template v-else>
      <span v-if="videoOffer.queued > 0" class="prepare-bar__cells mono">
        {{ videoOffer.queued }} {{ noun(videoOffer.queued, 'video') }} queued
      </span>
      <span v-if="videoOffer.others > 0" class="prepare-bar__cells mono">
        {{
          videoOffer.queued > 0
            ? `+${videoOffer.others} in other collections`
            : `${videoOffer.others} ${noun(videoOffer.others, 'video')} queued in other collections`
        }}
      </span>
      <span v-if="videoOffer.disabled" class="hub__reason" data-video-reason>{{
        videoOffer.disabled
      }}</span>
      <button
        class="btn"
        :class="accent ? 'btn-primary' : 'btn-secondary'"
        type="button"
        data-make-videos
        :disabled="videoOffer.disabled !== null"
        @click="store.openVideoDialog()"
      >
        Make videos<KeyHint command="videos" />
      </button>
    </template>
  </div>
</template>
