import { useEffect, useState } from "react";
import { Composition, continueRender, delayRender } from "remotion";
import { TOTAL, Video } from "./Video";
import { HEAD, MONO, UI } from "./lib/core";

const Loaded: React.FC = () => {
  const [ready, setReady] = useState(false);
  const [handle] = useState(() => delayRender("fonts"));
  useEffect(() => {
    const sample = "ДҮКЕН Әәғқңөұүһі Abc 123 ₸";
    Promise.all([`800 40px ${HEAD}`, `600 40px ${HEAD}`, `500 40px ${UI}`, `700 40px ${UI}`, `500 40px ${MONO}`].map((f) => document.fonts.load(f, sample)))
      .then(() => { setReady(true); continueRender(handle); });
  }, [handle]);
  return ready ? <Video /> : null;
};

export const RemotionRoot: React.FC = () => (
  <Composition id="AiAgents" component={Loaded} durationInFrames={Math.round(TOTAL * 60)} fps={60} width={1920} height={1080} />
);
