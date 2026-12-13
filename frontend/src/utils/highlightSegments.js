const PRIORITY = { contradiction: 3, unclear: 2, confirmed: 1 };

export function buildHighlightSegments(rawText, items = [], contradictions = []) {
  if (!rawText) return [];

  const spans = [];

  items.forEach((item, index) => {
    if (
      item.quote &&
      typeof item.start === 'number' &&
      typeof item.end === 'number' &&
      item.start >= 0 &&
      item.end <= rawText.length &&
      item.start < item.end
    ) {
      spans.push({
        start: item.start,
        end: item.end,
        label: item.label,
        itemId: item.id || `item-${index}`,
      });
    }
  });

  contradictions.forEach((c, cIdx) => {
    (c.quotes || []).forEach((q) => {
      if (typeof q.start === 'number' && typeof q.end === 'number' && q.start >= 0 && q.start < q.end) {
        spans.push({
          start: q.start,
          end: q.end,
          label: 'contradiction',
          itemId: c.id || `contra-${cIdx}`,
        });
      }
    });
  });

  if (spans.length === 0) {
    return [{ text: rawText, label: null, itemIds: [] }];
  }

  const points = new Set([0, rawText.length]);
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
      segments.push({ text: rawText.slice(segStart, segEnd), label: null, itemIds: [] });
    } else {
      covering.sort((a, b) => (PRIORITY[b.label] || 0) - (PRIORITY[a.label] || 0));
      segments.push({
        text: rawText.slice(segStart, segEnd),
        label: covering[0].label,
        itemIds: covering.map((c) => c.itemId),
      });
    }
  }

  return segments;
}