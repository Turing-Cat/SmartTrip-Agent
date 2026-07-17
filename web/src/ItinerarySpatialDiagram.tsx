import type { PlanningResponse } from './planning'

type ItinerarySpatialDiagramProps = {
  presentation: NonNullable<PlanningResponse['map_presentation']>
}

type MapPlace = NonNullable<PlanningResponse['map_presentation']>['places'][number]

type DiagramPlace = MapPlace & {
  x: number
  y: number
  longitude: number
  latitude: number
}

type LabelBox = {
  x: number
  y: number
  width: number
  height: number
}

type LaidOutPlace = DiagramPlace & {
  label: LabelBox
  labelLines: string[]
  leaderX: number
  leaderY: number
}

const width = 900
const height = 500
const nodePadding = 72
const labelWidth = 178
const labelHeight = 72
const labelMargin = 18

const motifMetadata: Record<MapPlace['motif'], { displayLabel: string; symbolLabel: string }> = {
  culture: { displayLabel: '文化地点', symbolLabel: '文化' },
  urban_landmark: { displayLabel: '城市地标', symbolLabel: '城市地标' },
  mountain: { displayLabel: '山岳地点', symbolLabel: '山岳' },
  water: { displayLabel: '水域地点', symbolLabel: '水域' },
  nature: { displayLabel: '自然地点', symbolLabel: '自然' },
  generic: { displayLabel: '通用地点', symbolLabel: '通用' },
}

export function ItinerarySpatialDiagram({ presentation }: ItinerarySpatialDiagramProps) {
  const projectedPlaces = projectPlaces(presentation.places)
  const places = layoutLabels(projectedPlaces)
  const connectorPath = sequencePath(projectedPlaces)

  return (
    <div className="spatial-diagram-frame">
      <svg
      className="spatial-diagram"
      viewBox={`0 0 ${width} ${height}`}
      role="img"
      aria-label="全程关键地点空间示意图"
      aria-describedby="spatial-diagram-description"
    >
      <title>全程关键地点空间示意图</title>
      <desc id="spatial-diagram-description">
        关键地点依次为：{places.map((place) => `${place.order}. ${place.name}`).join('；')}。
      </desc>
      <defs>
        <PlaceMotifSymbols />
        <symbol id="spatial-node-blob" viewBox="-18 -18 36 36">
          <path d="M-1 -16 C9 -17 17 -10 16 1 C15 11 8 17 -3 16 C-13 15 -18 8 -16 -3 C-14 -12 -10 -15 -1 -16 Z" />
        </symbol>
        <pattern id="paper-fleck" width="42" height="42" patternUnits="userSpaceOnUse">
          <circle cx="6" cy="9" r="1" />
          <circle cx="31" cy="27" r=".8" />
          <path d="M14 35 C18 33 20 34 23 32" />
        </pattern>
      </defs>

      <rect className="spatial-diagram-background" width={width} height={height} rx="28" />
      <rect className="spatial-paper-flecks" width={width} height={height} rx="28" fill="url(#paper-fleck)" aria-hidden="true" />
      <g className="spatial-terrain" aria-hidden="true">
        <path className="spatial-terrain-blob spatial-terrain-blob-back" d="M-38 344 C75 252 188 285 283 245 C381 203 468 124 583 143 C696 161 711 251 827 237 C883 230 926 250 949 284 L949 532 L-38 532 Z" />
        <path className="spatial-terrain-blob spatial-terrain-blob-mid" d="M-46 422 C87 343 175 386 274 353 C385 316 455 252 565 275 C676 299 730 370 839 348 C894 337 932 357 956 389 L956 535 L-46 535 Z" />
        <path className="spatial-terrain-blob spatial-terrain-blob-sun" d="M692 -34 C751 -60 833 -23 840 38 C847 99 794 137 736 118 C676 99 643 43 667 1 C674 -13 682 -25 692 -34 Z" />
      </g>
      <g className="spatial-atmosphere" aria-hidden="true">
        <path d="M-20 103 C105 40 178 139 300 78 S520 26 630 93 S810 146 930 65" />
        <path d="M-30 132 C92 68 190 162 312 106 S520 57 646 119 S826 173 942 96" />
        <path d="M38 437 C150 374 226 424 326 391 S526 335 648 397 S798 436 904 386" />
        <path className="spatial-atmosphere-water" d="M48 413 C118 390 172 439 244 417 S374 394 452 422" />
      </g>
      <g className="spatial-botanical-mark" aria-hidden="true">
        <path className="spatial-botanical-stem" d="M58 94 C69 76 78 62 93 48" />
        <path className="spatial-botanical-leaf" d="M70 75 C53 74 47 64 48 54 C61 54 71 61 70 75 Z" />
        <path className="spatial-botanical-leaf" d="M77 65 C78 49 88 40 99 40 C99 53 91 63 77 65 Z" />
      </g>
      <g className="spatial-north-mark" aria-hidden="true">
        <text x="846" y="42">北</text>
        <path d="M850 50 C840 56 839 68 850 75 C861 68 860 56 850 50 Z" />
        <path className="spatial-north-stem" d="M850 55 C849 62 849 68 850 75" />
      </g>

      {projectedPlaces.length > 1 ? (
        <>
          <path aria-hidden="true" className="spatial-connector-bed" d={connectorPath} />
          <path aria-label="地点顺序连线" className="spatial-sequence-connector" d={connectorPath} />
        </>
      ) : null}

      <g className="spatial-leader-lines" aria-hidden="true">
        {places.map((place) => (
          <path
            d={leaderPath(place)}
            key={`${place.order}-${place.name}`}
          />
        ))}
      </g>

      {places.map((place) => (
        <g
          aria-label={`第 ${place.order} 站：${place.name}`}
          className="spatial-label-card"
          data-spatial-label="true"
          key={`label-${place.order}-${place.name}`}
          transform={`translate(${place.label.x} ${place.label.y})`}
        >
          <title>{place.name}</title>
          <rect width={place.label.width} height={place.label.height} rx="20" />
          <path className="spatial-label-motif-blob" d="M10 13 C20 6 40 8 47 20 C53 33 45 49 29 51 C15 53 7 43 8 29 C8 22 8 17 10 13 Z" />
          <use
            aria-label={`${motifMetadata[place.motif].symbolLabel}地点图章`}
            className="spatial-place-motif"
            href={`#motif-${place.motif}`}
            x="12"
            y="15"
            width="34"
            height="34"
          />
          <text className="spatial-place-label" x="54" y="27">
            {place.labelLines.map((line, index) => (
              <tspan className="spatial-label-line" x="54" dy={index === 0 ? 0 : 17} key={line}>{line}</tspan>
            ))}
          </text>
          <text className="spatial-place-motif-label" x="14" y="62">{motifMetadata[place.motif].displayLabel}</text>
          <use className="spatial-label-order-badge" href="#spatial-node-blob" x="148" y="46" width="24" height="24" />
          <text className="spatial-label-order" x="160" y="62" textAnchor="middle">{place.order}</text>
        </g>
      ))}

      {places.map((place) => (
        <g className={`spatial-place-node-group${place.order === 1 ? ' spatial-place-node-group-start' : ''}${place.order === places.length ? ' spatial-place-node-group-end' : ''}`} key={`node-${place.order}-${place.name}`}>
          <circle
            aria-label={`${place.name}的空间位置`}
            className="spatial-place-node-halo"
            cx={round(place.x)}
            cy={round(place.y)}
            r="10"
          />
          <use className="spatial-place-node" href="#spatial-node-blob" x={round(place.x - 9)} y={round(place.y - 9)} width="18" height="18" />
        </g>
      ))}
      </svg>
      <ol className="spatial-mobile-key" aria-label="关键地点编号索引">
        {places.map((place) => (
          <li key={`mobile-key-${place.order}-${place.name}`}>
            <span>{place.order}</span>
            <strong>{place.name}</strong>
          </li>
        ))}
      </ol>
    </div>
  )
}

function PlaceMotifSymbols() {
  return (
    <>
      <symbol id="motif-culture" viewBox="0 0 32 32">
        <path d="M4 13 L16 5 L28 13 M7 14 H25 M9 15 V25 M15 15 V25 M21 15 V25 M6 26 H26" />
      </symbol>
      <symbol id="motif-urban_landmark" viewBox="0 0 32 32">
        <path d="M5 27 V12 H14 V27 M14 27 V6 H26 V27 M8 16 H11 M8 20 H11 M18 10 H22 M18 15 H22 M18 20 H22 M3 27 H29" />
      </symbol>
      <symbol id="motif-mountain" viewBox="0 0 32 32">
        <path d="M3 26 L12 9 L17 17 L21 11 L29 26 Z M9 15 L12 18 L15 14" />
      </symbol>
      <symbol id="motif-water" viewBox="0 0 32 32">
        <path d="M3 11 C7 7 11 15 16 11 S25 7 29 11 M3 17 C7 13 11 21 16 17 S25 13 29 17 M3 23 C7 19 11 27 16 23 S25 19 29 23" />
      </symbol>
      <symbol id="motif-nature" viewBox="0 0 32 32">
        <path d="M7 25 C6 13 13 6 26 6 C26 19 19 26 7 25 Z M8 24 C13 18 17 14 23 10 M15 17 C13 14 11 12 9 11" />
      </symbol>
      <symbol id="motif-generic" viewBox="0 0 32 32">
        <circle cx="16" cy="16" r="10" />
        <path d="M16 8 L19 14 L24 16 L19 18 L16 24 L13 18 L8 16 L13 14 Z" />
      </symbol>
    </>
  )
}

function projectPlaces(places: MapPlace[]): DiagramPlace[] {
  const parsed = places.map((place) => {
    const [longitude, latitude] = place.location.split(',').map(Number)
    return { ...place, longitude, latitude }
  })
  if (parsed.length === 1) {
    return [{ ...parsed[0], x: width / 2, y: height / 2 }]
  }

  const xValues = compressAxis(parsed.map((place) => place.longitude), nodePadding, width - nodePadding)
  const yValues = compressAxis(parsed.map((place) => place.latitude), height - nodePadding, nodePadding)
  return parsed.map((place, index) => ({
    ...place,
    x: xValues[index],
    y: yValues[index],
  }))
}

function compressAxis(values: number[], outputStart: number, outputEnd: number): number[] {
  if (values.length === 0) return []
  const sorted = [...values].sort((a, b) => a - b)
  const center = median(sorted)
  const deviations = values.map((value) => Math.abs(value - center)).sort((a, b) => a - b)
  const smallestPositive = deviations.find((value) => value > 1e-9)
  const scale = median(deviations) || smallestPositive || 1
  const transformed = values.map((value) => Math.asinh((value - center) / scale))
  const minimum = Math.min(...transformed)
  const maximum = Math.max(...transformed)
  const span = maximum - minimum
  if (span < 1e-9) return values.map(() => (outputStart + outputEnd) / 2)
  return transformed.map((value) => outputStart + ((value - minimum) / span) * (outputEnd - outputStart))
}

function median(sortedValues: number[]): number {
  const middle = Math.floor(sortedValues.length / 2)
  if (sortedValues.length % 2 === 1) return sortedValues[middle]
  return (sortedValues[middle - 1] + sortedValues[middle]) / 2
}

function layoutLabels(places: DiagramPlace[]): LaidOutPlace[] {
  const occupied: LabelBox[] = []
  const nodeBoxes = places.map((place) => ({ x: place.x - 19, y: place.y - 19, width: 38, height: 38 }))

  return places.map((place) => {
    const candidates = labelCandidates(place.x, place.y)
    const label = candidates.reduce((best, candidate, index) => {
      const score = labelScore(candidate, occupied, nodeBoxes) + index * 8
      return score < best.score ? { box: candidate, score } : best
    }, { box: candidates[0], score: Number.POSITIVE_INFINITY }).box
    occupied.push(label)
    return {
      ...place,
      label,
      labelLines: splitLabel(place.name),
      leaderX: round(clamp(place.x, label.x, label.x + label.width)),
      leaderY: round(clamp(place.y, label.y, label.y + label.height)),
    }
  })
}

function labelCandidates(x: number, y: number): LabelBox[] {
  const nearby = [
    { x: x - labelWidth / 2, y: y - 104 },
    { x: x - labelWidth / 2, y: y + 32 },
    { x: x + 30, y: y - labelHeight / 2 },
    { x: x - labelWidth - 30, y: y - labelHeight / 2 },
    { x: x + 26, y: y - labelHeight - 26 },
    { x: x - labelWidth - 26, y: y - labelHeight - 26 },
    { x: x + 26, y: y + 26 },
    { x: x - labelWidth - 26, y: y + 26 },
  ]
  const overviewGrid = Array.from({ length: 12 }, (_, index) => {
    const column = index % 4
    const row = Math.floor(index / 4)
    return {
      x: labelMargin + column * ((width - labelMargin * 2 - labelWidth) / 3),
      y: labelMargin + row * ((height - labelMargin * 2 - labelHeight) / 2),
    }
  })
  return [...nearby, ...overviewGrid].map((candidate) => ({
    x: round(clamp(candidate.x, labelMargin, width - labelMargin - labelWidth)),
    y: round(clamp(candidate.y, labelMargin, height - labelMargin - labelHeight)),
    width: labelWidth,
    height: labelHeight,
  }))
}

function labelScore(candidate: LabelBox, occupied: LabelBox[], nodes: LabelBox[]): number {
  const labelOverlap = occupied.reduce((total, box) => total + overlapArea(candidate, box), 0)
  const nodeOverlap = nodes.reduce((total, box) => total + overlapArea(candidate, box), 0)
  return labelOverlap * 20 + nodeOverlap * 5
}

function overlapArea(first: LabelBox, second: LabelBox): number {
  const overlapWidth = Math.max(0, Math.min(first.x + first.width, second.x + second.width) - Math.max(first.x, second.x))
  const overlapHeight = Math.max(0, Math.min(first.y + first.height, second.y + second.height) - Math.max(first.y, second.y))
  return overlapWidth * overlapHeight
}

function splitLabel(name: string): string[] {
  const characters = Array.from(name)
  const firstLine = characters.slice(0, 8).join('')
  const remainder = characters.slice(8)
  if (remainder.length === 0) return [firstLine]
  const secondLine = remainder.length > 8
    ? `${remainder.slice(0, 7).join('')}…`
    : remainder.join('')
  return [firstLine, secondLine]
}

function sequencePath(places: DiagramPlace[]): string {
  if (places.length < 2) return ''
  const [first, ...rest] = places
  let previous = first
  return rest.reduce((path, place) => {
    const horizontalBend = (place.x - previous.x) * 0.38
    const next = `${path} C ${round(previous.x + horizontalBend)} ${round(previous.y)}, ${round(place.x - horizontalBend)} ${round(place.y)}, ${round(place.x)} ${round(place.y)}`
    previous = place
    return next
  }, `M ${round(first.x)} ${round(first.y)}`)
}

function leaderPath(place: LaidOutPlace): string {
  const deltaX = place.leaderX - place.x
  const deltaY = place.leaderY - place.y
  const length = Math.hypot(deltaX, deltaY) || 1
  const bend = Math.min(22, length * .18) * (place.order % 2 === 0 ? -1 : 1)
  const controlX = place.x + deltaX / 2 - (deltaY / length) * bend
  const controlY = place.y + deltaY / 2 + (deltaX / length) * bend
  return `M ${round(place.x)} ${round(place.y)} Q ${round(controlX)} ${round(controlY)} ${place.leaderX} ${place.leaderY}`
}

function clamp(value: number, minimum: number, maximum: number): number {
  return Math.min(maximum, Math.max(minimum, value))
}

function round(value: number): number {
  return Math.round(value * 10) / 10
}
