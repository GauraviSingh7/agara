import "fake-indexeddb/auto";
import { cleanup } from "@testing-library/react";
import { afterEach, vi } from "vitest";
import { installMedia } from "./media";

if (typeof window !== "undefined") {
  installMedia();
  // jsdom does not scroll, and says so loudly.
  window.scrollTo = () => {};
}

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});
