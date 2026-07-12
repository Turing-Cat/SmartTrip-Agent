import { useEffect, useRef, useState } from 'react'
import type { PlanningResponse } from './planning'

type ItineraryMapProps = {
  presentation: NonNullable<PlanningResponse['map_presentation']>
}

type AmapMap = {
  add: (items: unknown[]) => void
  setFitView: (items: unknown[], immediately?: boolean, padding?: number[]) => void
  destroy: () => void
}

type AmapApi = {
  Map: new (element: HTMLElement, options: Record<string, unknown>) => AmapMap
  Marker: new (options: Record<string, unknown>) => unknown
  Polyline: new (options: Record<string, unknown>) => unknown
}

declare global {
  interface Window {
    AMap?: AmapApi
    _AMapSecurityConfig?: { serviceHost: string }
  }
}

const mapKey = import.meta.env.VITE_AMAP_MAP_KEY as string | undefined

export function ItineraryMap({ presentation }: ItineraryMapProps) {
  const containerRef = useRef<HTMLDivElement>(null)
  const mapRef = useRef<AmapMap | null>(null)
  const [state, setState] = useState<'loading' | 'ready' | 'unavailable'>('loading')
  const places = presentation.places

  useEffect(() => {
    if (!mapKey || !containerRef.current || places.length === 0) {
      setState('unavailable')
      return
    }
    let cancelled = false
    loadAmap(mapKey).then((amap) => {
      if (cancelled || !containerRef.current) return
      const map = new amap.Map(containerRef.current, { resizeEnable: true, zoom: 11, viewMode: '2D' })
      const locations = new Map(places.map((place) => [place.name, place.location]))
      const markers = places.map((place) => new amap.Marker({
        position: place.location.split(','),
        title: `${place.order}. ${place.name}`,
        label: { content: String(place.order), direction: 'top' },
      }))
      const overlays = presentation.overlays.flatMap((overlay) => {
        const geometry = overlay.geometry
          ?? [locations.get(overlay.origin_name), locations.get(overlay.destination_name)]
            .filter((location): location is string => Boolean(location))
            .join(';')
        if (!geometry.includes(';')) return []
        return [new amap.Polyline({
          path: geometry.split(';').map((point) => point.split(',')),
          strokeColor: overlay.kind === 'route_geometry' ? '#177d70' : '#6a9ba1',
          strokeStyle: overlay.kind === 'route_geometry' ? 'solid' : 'dashed',
          strokeWeight: 4,
        })]
      })
      map.add([...markers, ...overlays])
      map.setFitView(markers, false, [56, 56, 56, 56])
      mapRef.current = map
      setState('ready')
    }).catch(() => setState('unavailable'))
    return () => { cancelled = true; mapRef.current?.destroy(); mapRef.current = null }
  }, [places, presentation.overlays])

  return <div className="amap-canvas" ref={containerRef} aria-label="高德行程地图">
    {state === 'loading' ? <span>正在加载地图</span> : null}
    {state === 'unavailable' ? <span>地图暂不可用，已保留地点清单供你查看。</span> : null}
  </div>
}

function loadAmap(key: string): Promise<AmapApi> {
  if (window.AMap) return Promise.resolve(window.AMap)
  window._AMapSecurityConfig = {
    serviceHost: `${window.location.origin}/_AMapService`,
  }
  return new Promise((resolve, reject) => {
    const existing = document.querySelector<HTMLScriptElement>('script[data-amap-sdk]')
    if (existing) { existing.addEventListener('load', () => window.AMap ? resolve(window.AMap) : reject()); existing.addEventListener('error', reject); return }
    const script = document.createElement('script')
    script.dataset.amapSdk = 'true'
    script.src = `https://webapi.amap.com/maps?v=2.0&key=${encodeURIComponent(key)}`
    script.onload = () => window.AMap ? resolve(window.AMap) : reject()
    script.onerror = reject
    document.head.append(script)
  })
}
