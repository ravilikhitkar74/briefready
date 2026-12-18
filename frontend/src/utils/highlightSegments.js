const PRIORITY = {
  contradiction: 4,
  update: 3,
  unclear: 2,
  confirmed: 1,
};

function normalizeLineEndings(text) {
  return text.replace(/\r\n?/g, '\n');
}

/**
 * Slice a string using Unicode code-point indices so offsets from Python
 * stay aligned even when the text contains emojis (surrogate pairs in JS).
 */
export function sliceByCodePoints(text, start, end) {
  if (!text) return '';
  const codePoints = Array.from(normalizeLineEndings(text));
  const safeStart = Math.max(0, start);
  const safeEnd = Math.min(codePoints.length, end);
  if (safeStart >= safeEnd) return '';
  return codePoints.slice(safeStart, safeEnd).join('');
}

export function buildHighlightSegments(rawText, items = [], contradictions = []) {
  if (!rawText) return [];

  const normalizedText = normalizeLineEndings(rawText);
  const codePoints = Array.from(normalizedText);
  const totalLen = codePoints.length;
  const spans = [];

  items.forEach((item, index) => {
    if (
      item.quote &&
      typeof item.start === 'number' &&
      typeof item.end === 'number' &&
      item.start >= 0 &&
      item.end <= totalLen &&
      item.start < item.end
    ) {
      spans.push({
        start: item.start,
        end: item.end,
        label: item.label,
        itemId: item.id || `item-${index}`,
        sourceLabel: item.source_label || null,
        sourceUnitId: item.source_unit_id || null,
        matchType: item.match_type || null,
        isUpdate: false,
      });
    }
  });

  contradictions.forEach((c, cIdx) => {
    const isUpdate = Boolean(c.is_chronological_update);
    const label = isUpdate ? 'update' : 'contradiction';

    (c.quotes || []).forEach((q, qIdx) => {
      if (
        typeof q.start === 'number' &&
        typeof q.end === 'number' &&
        q.start >= 0 &&
        q.end <= totalLen &&
        q.start < q.end
      ) {
        const fallbackLabel =
          qIdx === 0 ? c.source_a_label : qIdx === 1 ? c.source_b_label : null;
        spans.push({
          start: q.start,
          end: q.end,
          label,
          itemId: c.id || `contra-${cIdx}`,
          sourceLabel: q.source_label || fallbackLabel || null,
          sourceUnitId: q.source_unit_id || null,
          matchType: q.match_type || null,
          isUpdate,
        });
      }
    });
  });

  if (spans.length === 0) {
    return [
      {
        text: normalizedText,
        label: null,
        itemIds: [],
        start: 0,
        end: totalLen,
        sourceLabel: null,
        sourceUnitId: null,
        matchType: null,
        isUpdate: false,
      },
    ];
  }

  const points = new Set([0, totalLen]);
  spans.forEach((s) => {
    points.add(s.start);
    points.add(s.end);
  });
  const sorted = Array.from(points).sort((a, b) => a - b);

  const segments = [];
  for (let i = 0; i < sorted.length - 1; i++) {
    const segStart = sorted[i];
    const segEnd = sorted[i + 1];
    const covering = spans.filter((s) => s.start <= segStart && s.end >= segEnd);

    if (covering.length === 0) {
      segments.push({
        text: codePoints.slice(segStart, segEnd).join(''),
        label: null,
        itemIds: [],
        start: segStart,
        end: segEnd,
        sourceLabel: null,
        sourceUnitId: null,
        matchType: null,
        isUpdate: false,
      });
    } else {
      covering.sort((a, b) => (PRIORITY[b.label] || 0) - (PRIORITY[a.label] || 0));
      const primary = covering[0];
      segments.push({
        text: codePoints.slice(segStart, segEnd).join(''),
        label: primary.label,
        itemIds: Array.from(new Set(covering.map((c) => c.itemId))),
        start: segStart,
        end: segEnd,
        sourceLabel: primary.sourceLabel,
        sourceUnitId: primary.sourceUnitId,
        matchType: primary.matchType,
        isUpdate: primary.isUpdate,
      });
    }
  }

  return segments;
}