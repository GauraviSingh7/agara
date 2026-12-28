import { afterEach, expect, test, vi } from "vitest";
import { showSamples } from "../src/features/home/samples";

afterEach(() => vi.unstubAllEnvs());

test("left unsaid, samples are shown while developing", () => {
  vi.stubEnv("VITE_SHOW_SAMPLES", undefined);
  vi.stubEnv("DEV", true);
  expect(showSamples()).toBe(true);
});

test("left unsaid, no build shows samples, so that a build that forgot cannot leak them", () => {
  vi.stubEnv("VITE_SHOW_SAMPLES", undefined);
  vi.stubEnv("DEV", false);
  vi.stubEnv("PROD", true);
  expect(showSamples()).toBe(false);
});

test("what the build says wins, either way", () => {
  vi.stubEnv("DEV", false);
  vi.stubEnv("VITE_SHOW_SAMPLES", "true");
  expect(showSamples()).toBe(true);
  vi.stubEnv("DEV", true);
  vi.stubEnv("VITE_SHOW_SAMPLES", "false");
  expect(showSamples()).toBe(false);
});

test("anything else it is told is taken as not saying", () => {
  vi.stubEnv("DEV", false);
  vi.stubEnv("VITE_SHOW_SAMPLES", "yes please");
  expect(showSamples()).toBe(false);
  vi.stubEnv("DEV", true);
  expect(showSamples()).toBe(true);
});
