export function useCopy() {
  const feedback = ref('')
  let timer: ReturnType<typeof setTimeout>
  async function copy(text: string) {
    try {
      await navigator.clipboard.writeText(text)
      feedback.value = '已复制到剪贴板'
    } catch {
      feedback.value = '复制失败，请选择文字后手动复制。'
    }
    clearTimeout(timer)
    timer = setTimeout(() => (feedback.value = ''), 3500)
  }
  onBeforeUnmount(() => clearTimeout(timer))
  return { copy, feedback }
}
