<script setup lang="ts">
import { ref, useTemplateRef } from 'vue'

/* A made video's player: the clip over its still, muted and looped, and a chip reading what
   it was last asked to do, `playing` or `paused`. The chip and a click on the clip flip it, as
   `toggle` does for the view's `space`. Under *reduce motion* it opens paused. */
defineProps<{ src: string; poster: string; label: string }>()

const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches
// why: what was asked, not the media's events, so the chip holds where a clip cannot decode
const wanted = ref(!reduced)
const player = useTemplateRef<HTMLVideoElement>('player')

function toggle(): void {
  wanted.value = !wanted.value
  if (wanted.value) player.value?.play().catch(() => {})
  else player.value?.pause()
}

defineExpose({ toggle })
</script>

<template>
  <video
    ref="player"
    :src="src"
    :poster="poster"
    :aria-label="label"
    muted
    loop
    playsinline
    preload="auto"
    :autoplay="!reduced"
    @click="toggle"
  />
  <button class="player__chip mono" type="button" data-chip @click="toggle">
    {{ wanted ? 'playing' : 'paused' }}
  </button>
</template>
