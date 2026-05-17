export type AgentEvent = {
  event: string;
  data: any;
};

export function splitSseBuffer(chunk: string, previousBuffer: string): { blocks: string[]; buffer: string } {
  const normalized = (previousBuffer + chunk).replace(/\r\n/g, "\n");
  const lines = normalized.split("\n\n");
  return {
    blocks: lines.slice(0, -1),
    buffer: lines.at(-1) ?? "",
  };
}

export function parseSseBlock(block: string): AgentEvent | null {
  let event = "message";
  const dataLines: string[] = [];
  for (const line of block.split("\n")) {
    if (line.startsWith("event:")) event = line.slice(6).trim();
    else if (line.startsWith("data:")) dataLines.push(line.slice(5).trim());
  }
  if (!dataLines.length) return null;
  try {
    return { event, data: JSON.parse(dataLines.join("\n")) };
  } catch {
    return { event, data: dataLines.join("\n") };
  }
}
