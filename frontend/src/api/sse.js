/**
 * Parse complete Server-Sent Events from a network buffer.
 * Network chunks do not necessarily align with SSE event boundaries.
 */
export function parseSSEBuffer(buffer) {
  const normalized = buffer.replace(/\r\n/g, "\n");
  const rawEvents = normalized.split("\n\n");
  const remainder = rawEvents.pop() ?? "";
  const events = [];

  for (const rawEvent of rawEvents) {
    if (!rawEvent.trim()) continue;

    let event = "message";
    const dataLines = [];

    for (const line of rawEvent.split("\n")) {
      if (line.startsWith("event:")) {
        event = line.slice(6).trim() || "message";
      } else if (line.startsWith("data:")) {
        dataLines.push(line.slice(5).trimStart());
      }
    }

    if (!dataLines.length) continue;

    try {
      events.push({ event, data: JSON.parse(dataLines.join("\n")) });
    } catch {
      // Ignore malformed events and keep consuming the stream.
    }
  }

  return { events, remainder };
}
