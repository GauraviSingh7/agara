/** A square of about 5 square km, which is all that may leave the phone. */
const RESOLUTION = 7;

/**
 * Where the phone is, only as a map cell. It asks once, never watches, and the position itself is
 * never kept, logged or sent. Call it only from a tap.
 */
export async function roughCell(): Promise<string> {
  const { coords } = await new Promise<GeolocationPosition>((resolve, reject) => {
    if (!navigator.geolocation) throw new Error("This phone can't say where it is.");
    navigator.geolocation.getCurrentPosition(resolve, reject, {
      timeout: 10_000,
      maximumAge: 60_000,
    });
  });
  // Loaded only now, so that nobody else downloads it.
  const { latLngToCell } = await import("h3-js");
  return latLngToCell(coords.latitude, coords.longitude, RESOLUTION);
}
