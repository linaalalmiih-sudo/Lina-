import { Composition } from "remotion";
import { TitleCard } from "./TitleCard";
import { GlossAd } from "./pub/GlossAd";
import { EXPLAINER_DURATION, Explainer } from "./explainer/Explainer";
import { STORY_DURATION, Story } from "./story/Story";

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="GlossTitleCard"
        component={TitleCard}
        durationInFrames={300}
        fps={30}
        width={1080}
        height={1920}
      />
      <Composition
        id="GlossMicroclimat"
        component={GlossAd}
        durationInFrames={735}
        fps={30}
        width={1920}
        height={1080}
      />
      <Composition
        id="GlossExplainer"
        component={Explainer}
        durationInFrames={EXPLAINER_DURATION}
        fps={30}
        width={1920}
        height={1080}
      />
      <Composition
        id="GlossStory"
        component={Story}
        durationInFrames={STORY_DURATION}
        fps={30}
        width={1920}
        height={1080}
      />
    </>
  );
};
