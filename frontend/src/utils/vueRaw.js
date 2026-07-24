import { markRaw } from 'vue'

export function safeMarkRaw(value) {
  return value == null ? null : markRaw(value)
}
