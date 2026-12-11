/** YouTube-Erkennung (seiten.md, Videodetailseite): Hosts youtube.com, www./m.youtube.com, youtu.be */
const HOSTS = new Set(['youtube.com', 'www.youtube.com', 'm.youtube.com', 'youtu.be'])
const ID = /^[A-Za-z0-9_-]{6,}$/

/** Video-ID aus einem YouTube-Link oder null (andere Plattform bzw. keine ID erkennbar) */
export function youtubeId(link: string): string | null {
  let url: URL
  try {
    url = new URL(link)
  } catch {
    return null
  }
  if (!HOSTS.has(url.hostname.toLowerCase())) return null
  let id: string | null
  if (url.hostname.toLowerCase() === 'youtu.be') {
    id = url.pathname.split('/')[1] ?? null
  } else {
    const [, first, second] = url.pathname.split('/')
    id = first === 'watch' ? url.searchParams.get('v') : ['embed', 'shorts', 'live', 'v'].includes(first) ? second : null
  }
  return id && ID.test(id) ? id : null
}

export const youtubeThumbnail = (id: string) => `https://i.ytimg.com/vi/${id}/mqdefault.jpg`
export const youtubeEmbed = (id: string) => `https://www.youtube-nocookie.com/embed/${id}`
