import type { PlanningResponse } from './planning'

type ItinerarySpatialDiagramProps = {
  presentation: NonNullable<PlanningResponse['map_presentation']>
}

type DiagramPlace = NonNullable<PlanningResponse['map_presentation']>['places'][number] & {
  x: number
  y: number
}

const width = 800
const height = 360
const padding = 72
const motifLabels = {
  culture: '文化地点',
  urban_landmark: '城市地标',
  mountain: '山岳地点',
  water: '水域地点',
  nature: '自然地点',
  generic: '关键地点',
} as const

export function ItinerarySpatialDiagram({ presentation }: ItinerarySpatialDiagramProps) {
  const places = projectPlaces(presentation.places)
  const connectorPoints = places.map((place) => `${place.x},${place.y}`).join(' ')

  return (
    <svg
      className="spatial-diagram"
      viewBox={`0 0 ${width} ${height}`}
      role="img"
      aria-label="全程关键地点空间示意图"
    >
      <title>全程关键地点空间示意图</title>
      <rect className="spatial-diagram-background" width={width} height={height} rx="22" />
      {places.length > 1 ? (
        <polyline aria-label="地点顺序连线" className="spatial-sequence-connector" points={connectorPoints} />
      ) : null}
      {places.map((place, index) => {
        const labelAbove = index % 2 === 0
        const labelY = place.y + (labelAbove ? -26 : 38)
        return (
          <g className="spatial-place" data-motif={place.motif} key={`${place.order}-${place.name}`}>
            <title>{place.name}</title>
            <circle className="spatial-place-node" cx={place.x} cy={place.y} r="15" />
            <text className="spatial-place-order" x={place.x} y={place.y + 4} textAnchor="middle">
              {place.order}
            </text>
            <text className="spatial-place-label" x={place.x} y={labelY} textAnchor="middle">
              {place.name}
            </text>
            {places.length === 1 ? (
              <text className="spatial-place-motif-label" x={place.x} y={place.y + 50} textAnchor="middle">
                {motifLabels[place.motif]}
              </text>
            ) : null}
          </g>
        )
      })}
    </svg>
  )
}

function projectPlaces(
  places: NonNullable<PlanningResponse['map_presentation']>['places'],
): DiagramPlace[] {
  const parsed = places.map((place) => {
    const [longitude, latitude] = place.location.split(',').map(Number)
    return { ...place, longitude, latitude }
  })
  const longitudes = parsed.map((place) => place.longitude)
  const latitudes = parsed.map((place) => place.latitude)
  const minLongitude = Math.min(...longitudes)
  const maxLongitude = Math.max(...longitudes)
  const minLatitude = Math.min(...latitudes)
  const maxLatitude = Math.max(...latitudes)
  const longitudeSpan = maxLongitude - minLongitude || 1
  const latitudeSpan = maxLatitude - minLatitude || 1

  if (parsed.length === 1) {
    return [{ ...parsed[0], x: width / 2, y: height / 2 }]
  }

  return parsed.map((place) => ({
    ...place,
    x: padding + ((place.longitude - minLongitude) / longitudeSpan) * (width - padding * 2),
    y: padding + ((maxLatitude - place.latitude) / latitudeSpan) * (height - padding * 2),
  }))
}
