<script setup lang="ts">
import { computed, nextTick, ref } from 'vue'
import { fewer, more, nearest, renders as read, set, slots, type Slot } from '../slots'
import type { ModelChoice, Renders } from '../types'

/* ④ Renders: one slot per image, each a seed or random (design spec J3). The
   slots are held here, so a seed typed into the third slot stays there while
   the draft lists it first. Review mounts this afresh for each read of the
   sheet, so the draft never moves under it. The model is a select only where
   there is a choice to make: a draft of a flow that offers several, holding
   one of them or none. */
const props = defineProps<{
  renders: Renders
  readonly: boolean
  models: ModelChoice[]
  model: string | null
}>()
const emit = defineEmits<{ change: [renders: Renders]; pick: [id: string] }>()

const chosen = computed(() => props.model ?? props.models[0]?.id ?? null)
const offered = computed(() => props.models.some((one) => one.id === chosen.value))
const picking = computed(() => !props.readonly && props.models.length > 1 && offered.value)
const named = computed(() => props.models.find((one) => one.id === chosen.value)?.label ?? chosen.value)

const held = ref<Slot[]>(slots(props.renders))
/* A refused entry, by slot: the slot keeps what was typed and says why. A new
   count moves the slots, so it clears every refusal. */
const refused = ref<Record<number, string>>({})

function change(next: Slot[]): void {
  if (next.length !== held.value.length) refused.value = {}
  held.value = next
  emit('change', read(next))
}

/* The count's `−` and `+`; `−` disabling at one image passes its focus along its row, so ④ never loses it. */
const minus = ref<HTMLButtonElement | null>(null)
const plus = ref<HTMLButtonElement | null>(null)

function less(): void {
  const had = minus.value !== null && minus.value === document.activeElement
  change(fewer(held.value))
  void nextTick(() => {
    const row = [minus.value, plus.value]
    if (had) row[nearest(row.map((one) => one?.disabled === false), 0)]?.focus()
  })
}

function type(at: number, typed: string): void {
  const next = set(held.value, at, typed)
  if (typeof next === 'string') {
    refused.value = { ...refused.value, [at]: next }
    return
  }
  const { [at]: _, ...rest } = refused.value
  refused.value = rest
  change(next)
}

const draws = computed(() => {
  const { count, seeds } = props.renders
  const images = `${count} image${count === 1 ? '' : 's'}`
  const drawn = count - seeds.length
  if (seeds.length === 0) return `${images} · random seed${count === 1 ? '' : 's'}`
  const listed = `seed${seeds.length === 1 ? '' : 's'} ${seeds.join(', ')}`
  return drawn > 0 ? `${images} · ${listed} + ${drawn} random` : `${images} · ${listed}`
})
</script>

<template>
  <section class="renders-block" tabindex="-1">
    <span class="section-label">④ Renders</span>
    <div v-if="named !== null" class="renders-block__model mono">
      <span class="renders-block__label">model</span>
      <select
        v-if="picking"
        class="input mono"
        aria-label="model"
        data-model
        @change="emit('pick', ($event.target as HTMLSelectElement).value)"
      >
        <option v-for="one in models" :key="one.id" :value="one.id" :selected="one.id === chosen">
          {{ one.label }}
        </option>
      </select>
      <span v-else>{{ named }}</span>
    </div>
    <div class="renders-block__count mono">
      <span class="renders-block__label">images</span>
      <button
        v-if="!readonly"
        ref="minus"
        class="btn btn-secondary renders-block__step"
        type="button"
        aria-label="fewer"
        data-renders-step
        :disabled="held.length <= 1"
        @click="less"
      >
        −
      </button>
      <span class="renders-block__value" data-renders-value>{{ held.length }}</span>
      <button
        v-if="!readonly"
        ref="plus"
        class="btn btn-secondary renders-block__step"
        type="button"
        aria-label="more"
        data-renders-step
        @click="change(more(held))"
      >
        +
      </button>
    </div>
    <ol class="renders-block__slots">
      <li v-for="(slot, at) in held" :key="at" class="renders-block__slot">
        <span class="renders-block__label mono">{{ at + 1 }}</span>
        <span v-if="readonly" class="mono">{{ slot ?? 'random' }}</span>
        <input
          v-else
          class="input mono renders-block__seed"
          inputmode="numeric"
          placeholder="random"
          :aria-label="`seed of image ${at + 1}`"
          :value="slot ?? ''"
          data-slot
          @input="type(at, ($event.target as HTMLInputElement).value)"
        />
        <span v-if="refused[at]" class="renders-block__refusal mono"
          ><span class="refusal__mark" />{{ refused[at] }}</span
        >
      </li>
    </ol>
    <p class="section-label renders-block__draws">The next render draws {{ draws }}</p>
  </section>
</template>
