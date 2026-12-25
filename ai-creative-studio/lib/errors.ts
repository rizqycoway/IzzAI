export type Bilingual = { ms: string; en: string };

/** An error that is safe to show. Anything else reaches the client as a generic 500. */
export class AppError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    readonly text: Bilingual,
    readonly extra?: Record<string, unknown>,
  ) {
    super(text.en);
  }
}

export const notFound = () =>
  new AppError(404, "not_found", { ms: "Item ini tidak dijumpai. Mungkin ia telah dipadam.", en: "This item wasn't found. It may have been deleted." });
export const badRequest = (ms: string, en: string, extra?: Record<string, unknown>) => new AppError(400, "invalid", { ms, en }, extra);
