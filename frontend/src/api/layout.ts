export type LayoutPane = "chat" | "citations";

export type LayoutWidths = {
  chat: number;
  citations: number;
};

export const DEFAULT_LAYOUT_WIDTHS: LayoutWidths = {
  chat: 360,
  citations: 320,
};

const WIDTH_LIMITS: Record<LayoutPane, { min: number; max: number }> = {
  chat: { min: 260, max: 560 },
  citations: { min: 240, max: 520 },
};

export function clampLayoutWidth(pane: LayoutPane, width: number): number {
  const limits = WIDTH_LIMITS[pane];
  return Math.min(limits.max, Math.max(limits.min, Math.round(width)));
}

export function resizeLayoutPane(
  widths: LayoutWidths,
  pane: LayoutPane,
  deltaX: number,
): LayoutWidths {
  const direction = pane === "chat" ? 1 : -1;
  return {
    ...widths,
    [pane]: clampLayoutWidth(pane, widths[pane] + deltaX * direction),
  };
}

export function normalizeLayoutWidths(widths: Partial<LayoutWidths> | null | undefined): LayoutWidths {
  return {
    chat: clampLayoutWidth("chat", widths?.chat ?? DEFAULT_LAYOUT_WIDTHS.chat),
    citations: clampLayoutWidth("citations", widths?.citations ?? DEFAULT_LAYOUT_WIDTHS.citations),
  };
}
