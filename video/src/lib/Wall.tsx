import { AbsoluteFill, Img, staticFile } from "remotion";

/** The room every graphic scene happens in: a plaster wall with window light, by night or by day. */
export const Wall = ({ day }: { day?: boolean }) => (
  <AbsoluteFill><Img src={staticFile(day ? "wall-light.jpg" : "wall-dark.jpg")} style={{ width: "100%", height: "100%", objectFit: "cover" }} /></AbsoluteFill>
);
