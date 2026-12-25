import { ThreeCanvas } from "@remotion/three";
import {
  AbsoluteFill,
  Composition,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";

export const MyComposition = () => {
  return (
    <Composition
      id="ThreeDemo"
      component={ThreeDemo}
      durationInFrames={90}
      fps={30}
      width={1080}
      height={1920}
    />
  );
};

// All motion comes from the frame number, so every render is identical.
const Knot: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const scale = spring({ frame, fps, config: { damping: 12 } });
  const turn = interpolate(frame, [0, durationInFrames], [0, Math.PI * 2]);

  return (
    <mesh rotation={[turn / 2, turn, 0]} scale={0.3 + 0.7 * scale}>
      <torusKnotGeometry args={[0.8, 0.28, 160, 24]} />
      <meshToonMaterial color="#ff7a45" />
    </mesh>
  );
};

export const ThreeDemo: React.FC = () => {
  const { width, height } = useVideoConfig();

  return (
    <AbsoluteFill style={{ backgroundColor: "#bfe3f5" }}>
      <ThreeCanvas
        width={width}
        height={height}
        camera={{ position: [0, 0, 6], fov: 45 }}
      >
        <ambientLight intensity={1} />
        <directionalLight position={[3, 5, 4]} intensity={2.5} />
        <Knot />
      </ThreeCanvas>
    </AbsoluteFill>
  );
};
