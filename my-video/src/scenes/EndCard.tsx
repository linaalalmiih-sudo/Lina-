import {
  Easing,
  Img,
  Interactive,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";

const EndCardInner = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  return (
    <>
      <Img
        name="Logo"
        src={staticFile("logo-fr.png")}
        style={{
          width: 620,
          height: 620,
          opacity: interpolate(frame, [0, 0.5 * fps], [0, 1], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
          }),
          scale: interpolate(frame, [0, 1 * fps], [0.6, 1], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
            easing: Easing.spring({ damping: 14 }),
            output: "perceptual-scale",
          }),
        }}
      />
      <Interactive.Div
        name="Product name"
        style={{
          marginTop: 80,
          fontFamily: "Montserrat",
          fontWeight: 600,
          fontSize: 96,
          letterSpacing: 14,
          color: "#F3E3C3",
          opacity: interpolate(frame, [0.6 * fps, 1.2 * fps], [0, 1], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
          }),
          translate: interpolate(frame, [0.6 * fps, 1.3 * fps], ["0px 40px", "0px 0px"], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
            easing: Easing.bezier(0.16, 1, 0.3, 1),
          }),
        }}
      >
        MIRROR 72H
      </Interactive.Div>
      <Interactive.Div
        name="Website"
        style={{
          marginTop: 36,
          fontFamily: "Montserrat",
          fontWeight: 400,
          fontSize: 48,
          letterSpacing: 4,
          color: "#D9A94E",
          opacity: interpolate(frame, [1.1 * fps, 1.7 * fps], [0, 1], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
          }),
        }}
      >
        www.glossbyk.com
      </Interactive.Div>
    </>
  );
};

export const EndCard = Interactive.create({
  Component: EndCardInner,
  layout: "absolute-fill",
  schema: {
    ...Interactive.backgroundSchema,
  },
});
