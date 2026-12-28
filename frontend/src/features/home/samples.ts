/**
 * Whether to show sample content: invented updates, notes, books, films and memories, so that the screens
 * can be seen and used before the real data behind them exists.
 *
 * Left unsaid, it is on while developing (`npm run dev`) and off in every build, so that nothing made up
 * about somebody's family can reach a public address by a build that forgot to say so. To see them in a
 * build, `VITE_SHOW_SAMPLES=true npm run build`, and to hide them while developing, `VITE_SHOW_SAMPLES=false`.
 * The Docker image says false as well. It is read each time rather than once, so a test can change it.
 */
export const showSamples = (): boolean => {
  const said = import.meta.env.VITE_SHOW_SAMPLES;
  if (said === "true") return true;
  if (said === "false") return false;
  return import.meta.env.DEV;
};
