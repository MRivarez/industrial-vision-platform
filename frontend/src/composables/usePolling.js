import { ref, onUnmounted } from 'vue'

/**
 * 轮询定时器管理
 * @param {Function} callback - 轮询回调
 * @param {number} interval - 间隔毫秒
 * @returns {{ start, stop, isRunning }}
 */
export function usePolling(callback, interval = 3000) {
  const isRunning = ref(false)
  let timer = null

  const start = () => {
    if (timer) return
    isRunning.value = true
    timer = setInterval(async () => {
      try {
        await callback()
      } catch (e) {
        console.error('[Polling] error:', e)
      }
    }, interval)
  }

  const stop = () => {
    if (timer) {
      clearInterval(timer)
      timer = null
    }
    isRunning.value = false
  }

  onUnmounted(stop)

  return { start, stop, isRunning }
}
