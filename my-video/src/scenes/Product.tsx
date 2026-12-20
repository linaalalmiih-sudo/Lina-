import {
  Easing,
  Img,
  Interactive,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";

const ProductInner = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  return (
    <>
      <Img
        name="Packshot"
        src={staticFile("packshot-satin.jpg")}
        style={{
          position: "absolute",
          top: 0,
          left: 0,
          width: 1080,
          height: 1620,
          objectFit: "cover",
          transformOrigin: "50% 30%",
          scale: interpolate(frame, [0, 3.5 * fps], [1, 1.08], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
          }),
        }}
      />
      <div
        style={{
          position: "absolute",
          left: 0,
          right: 0,
          top: 1150,
          bottom: 0,
          background: "linear-gradient(to bottom, rgba(26,15,10,0) 0%, #1A0F0A 45%)",
        }}
      />
      <div
        style={{
          position: "absolute",
          left: 80,
          right: 80,
          bottom: 130,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
        }}
      >
        <Interactive.Div
          name="72H claim"
          style={{
            fontFamily: "Montserrat",
            fontWeight: 600,
            fontSize: 120,
            letterSpacing: 6,
            color: "#D9A94E",
            opacity: interpolate(frame, [0.5 * fps, 1.1 * fps], [0, 1], {
              extrapolateLeft: "clamp",
              extrapolateRight: "clamp",
            }),
            scale: interpolate(frame, [0.5 * fps, 1.3 * fps], [0.8, 1], {
              extrapolateLeft: "clamp",
              extrapolateRight: "clamp",
              easing: Easing.spring({ damping: 200 }),
              output: "perceptual-scale",
            }),
          }}
        >
          JUSQU'À 72H
        </Interactive.Div>
        <Interactive.Div
          name="Benefits"
          style={{
            marginTop: 18,
            fontFamily: "Montserrat",
            fontWeight: 400,
            fontSize: 46,
            letterSpacing: 3,
            color: "#F3E3C3",
            opacity: interpolate(frame, [1.1 * fps, 1.7 * fps], [0, 1], {
              extrapolateLeft: "clamp",
              extrapolateRight: "clamp",
            }),
            translate: interpolate(frame, [1.1 * fps, 1.8 * fps], ["0px 30px", "0px 0px"], {
              extrapolateLeft: "clamp",
              extrapolateRight: "clamp",
              easing: Easing.bezier(0.16, 1, 0.3, 1),
            }),
          }}
        >
          ANTI-FRISOTTIS · ANTI-HUMIDITÉ
        </Interactive.Div>
      </div>
    </>
  );
};

export const Product = Interactive.create({
  Component: ProductInner,
  layout: "absolute-fill",
  schema: {
    ...Interactive.backgroundSchema,
  },
});
