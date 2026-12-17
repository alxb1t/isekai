import { onMounted, onUnmounted } from 'vue'
import { storeToRefs } from 'pinia'
import { useCollectionStore } from '../stores/collection'
import { shifted } from '../stores/keys'
import { useKeys } from './useKeys'

/* The hub's video session (design spec J10·10): `⇧V` opens the video dialog over the
   videos queued in any collection, and leaving the hub closes it, as it does Render's. */
export function useHubVideo() {
  const store = useCollectionStore()
  const { videoDialog } = storeToRefs(store)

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

  return { videoDialog, closeVideos: () => store.closeVideoDialog() }
}
