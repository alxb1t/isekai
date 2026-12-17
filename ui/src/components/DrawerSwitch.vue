<script setup lang="ts">
import { computed } from 'vue'
import { storeToRefs } from 'pinia'
import { lasted } from '../sessions'
import { type DrawerKind, useDrawerStore } from '../stores/drawer'
import { clock, useLiveStore } from '../stores/live'
import KeyHint from './KeyHint.vue'

/* The session drawer's switch, in each drawer's head while a render and a video session
   both run: each one's clock, the shown one marked, and `⇧G` and `⇧V`, which the drawer
   declares from `drawer.switches` (0210 design D24). */
const drawer = useDrawerStore()
const live = useLiveStore()
const { kind, both } = storeToRefs(drawer)
const { jobs, activeRender, now } = storeToRefs(live)

const since = (started: string | undefined) =>
  clock(started ? (lasted(started, null, true, now.value) ?? 0) : 0)
const sessions = computed<{ kind: DrawerKind; command: string; clock: string }[]>(() => [
  { kind: 'render', command: 'show-render', clock: since(activeRender.value?.started) },
  { kind: 'video', command: 'show-video', clock: since(jobs.value.video?.session?.started) },
])
</script>

<template>
  <nav v-if="both" class="drawer__switch mono" aria-label="the running sessions" data-drawer-switch>
    <template v-for="(one, at) in sessions" :key="one.kind">
      <span v-if="at" class="drawer__rule">│</span>
      <button
        type="button"
        class="drawer__session"
        :class="{ 'drawer__session--shown': kind === one.kind }"
        :aria-current="kind === one.kind || undefined"
        :data-switch="one.kind"
        @click="kind = one.kind"
      >
        {{ one.kind }} ● {{ one.clock }}<KeyHint :command="one.command" />
      </button>
    </template>
  </nav>
</template>
