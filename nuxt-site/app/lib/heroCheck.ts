// Whether the home page's little game (lib/heroGame.ts) should start by
// itself, wait to be asked, or not be offered. Kept apart from the game so a
// visitor who only gets the picture never downloads three.js.
export function canPlay(): 'yes' | 'ask' | 'no' {
  let gl: WebGL2RenderingContext | null = null
  try {
    gl = document.createElement('canvas').getContext('webgl2')
  } catch { /* no WebGL */ }
  if (!gl) return 'no'
  const ext = gl.getExtension('WEBGL_debug_renderer_info')
  const gpu = ext ? String(gl.getParameter(ext.UNMASKED_RENDERER_WEBGL)) : ''
  gl.getExtension('WEBGL_lose_context')?.loseContext()
  const nav = navigator as Navigator & { deviceMemory?: number, connection?: { saveData?: boolean, effectiveType?: string } }
  const slow = /swiftshader|llvmpipe|softpipe|software|basic render/i.test(gpu)
    || (nav.deviceMemory ?? 8) <= 2
    || !!nav.connection?.saveData || /2g|^3g/.test(nav.connection?.effectiveType ?? '')
  return slow || matchMedia('(prefers-reduced-motion: reduce)').matches ? 'ask' : 'yes'
}
