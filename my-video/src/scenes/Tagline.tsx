import {
  Easing,
  Interactive,
  interpolate,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";

const TaglineInner = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  return (
    <>
      <Interactive.Div
        name="Line 1"
        style={{
          fontFamily: "Playfair Display",
          fontStyle: "italic",
          fontWeight: 500,
          fontSize: 150,
          lineHeight: 1.1,
          color: "#F3E3C3",
          opacity: interpolate(frame, [0, 0.6 * fps], [0, 1], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
          }),
          translate: interpolate(frame, [0, 0.8 * fps], ["0px 60px", "0px 0px"], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
            easing: Easing.bezier(0.16, 1, 0.3, 1),
          }),
        }}
      >
        La météo
      </Interactive.Div>
      <Interactive.Div
        name="Line 2"
        style={{
          fontFamily: "Playfair Display",
          fontStyle: "italic",
          fontWeight: 500,
          fontSize: 150,
          lineHeight: 1.1,
          color: "#F3E3C3",
          opacity: interpolate(frame, [0.4 * fps, 1 * fps], [0, 1], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
          }),
          translate: interpolate(frame, [0.4 * fps, 1.2 * fps], ["0px 60px", "0px 0px"], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
            easing: Easing.bezier(0.16, 1, 0.3, 1),
          }),
        }}
      >
        n'a plus
      </Interactive.Div>
      <Interactive.Div
        name="Line 3"
        style={{
          fontFamily: "Playfair Display",
          fontStyle: "italic",
          fontWeight: 500,
          fontSize: 150,
          lineHeight: 1.1,
          color: "#D9A94E",
          opacity: interpolate(frame, [0.8 * fps, 1.4 * fps], [0, 1], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
          }),
          translate: interpolate(frame, [0.8 * fps, 1.6 * fps], ["0px 60px", "0px 0px"], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
            easing: Easing.bezier(0.16, 1, 0.3, 1),
          }),
        }}
      >
        le dernier mot.
      </Interactive.Div>
      <Interactive.Div
        name="Gold rule"
        style={{
          marginTop: 70,
          height: 4,
          width: 520,
          backgroundColor: "#D9A94E",
          scale: interpolate(frame, [1.4 * fps, 2.4 * fps], ["0 1", "1 1"], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
            easing: Easing.bezier(0.65, 0, 0.35, 1),
          }),
        }}
      />
    </>
  );
};

export const Tagline = Interactive.create({
  Component: TaglineInner,
  layout: "absolute-fill",
  schema: {
    ...Interactive.backgroundSchema,
  },
});
