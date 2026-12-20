import { Track, useVideoConfig } from "remotion";
import "./fonts";
import { EndCard } from "./scenes/EndCard";
import { Product } from "./scenes/Product";
import { Tagline } from "./scenes/Tagline";

export const TitleCard = () => {
  const { fps } = useVideoConfig();

  return (
    <Track name="Scenes">
      <Tagline
        name="Tagline"
        durationInFrames={3.5 * fps}
        style={{
          background: "radial-gradient(circle at 50% 40%, #4A2A1C 0%, #1A0F0A 75%)",
          flexDirection: "column",
          justifyContent: "center",
          alignItems: "center",
          textAlign: "center",
        }}
      />
      <Product
        name="Product"
        from={3.5 * fps}
        durationInFrames={3.5 * fps}
        style={{
          backgroundColor: "#1A0F0A",
          flexDirection: "column",
          textAlign: "center",
        }}
      />
      <EndCard
        name="End card"
        from={7 * fps}
        durationInFrames={3 * fps}
        style={{
          background: "radial-gradient(circle at 50% 45%, #4A2A1C 0%, #1A0F0A 70%)",
          flexDirection: "column",
          justifyContent: "center",
          alignItems: "center",
          textAlign: "center",
        }}
      />
    </Track>
  );
};
