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
    places: [{ day_number: 1, order: 1, name: '宽窄巷子', location: '104.08,30.66' }],
    overlays: [],
    omitted_activity_names: [],
  }

  render(<ItineraryMap presentation={presentation} selectedDay={null} />)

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
