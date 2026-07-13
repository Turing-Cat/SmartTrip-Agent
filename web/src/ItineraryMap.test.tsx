import { cleanup, render, waitFor } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import type { PlanningResponse } from './planning'

afterEach(() => {
  cleanup()
  vi.unstubAllEnvs()
  vi.resetModules()
  document.querySelectorAll('script[data-amap-sdk]').forEach((script) => script.remove())
  delete window.AMap
  delete window._AMapSecurityConfig
})

test('configures the same-origin Amap security proxy before loading the SDK', async () => {
  vi.stubEnv('VITE_AMAP_MAP_KEY', 'browser-map-key')
  const { ItineraryMap } = await import('./ItineraryMap')
  const presentation: NonNullable<PlanningResponse['map_presentation']> = {
    places: [{ day_number: 1, order: 1, name: '宽窄巷子', location: '104.08,30.66', motif: 'culture' }],
    overlays: [],
    omitted_activity_names: [],
  }

  render(<ItineraryMap presentation={presentation} />)

  await waitFor(() => {
    expect(window._AMapSecurityConfig).toEqual({
      serviceHost: `${window.location.origin}/_AMapService`,
    })
  })
  expect(document.querySelector('script[data-amap-sdk]')).toHaveAttribute(
    'src',
    'https://webapi.amap.com/maps?v=2.0&key=browser-map-key',
  )
})

test('renders every major place and connects the trip overview', async () => {
  vi.stubEnv('VITE_AMAP_MAP_KEY', 'browser-map-key')
  const add = vi.fn()
  const setFitView = vi.fn()
  const markerOptions: Array<Record<string, unknown>> = []
  const polylineOptions: Array<Record<string, unknown>> = []
  class FakeMap {
    add = add
    setFitView = setFitView
    destroy = vi.fn()
  }
  class FakeMarker {
    constructor(options: Record<string, unknown>) { markerOptions.push(options) }
  }
  class FakePolyline {
    constructor(options: Record<string, unknown>) { polylineOptions.push(options) }
  }
  window.AMap = { Map: FakeMap, Marker: FakeMarker, Polyline: FakePolyline }
  const { ItineraryMap } = await import('./ItineraryMap')
  const presentation: NonNullable<PlanningResponse['map_presentation']> = {
    places: [
      { day_number: 1, order: 1, name: '成都博物馆', location: '104.06,30.67', motif: 'culture' },
      { day_number: 3, order: 2, name: '成都大熊猫繁育研究基地', location: '104.15,30.74', motif: 'nature' },
    ],
    overlays: [{ day_number: 3, origin_name: '成都博物馆', destination_name: '成都大熊猫繁育研究基地', geometry: null, kind: 'position_relation' }],
    omitted_activity_names: [],
  }

  render(<ItineraryMap presentation={presentation} />)

  await waitFor(() => expect(add).toHaveBeenCalledOnce())
  expect(markerOptions).toHaveLength(2)
  expect(polylineOptions).toEqual([
    expect.objectContaining({
      path: [['104.06', '30.67'], ['104.15', '30.74']],
      strokeStyle: 'dashed',
    }),
  ])
  expect(setFitView).toHaveBeenCalledOnce()
})
