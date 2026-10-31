"""Deterministic geometry-only routing with exact fixed-point distance costs."""
from fractions import Fraction
import heapq

import numpy as np
from scipy import ndimage as ndi

BLUE = (0, 0, 255)
WHITE = (255, 255, 255)


def neighbors(point, width, height):
    x, y = point
    return [(xx, yy) for xx, yy in ((x-1, y), (x+1, y), (x, y-1), (x, y+1))
            if 0 <= xx < width and 0 <= yy < height]


def squared_distance(point, reference):
    """Squared distance in integer reference units, exact even beyond int64."""
    px, py = map(int, point)
    best = None
    segments = zip(reference[:-1], reference[1:]) if reference.ndim == 2 else reference
    for a, b in segments:
        ax, ay = map(int, a); bx, by = map(int, b)
        dx, dy = bx-ax, by-ay; vx, vy = px-ax, py-ay
        length = dx*dx+dy*dy; dot = vx*dx+vy*dy
        if not length or dot <= 0:
            value = Fraction(vx*vx+vy*vy)
        elif dot >= length:
            value = Fraction((px-bx)**2+(py-by)**2)
        else:
            value = Fraction((vx*dy-vy*dx)**2, length)
        if best is None or value < best:
            best = value
    if best is None:
        raise ValueError('Reference needs at least two vertices')
    return best


def distance_field(reference, box, units, cost_scale, squared_weight, cap):
    x1, y1, x2, y2 = box
    cost = np.zeros((y2-y1, x2-x1), dtype='int64')
    within = np.zeros(cost.shape, bool)
    distances = []
    for y in range(y1, y2):
        for x in range(x1, x2):
            distance = squared_distance((x*units, y*units), reference)
            cost[y-y1, x-x1] = cost_scale+round(distance*squared_weight*cost_scale/(units*units))
            within[y-y1, x-x1] = distance <= cap*cap*units*units
            distances.append(distance)
    return cost, within, distances


def component_path(features, anchor):
    height, width = features.shape[:2]
    river = (np.all(features == BLUE, axis=2) | np.all(features == (0, 255, 255), axis=2)
             | np.all(features == WHITE, axis=2))
    anchor = tuple(anchor)
    if tuple(features[anchor[1], anchor[0]]) != WHITE:
        raise ValueError('Pinned native source anchor is not white')
    group, pending = {anchor}, [anchor]
    while pending:
        for q in neighbors(pending.pop(), width, height):
            if river[q[1], q[0]] and q not in group:
                group.add(q); pending.append(q)
    graph = {p: [q for q in neighbors(p, width, height) if q in group] for p in group}
    if (any(len(v) > 2 for v in graph.values()) or len(graph[anchor]) != 1
            or sum(len(v) == 1 for v in graph.values()) != 2
            or sum(tuple(features[y, x]) == WHITE for x, y in group) != 1):
        raise ValueError('Pilot requires one unbranched component with one endpoint source anchor')
    path, previous, point = [], None, anchor
    while point is not None:
        path.append(point)
        following = [q for q in graph[point] if q != previous]
        previous, point = point, following[0] if following else None
    if len(path) != len(group):
        raise ValueError('Component path does not cover the whole native graph')
    return path


def shortest_path(start, end, allowed, cost, box):
    x1, y1, x2, y2 = box
    total, parent, queue = {start: 0}, {start: None}, [(0, start)]
    while queue:
        value, point = heapq.heappop(queue)
        if value != total[point]:
            continue
        if point == end:
            break
        x, y = point
        for q in neighbors(point, x2, y2):
            xx, yy = q
            if not (x1 <= xx < x2 and y1 <= yy < y2 and allowed[yy-y1, xx-x1]):
                continue
            new = value+int(cost[y-y1, x-x1])+int(cost[yy-y1, xx-x1])
            if new < total.get(q, float('inf')):
                total[q] = new; parent[q] = point; heapq.heappush(queue, (new, q))
    if end not in parent:
        raise ValueError('No route satisfies the unchanged land/marker/feature/reference constraints')
    path, point = [], end
    while point is not None:
        path.append(point); point = parent[point]
    return path[::-1]


def reroute(features, regions, path, box, cost, within, extra_anchors=(), preserve_original_blue=False):
    output = features.copy()
    land = ~np.all(regions == (41, 140, 233), axis=2)
    markers = np.all(regions == 0, axis=2) | np.all(regions == 255, axis=2)
    protected = ndi.binary_dilation(markers, structure=np.ones((3, 3), bool))
    anchors = [i for i, (x, y) in enumerate(path)
               if i in (0, len(path)-1) or tuple(features[y, x]) != BLUE or markers[y, x] or i in extra_anchors]
    x1, y1, x2, y2 = box
    if any(not (x1 <= x < x2 and y1 <= y < y2) for x, y in path):
        raise ValueError('Native component is outside the pinned review box')
    routes = []
    for first, last in zip(anchors[:-1], anchors[1:]):
        if last-first <= 1:
            continue
        old = path[first:last+1]; start, end = old[0], old[-1]
        cut = set(old[1:-1])
        if any(tuple(output[y, x]) != BLUE for x, y in cut):
            raise ValueError('Only blue interior pixels may be replaced')
        retained = np.any(output != 0, axis=2)
        for x, y in cut | {start, end}:
            retained[y, x] = False
        forbidden = ndi.binary_dilation(retained, structure=np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], bool))
        sl = (slice(y1, y2), slice(x1, x2))
        allowed = land[sl] & ~forbidden[sl] & within
        # Existing blue pixels may remain near a marker; no new blue may enter
        # the marker buffer. Every marker's own feature pixel stays exact.
        allowed &= ~protected[sl] | np.all(output[sl] == BLUE, axis=2)
        if preserve_original_blue:
            # Existing qualified blue pixels may remain in place to retain a
            # reference bend. This exemption never admits a new blue pixel.
            for x, y in cut:
                allowed[y-y1, x-x1] = land[y, x]
        for x, y in (start, end):
            if not land[y, x]:
                raise ValueError('A retained endpoint is not native land')
            allowed[y-y1, x-x1] = True
        new = shortest_path(start, end, allowed, cost, box)
        for x, y in cut:
            output[y, x] = (0, 0, 0)
        for x, y in new[1:-1]:
            if output[y, x].any():
                raise ValueError('New blue path would overwrite a retained feature')
            output[y, x] = BLUE
        routes.append({'old_path': [list(p) for p in old], 'new_path': [list(p) for p in new],
                       'old_indices': [first, last]})
    return output, routes


def reroute_with_coverage(features, regions, path, box, cost, within, reference, units, secondary_references=()):
    """Keep sampled primary-curve coverage at least as close as original C06.

    Every exact source sample must have a nonincreasing squared distance to the
    result. If a shortcut loses coverage, freeze the closest original edge and
    reroute. Each iteration retains at least one additional original vertex.
    All added blue pixels still obey every reference/marker/feature constraint.
    """
    from coverage_review import bounded_reference_samples, path_distances
    points = bounded_reference_samples(reference, box, units, 50000)
    reference_counts = [len(points)]
    if secondary_references:
        combined = set(points)
        for secondary in secondary_references:
            samples = bounded_reference_samples(secondary, box, units, 50000)
            reference_counts.append(len(samples)); combined.update(samples)
        points = sorted(combined)
    old = path_distances(points, path, units)
    native = np.asarray(path, dtype='int64')*units
    extra, held = set(), []
    for _ in range(len(path)+1):
        output, runs = reroute(features, regions, path, box, cost, within, extra, True)
        after_path = component_path(output, path[0])
        new = path_distances(points, after_path, units)
        changes = [b-a for a, b in zip(old, new)]
        index = max(range(len(points)), key=lambda i: changes[i])
        if changes[index] <= 0:
            receipt = {'sample_points_microtiles': [list(p) for p in points],
                'before_squared_fixed_units': list(map(str, old)), 'after_squared_fixed_units': list(map(str, new)),
                'sampling_cover_bound_fixed_units': 40000, 'exact_pointwise_nonworsening': True,
                'retained_original_edges': held}
            if secondary_references:
                receipt['separate_reference_sample_counts'] = reference_counts
            return output, runs, receipt
        edge = min(range(len(path)-1), key=lambda i:
                   squared_distance(points[index], native[i:i+2]))
        additions = {edge, edge+1}-extra
        if not additions:
            raise ValueError('Frozen original edge unexpectedly loses source coverage')
        extra.update(additions)
        held.append({'old_edge_indices': [edge, edge+1], 'old_edge_image_xy': [list(p) for p in path[edge:edge+2]],
                     'regression_source_sample_microtiles': list(points[index])})
    raise ValueError('Coverage anchoring exceeded the finite original-vertex bound')
