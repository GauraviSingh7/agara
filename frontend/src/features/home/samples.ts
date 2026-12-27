/**
 * Whether to show sample content: invented updates, free times, notes, books, films and memories, so
 * that the screens can be seen and used before the real data behind them exists.
 *
 * It is on unless the build says otherwise: `VITE_SHOW_SAMPLES=false npm run build`. The Docker image
 * says so, so a public address never shows anybody something made up about their own family. It is
 * read each time rather than once, so a test can change it.
 */
export const showSamples = (): boolean => import.meta.env.VITE_SHOW_SAMPLES !== "false";
