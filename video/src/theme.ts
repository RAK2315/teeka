import { continueRender, delayRender, Easing, staticFile } from "remotion";

// Teeka's own fonts and colours (frontend/src/index.css). Rendering waits until the font files are in.
const FONTS = [
  ["Fraunces", "fraunces-latin-600", "600"],
  ["Public Sans", "public-sans-latin-400", "400"],
  ["Public Sans", "public-sans-latin-600", "600"],
  ["Mukta", "mukta-devanagari-600", "600"],
] as const;
const fontsReady = delayRender("fonts");
void Promise.all(
  FONTS.map(async ([family, file, weight]) => document.fonts.add(await new FontFace(family, `url(${staticFile(`fonts/${file}-normal.woff2`)})`, { weight }).load())),
).then(() => continueRender(fontsReady));

export const display = "Fraunces, Mukta";
export const sans = "'Public Sans', Mukta";

export const c = {
  paper: "#f4f1ea",
  ink: "#1c1a17",
  ink2: "#4a453d", // supporting text: strong contrast, never faint grey
  alarm: "#c8372d",
  calm: "#2f6f4e",
  panelText: "#f4f1ea",
};

export const FPS = 30;
export const W = 1920;
export const H = 1080;

export const ease = {
  out: Easing.bezier(0.22, 1, 0.36, 1), // entrances, spotlights, captions
  soft: Easing.bezier(0.33, 0, 0.15, 1), // longer moves: cursor glide, scrolls
  in: Easing.bezier(0.5, 0, 0.75, 0), // short exits
};
