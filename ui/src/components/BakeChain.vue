<script setup lang="ts">
import { computed } from 'vue'
import { type ChainRow, chainRows } from '../bakes'
import type { Bake, ListedVideo } from '../types'
import { videoLabel, viewTo } from '../video'

/* A render's chain (design spec J5·2): the render first, its videos, then each bake of its
   seed by number with its videos under it, one level further in for each image it descends
   through. The shown row is framed. A baked bake's row, and every video's but a damaged one's,
   open their large view; any other none. `k` is the shown bake's number and `n` the video's,
   neither on the render's own view. */
const props = defineProps<{
  bakes: readonly Bake[]
  videos: readonly ListedVideo[]
  k?: string
  n?: string
  params: { collection: string; digest: string; flow: string; version: string; seed: string }
}>()

const rows = computed(() => chainRows(props.bakes, props.videos))

const own = computed(() => props.k === undefined && props.n === undefined)
const shown = (row: ChainRow) => String(row.k) === (row.kind === 'bake' ? props.k : props.n)

const clock = (at: number) => new Date(at * 1000).toLocaleTimeString('en-GB', { hour12: false })
</script>

<template>
  <ol class="chain" aria-label="the render, its bakes and videos" data-chain>
    <li class="chain__row" :class="{ 'chain__row--shown': own }" :aria-current="own">
      <span v-if="own" class="chain__label mono">the render · seed {{ params.seed }}</span>
      <RouterLink v-else class="chain__label chain__link mono" :to="{ name: 'render', params }"
        >the render · seed {{ params.seed }}</RouterLink
      >
    </li>
    <li
      v-for="row in rows"
      :key="`${row.kind}-${row.k}`"
      class="chain__row"
      :class="{ 'chain__row--shown': shown(row) }"
      :style="{ '--depth': row.depth + 1 }"
      :aria-current="shown(row)"
      :data-bake="row.kind === 'bake' ? row.k : undefined"
      :data-video="row.kind === 'video' ? row.k : undefined"
    >
      <span class="chain__step" aria-hidden="true">↳</span>
      <template v-if="row.kind === 'video'">
        <RouterLink v-if="row.state !== 'damaged'" class="chain__label chain__link mono" :to="viewTo(params, row)!">{{
          videoLabel(row)
        }}</RouterLink>
        <span v-else class="chain__label mono" :title="row.refusal ?? ''">{{ videoLabel(row) }}</span>
      </template>
      <RouterLink v-else-if="row.state === 'baked'" class="chain__label chain__link mono" :to="viewTo(params, row)!"
        >edit {{ row.k }} · baked {{ clock(row.baked_at ?? 0) }}</RouterLink
      >
      <span v-else-if="row.state === 'queued'" class="chain__label mono"
        >edit {{ row.k }} · queued, waits for the next session</span
      >
      <span v-else class="chain__label mono" :title="row.reason ?? ''"
        >edit {{ row.k }} · damaged<template v-if="row.reason"> · {{ row.reason }}</template></span
      >
    </li>
  </ol>
</template>
