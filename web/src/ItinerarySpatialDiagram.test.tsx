import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, expect, test } from 'vitest'
import { ItinerarySpatialDiagram } from './ItinerarySpatialDiagram'
import type { PlanningResponse } from './planning'

afterEach(cleanup)

type Presentation = NonNullable<PlanningResponse['map_presentation']>
type Place = Presentation['places'][number]

const motifs: Place['motif'][] = [
  'culture',
  'urban_landmark',
  'mountain',
  'water',
  'nature',
  'generic',
]

function presentation(places: Place[]): Presentation {
  return {
    places,
    overlays: [{
      day_number: 1,
      origin_name: '不应进入图形',
      destination_name: '不应进入图形',
      geometry: '999,999;888,888',
      kind: 'route_geometry',
    }],
    omitted_activity_names: [],
  }
}

function place(
  order: number,
  name: string,
  location: string,
  motif: Place['motif'] = 'generic',
): Place {
  return { day_number: order, order, name, location, motif }
}

test('diagram renders all controlled motifs, global numbering, and one non-route connector', () => {
  const places = motifs.map((motif, index) => (
    place(index + 1, `地点 ${index + 1}`, `${104 + index * 0.03},${30.6 + index * 0.02}`, motif)
  ))

  const { container } = render(<ItinerarySpatialDiagram presentation={presentation(places)} />)

  for (const label of ['文化', '城市地标', '山岳', '水域', '自然', '通用']) {
    expect(screen.getByLabelText(`${label}地点图章`)).toBeInTheDocument()
  }
  for (let order = 1; order <= places.length; order += 1) {
    expect(screen.getAllByText(String(order)).length).toBeGreaterThanOrEqual(1)
  }
  const connector = screen.getByLabelText('地点顺序连线')
  expect(connector).not.toHaveAttribute('marker-end')
  expect(container.querySelectorAll('[aria-label="地点顺序连线"]')).toHaveLength(1)
  expect(container.innerHTML).not.toContain('999,999')
})

test('projection preserves compass direction and gives a geographic cluster readable space', () => {
  const compassPlaces = [
    place(1, '西侧地点', '100,30'),
    place(2, '东侧地点', '110,30'),
    place(3, '北侧地点', '105,35'),
    place(4, '南侧地点', '105,25'),
  ]

  const compass = render(<ItinerarySpatialDiagram presentation={presentation(compassPlaces)} />)

  const position = (name: string) => {
    const node = screen.getByLabelText(`${name}的空间位置`)
    return { x: Number(node.getAttribute('cx')), y: Number(node.getAttribute('cy')) }
  }
  expect(position('西侧地点').x).toBeLessThan(position('东侧地点').x)
  expect(position('北侧地点').y).toBeLessThan(position('南侧地点').y)
  compass.unmount()

  render(<ItinerarySpatialDiagram presentation={presentation([
    place(1, '聚集地点甲', '104,30.1'),
    place(2, '聚集地点乙', '104.02,30.11'),
    place(3, '远方离群点', '116.4,39.9'),
  ])} />)
  expect(position('聚集地点乙').x - position('聚集地点甲').x).toBeGreaterThan(20)
})

test('label layout is deterministic, avoids identical placements, and keeps full long names accessible', () => {
  const places = [
    place(1, '成都大熊猫繁育研究基地月亮产房区域', '104.080,30.660', 'nature'),
    place(2, '四川博物院', '104.081,30.661', 'culture'),
    place(3, '杜甫草堂', '104.082,30.662', 'culture'),
    place(4, '金沙遗址博物馆', '104.083,30.663', 'culture'),
  ]

  const first = render(<ItinerarySpatialDiagram presentation={presentation(places)} />)
  const firstMarkup = first.container.querySelector('svg')?.outerHTML
  const renderedLabels = Array.from(first.container.querySelectorAll<SVGGElement>('[data-spatial-label]'))
  const transforms = renderedLabels.map((label) => label.getAttribute('transform'))
  const longLabel = screen.getByLabelText('第 1 站：成都大熊猫繁育研究基地月亮产房区域')
  expect(new Set(transforms).size).toBe(transforms.length)
  const boxes = renderedLabels.map((label) => {
    const [, x, y] = label.getAttribute('transform')?.match(/translate\(([-\d.]+) ([-\d.]+)\)/) ?? []
    const background = label.querySelector('rect')
    return {
      x: Number(x),
      y: Number(y),
      width: Number(background?.getAttribute('width')),
      height: Number(background?.getAttribute('height')),
    }
  })
  for (let firstIndex = 0; firstIndex < boxes.length; firstIndex += 1) {
    for (let secondIndex = firstIndex + 1; secondIndex < boxes.length; secondIndex += 1) {
      const firstBox = boxes[firstIndex]
      const secondBox = boxes[secondIndex]
      const overlaps = firstBox.x < secondBox.x + secondBox.width
        && firstBox.x + firstBox.width > secondBox.x
        && firstBox.y < secondBox.y + secondBox.height
        && firstBox.y + firstBox.height > secondBox.y
      expect(overlaps).toBe(false)
    }
  }
  expect(longLabel.querySelectorAll('.spatial-label-line').length).toBeLessThanOrEqual(2)
  expect(longLabel.textContent).toContain('…')
  expect(longLabel.querySelector('title')).toHaveTextContent('成都大熊猫繁育研究基地月亮产房区域')

  first.unmount()
  const second = render(<ItinerarySpatialDiagram presentation={presentation(places)} />)
  expect(second.container.querySelector('svg')?.outerHTML).toBe(firstMarkup)
})
