import type { ContentSegment } from "./types";

/**
 * Split a message string into segments of text and chart specs.
 * Chart blocks are delimited by ~~~chart ... ~~~ or ```chart ... ```
 */
export function parseContent(content: string): ContentSegment[] {
  const segments: ContentSegment[] = [];
  const chartRegex = /(?:~~~|```)chart\s*\n([\s\S]*?)(?:~~~|```)/g;
  let lastIndex = 0;
  let match: RegExpExecArray | null;

  while ((match = chartRegex.exec(content)) !== null) {
    if (match.index > lastIndex) {
      const text = content.slice(lastIndex, match.index).trim();
      if (text) segments.push({ type: "text", value: text });
    }
    try {
      const spec = JSON.parse(match[1].trim());
      segments.push({ type: "chart", value: spec });
    } catch {
      segments.push({
        type: "text",
        value: "```\n" + match[1].trim() + "\n```",
      });
    }
    lastIndex = match.index + match[0].length;
  }

  if (lastIndex < content.length) {
    const text = content.slice(lastIndex).trim();
    if (text) segments.push({ type: "text", value: text });
  }

  if (segments.length === 0) {
    segments.push({ type: "text", value: content });
  }

  return segments;
}

/** Strip chart blocks from content for compact history payloads. */
export function stripCharts(content: string, maxLen = 600): string {
  return content
    .replace(/(?:~~~|```)chart\s*\n[\s\S]*?(?:~~~|```)/g, "[chart]")
    .slice(0, maxLen);
}
