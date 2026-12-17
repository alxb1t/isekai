import { computed, onMounted, onUnmounted } from 'vue'
import { storeToRefs } from 'pinia'
import { useCollectionStore } from '../stores/collection'
import { shifted } from '../stores/keys'
import { useLiveStore } from '../stores/live'
import type { JobSlot } from '../types'
import type { VideoRunOffer } from '../wireVideo'
import { useKeys } from './useKeys'

/** Return whether the hub's bar holds a video group: a video is queued in some
    collection, or a video session runs. */
export function holdsVideos(offer: VideoRunOffer, slot: JobSlot | null): boolean {
  return slot?.state === 'running' || offer.queued + offer.others > 0
}

/* The hub's video session (design spec J10·10): `⇧V` opens the video dialog over the
   videos queued in any collection, and leaving the hub closes it, as it does Render's.
   `videoBar` is whether its bar holds the video group. */
export function useHubVideo() {
  const store = useCollectionStore()
  const { videoDialog, videoOffer } = storeToRefs(store)
  const { jobs } = storeToRefs(useLiveStore())
  const videoBar = computed(() => holdsVideos(videoOffer.value, jobs.value.video))

  useKeys('screen', [
    {
      id: 'videos',
      keys: [shifted('KeyV')],
      label: 'make videos',
      run: () => store.openVideoDialog(),
    },
  ])

  onMounted(() => void store.checkVideos())
  onUnmounted(() => {
    if (videoDialog.value) store.closeVideoDialog()
  })

  return { videoDialog, videoBar, closeVideos: () => store.closeVideoDialog() }
}
