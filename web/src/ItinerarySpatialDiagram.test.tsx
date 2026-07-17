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

test('diagram renders all controlled motifs, global numbering, and one non-route Sequence Connector', () => {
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
  expect(container.querySelector('.spatial-connector-bed')).toBeInTheDocument()
  expect(container.querySelectorAll('.spatial-terrain-blob')).toHaveLength(3)
  expect(container.querySelector('.spatial-botanical-mark')).toBeInTheDocument()
  expect(container.querySelectorAll('.spatial-label-order')).toHaveLength(places.length)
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

test('clustered labels keep full long names accessible while visible text stays within two lines', () => {
  const places = [
    place(1, '成都大熊猫繁育研究基地月亮产房区域', '104.080,30.660', 'nature'),
    place(2, '四川博物院', '104.081,30.661', 'culture'),
    place(3, '杜甫草堂', '104.082,30.662', 'culture'),
    place(4, '金沙遗址博物馆', '104.083,30.663', 'culture'),
  ]

  render(<ItinerarySpatialDiagram presentation={presentation(places)} />)
  const longLabel = screen.getByLabelText('第 1 站：成都大熊猫繁育研究基地月亮产房区域')
  expect(screen.getByRole('img', { name: '全程关键地点空间示意图' })).toHaveAccessibleDescription(
    expect.stringContaining('1. 成都大熊猫繁育研究基地月亮产房区域'),
  )
  expect(longLabel.querySelectorAll('.spatial-label-line').length).toBeLessThanOrEqual(2)
  expect(longLabel.textContent).toContain('…')
  expect(longLabel.querySelector('title')).toHaveTextContent('成都大熊猫繁育研究基地月亮产房区域')
})

test('nine clustered and outlying places keep their visible journal cards separate', () => {
  const places = [
    place(1, '成都大熊猫繁育研究基地月亮产房区域', '104.145,30.734', 'nature'),
    place(2, '金沙遗址博物馆', '104.013,30.681', 'culture'),
    place(3, '四川博物院', '104.034,30.660', 'culture'),
    place(4, '天府国际金融中心双塔城市观景区域', '104.064,30.657', 'urban_landmark'),
    place(5, '青城山', '103.570,30.905', 'mountain'),
    place(6, '都江堰水利工程景区', '103.619,31.002', 'water'),
    place(7, '人民公园', '104.055,30.657', 'nature'),
    place(8, '东郊记忆艺术区', '104.124,30.673', 'generic'),
    place(9, '远方地理参照点', '116.397,39.908', 'urban_landmark'),
  ]

  const { container } = render(<ItinerarySpatialDiagram presentation={presentation(places)} />)
  const boxes = Array.from(container.querySelectorAll<SVGGElement>('[data-spatial-label="true"]')).map((label) => {
    const translation = label.getAttribute('transform')?.match(/translate\(([-\d.]+) ([-\d.]+)\)/)
    const card = label.querySelector('rect')
    if (!translation || !card) throw new Error('label card is missing deterministic geometry')
    return {
      x: Number(translation[1]),
      y: Number(translation[2]),
      width: Number(card.getAttribute('width')),
      height: Number(card.getAttribute('height')),
    }
  })

  for (let index = 0; index < boxes.length; index += 1) {
    for (let other = index + 1; other < boxes.length; other += 1) {
      expect(overlap(boxes[index], boxes[other])).toBe(0)
    }
  }
  for (const halo of container.querySelectorAll('.spatial-place-node-halo')) {
    expect(Number(halo.getAttribute('r'))).toBeLessThanOrEqual(10)
  }
})

function overlap(first: { x: number; y: number; width: number; height: number }, second: { x: number; y: number; width: number; height: number }) {
  const width = Math.max(0, Math.min(first.x + first.width, second.x + second.width) - Math.max(first.x, second.x))
  const height = Math.max(0, Math.min(first.y + first.height, second.y + second.height) - Math.max(first.y, second.y))
  return width * height
}
