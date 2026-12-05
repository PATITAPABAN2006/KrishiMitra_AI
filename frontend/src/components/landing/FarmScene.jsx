import { Component, useEffect, useMemo, useRef, useState } from "react";
import * as THREE from "three";
import { Canvas, useFrame, useThree } from "@react-three/fiber";

function supportsWebGL() {
  try {
    const canvas = document.createElement("canvas");
    return Boolean(
      window.WebGLRenderingContext &&
        (canvas.getContext("webgl2") || canvas.getContext("webgl"))
    );
  } catch {
    return false;
  }
}

class SceneErrorBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false };
  }

  static getDerivedStateFromError() {
    return { hasError: true };
  }

  render() {
    if (this.state.hasError) {
      return this.props.fallback;
    }
    return this.props.children;
  }
}

/* Custom GLSL Atmospheric Sky Dome: Deep Emerald Dusk -> Molten Sunrise Gold */
function SunriseSkyDome() {
  const skyMaterial = useMemo(() => {
    return new THREE.ShaderMaterial({
      side: THREE.BackSide,
      depthWrite: false,
      uniforms: {
        uTopColor: { value: new THREE.Color("#061712") },
        uMidColor: { value: new THREE.Color("#133c2e") },
        uHorizonColor: { value: new THREE.Color("#d97706") },
        uGlowColor: { value: new THREE.Color("#fde68a") },
        uSunDir: { value: new THREE.Vector3(-0.22, 0.14, -0.96).normalize() },
      },
      vertexShader: `
        varying vec3 vWorldPosition;
        void main() {
          vec4 worldPosition = modelMatrix * vec4(position, 1.0);
          vWorldPosition = worldPosition.xyz;
          gl_Position = projectionMatrix * viewMatrix * worldPosition;
        }
      `,
      fragmentShader: `
        uniform vec3 uTopColor;
        uniform vec3 uMidColor;
        uniform vec3 uHorizonColor;
        uniform vec3 uGlowColor;
        uniform vec3 uSunDir;
        varying vec3 vWorldPosition;

        void main() {
          vec3 dir = normalize(vWorldPosition);
          float h = clamp(dir.y * 1.35 + 0.15, 0.0, 1.0);

          vec3 sky = mix(uHorizonColor, uMidColor, smoothstep(0.0, 0.38, h));
          sky = mix(sky, uTopColor, smoothstep(0.32, 0.95, h));

          float sunAmount = max(dot(dir, uSunDir), 0.0);
          sky += uHorizonColor * pow(sunAmount, 6.0) * 0.45;
          sky += uGlowColor * pow(sunAmount, 36.0) * 0.85;

          gl_FragColor = vec4(sky, 1.0);
        }
      `,
    });
  }, []);

  useEffect(() => {
    return () => skyMaterial.dispose();
  }, [skyMaterial]);

  return (
    <mesh material={skyMaterial}>
      <sphereGeometry args={[38, 32, 24]} />
    </mesh>
  );
}

/* Rising Sun Orb + Soft Volumetric Light Shafts */
function CinematicSun({ reducedMotion }) {
  const groupRef = useRef(null);
  const raysRef = useRef(null);

  const rayMaterial = useMemo(() => {
    return new THREE.ShaderMaterial({
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
      side: THREE.DoubleSide,
      uniforms: {
        uTime: { value: 0 },
        uColor: { value: new THREE.Color("#fcd34d") },
      },
      vertexShader: `
        varying vec2 vUv;
        void main() {
          vUv = uv;
          gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
        }
      `,
      fragmentShader: `
        uniform float uTime;
        uniform vec3 uColor;
        varying vec2 vUv;

        void main() {
          vec2 centered = vUv - 0.5;
          float dist = length(centered) * 2.0;
          float angle = atan(centered.y, centered.x);

          float rays = sin(angle * 7.0 + uTime * 0.25) * 0.5 + 0.5;
          rays *= sin(angle * 13.0 - uTime * 0.15) * 0.5 + 0.5;

          float radialFade = smoothstep(1.0, 0.08, dist);
          float alpha = radialFade * (0.14 + rays * 0.16);

          gl_FragColor = vec4(uColor, alpha);
        }
      `,
    });
  }, []);

  useEffect(() => {
    return () => rayMaterial.dispose();
  }, [rayMaterial]);

  useFrame(({ clock }) => {
    const t = reducedMotion ? 0 : clock.getElapsedTime();
    if (groupRef.current && !reducedMotion) {
      groupRef.current.position.y = 2.15 + Math.sin(t * 0.35) * 0.12;
    }
    if (raysRef.current) {
      raysRef.current.material.uniforms.uTime.value = t;
      if (!reducedMotion) {
        raysRef.current.rotation.z = t * 0.03;
      }
    }
  });

  return (
    <group ref={groupRef} position={[-3.4, 2.15, -16]}>
      {/* Core Sun */}
      <mesh>
        <sphereGeometry args={[1.45, 32, 32]} />
        <meshBasicMaterial color="#fffbeb" />
      </mesh>
      {/* Inner Corona */}
      <mesh>
        <sphereGeometry args={[2.3, 32, 32]} />
        <meshBasicMaterial
          color="#fbbf24"
          transparent
          opacity={0.28}
          depthWrite={false}
        />
      </mesh>
      {/* Volumetric Sunburst Plane */}
      <mesh ref={raysRef} material={rayMaterial}>
        <planeGeometry args={[18, 18]} />
      </mesh>
    </group>
  );
}

/* Sculpted Terraced Hills & Reflective Dawn Canal */
function TerracedLandscape({ reducedMotion }) {
  const waterMatRef = useRef(null);

  const { farRidgeGeo, midTerraceGeo, nearBankGeo } = useMemo(() => {
    const createRidge = (w, d, segX, segY, ampX, ampY, freqX, phase) => {
      const geo = new THREE.PlaneGeometry(w, d, segX, segY);
      const pos = geo.attributes.position;
      for (let i = 0; i < pos.count; i++) {
        const x = pos.getX(i);
        const y = pos.getY(i);
        const h =
          Math.sin(x * freqX + phase) * ampX +
          Math.cos(y * 0.25 + phase) * ampY +
          Math.sin(x * 0.45 - y * 0.2) * 0.35;
        pos.setZ(i, h);
      }
      geo.computeVertexNormals();
      return geo;
    };

    return {
      farRidgeGeo: createRidge(46, 18, 64, 24, 1.9, 0.8, 0.14, 0.3),
      midTerraceGeo: createRidge(38, 16, 64, 24, 1.05, 0.55, 0.22, 1.4),
      nearBankGeo: createRidge(34, 14, 64, 24, 0.65, 0.35, 0.3, 2.2),
    };
  }, []);

  useEffect(() => {
    return () => {
      farRidgeGeo.dispose();
      midTerraceGeo.dispose();
      nearBankGeo.dispose();
    };
  }, [farRidgeGeo, midTerraceGeo, nearBankGeo]);

  useFrame(({ clock }) => {
    if (!waterMatRef.current || reducedMotion) return;
    const t = clock.getElapsedTime();
    waterMatRef.current.emissiveIntensity = 0.28 + Math.sin(t * 1.2) * 0.06;
  });

  return (
    <group>
      {/* Distant Eastern Ghats Silhouette */}
      <mesh
        geometry={farRidgeGeo}
        position={[0, -1.6, -12]}
        rotation={[-Math.PI / 2.25, 0, 0]}
      >
        <meshStandardMaterial
          color="#0a241b"
          roughness={0.95}
          metalness={0.05}
        />
      </mesh>

      {/* Mid-ground Emerald Paddy Terrace */}
      <mesh
        geometry={midTerraceGeo}
        position={[0, -2.05, -5.5]}
        rotation={[-Math.PI / 2.2, 0, 0]}
      >
        <meshStandardMaterial
          color="#123829"
          roughness={0.85}
          metalness={0.08}
        />
      </mesh>

      {/* Shimmering Sunrise Irrigation Stream */}
      <mesh position={[0, -2.18, -2.4]} rotation={[-Math.PI / 2.08, 0, 0]}>
        <planeGeometry args={[34, 3.2]} />
        <meshStandardMaterial
          ref={waterMatRef}
          color="#1f3a2e"
          emissive="#d97706"
          emissiveIntensity={0.28}
          roughness={0.18}
          metalness={0.82}
        />
      </mesh>

      {/* Foreground Soil & Bund */}
      <mesh
        geometry={nearBankGeo}
        position={[0, -2.25, 1.6]}
        rotation={[-Math.PI / 2.15, 0, 0]}
      >
        <meshStandardMaterial
          color="#163f2e"
          roughness={0.88}
          metalness={0.05}
        />
      </mesh>
    </group>
  );
}

/* 800 Instanced Golden Paddy Stalks with Traveling Wind Gusts */
function GoldenPaddyField({ reducedMotion }) {
  const meshRef = useRef(null);
  const count = 800;

  const { stalkGeo, stalkMat, stalks } = useMemo(() => {
    // Tapered blade + grain tip built from a multi-segment cylinder
    const geo = new THREE.CylinderGeometry(0.008, 0.042, 0.72, 5, 4);
    geo.translate(0, 0.36, 0);

    const pos = geo.attributes.position;
    for (let i = 0; i < pos.count; i++) {
      const y = pos.getY(i);
      const bend = Math.pow(y / 0.72, 2.0) * 0.14;
      pos.setX(i, pos.getX(i) + bend);
    }
    geo.computeVertexNormals();

    const mat = new THREE.MeshStandardMaterial({
      color: "#eab308",
      roughness: 0.42,
      metalness: 0.25,
    });

    const list = [];
    for (let i = 0; i < count; i++) {
      const r1 = (Math.sin(i * 12.9898) * 43758.5453) % 1;
      const r2 = (Math.sin(i * 78.233) * 43758.5453) % 1;
      const r3 = (Math.sin(i * 45.164) * 43758.5453) % 1;
      const u1 = r1 < 0 ? r1 + 1 : r1;
      const u2 = r2 < 0 ? r2 + 1 : r2;
      const u3 = r3 < 0 ? r3 + 1 : r3;

      const x = (u1 - 0.5) * 18;
      // Leave a natural gap around z = -2.4 for the reflective water stream
      const band = u2 > 0.45 ? 1 : -1;
      const z =
        band > 0
          ? -0.6 + u2 * 4.4
          : -6.8 + u2 * 3.4;

      const y =
        -2.22 +
        Math.sin(x * 0.28 + 1.8) * 0.32 +
        Math.cos(z * 0.3) * 0.18;

      const scale = 0.7 + u3 * 0.75;
      const phase = u1 * Math.PI * 2;
      const tone =
        u3 > 0.66 ? "#fde047" : u3 > 0.33 ? "#eab308" : "#ca8a04";

      list.push({ x, y, z, scale, phase, tone });
    }

    return { stalkGeo: geo, stalkMat: mat, stalks: list };
  }, [count]);

  const dummy = useMemo(() => new THREE.Object3D(), []);
  const color = useMemo(() => new THREE.Color(), []);

  useEffect(() => {
    const mesh = meshRef.current;
    if (!mesh) return;

    stalks.forEach((s, idx) => {
      dummy.position.set(s.x, s.y, s.z);
      dummy.rotation.set(0, s.phase, 0);
      dummy.scale.set(s.scale, s.scale, s.scale);
      dummy.updateMatrix();
      mesh.setMatrixAt(idx, dummy.matrix);

      color.set(s.tone);
      mesh.setColorAt(idx, color);
    });

    mesh.instanceMatrix.needsUpdate = true;
    if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
  }, [stalks, dummy, color]);

  useEffect(() => {
    return () => {
      stalkGeo.dispose();
      stalkMat.dispose();
    };
  }, [stalkGeo, stalkMat]);

  useFrame(({ clock }) => {
    const mesh = meshRef.current;
    if (!mesh) return;
    const t = reducedMotion ? 0 : clock.getElapsedTime();

    for (let i = 0; i < stalks.length; i++) {
      const s = stalks[i];
      // Traveling wind wave across X and Z
      const gust = reducedMotion
        ? 0.05
        : Math.sin(t * 1.35 + s.x * 0.42 + s.z * 0.25) * 0.16 +
          Math.sin(t * 2.4 + s.phase) * 0.04;

      dummy.position.set(s.x, s.y, s.z);
      dummy.rotation.set(gust * 0.6, s.phase, -gust);
      dummy.scale.set(s.scale, s.scale, s.scale);
      dummy.updateMatrix();
      mesh.setMatrixAt(i, dummy.matrix);
    }
    mesh.instanceMatrix.needsUpdate = true;
  });

  return (
    <instancedMesh
      ref={meshRef}
      args={[stalkGeo, stalkMat, count]}
      frustumCulled={false}
    />
  );
}

/* Luminous Golden Pollen & Morning Dew Motes */
function GoldenMotes({ reducedMotion }) {
  const pointsRef = useRef(null);
  const count = 130;

  const { geometry, base } = useMemo(() => {
    const positions = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) {
      const r1 = Math.abs(Math.sin(i * 91.7) * 43758.5453) % 1;
      const r2 = Math.abs(Math.sin(i * 47.3) * 43758.5453) % 1;
      const r3 = Math.abs(Math.sin(i * 19.9) * 43758.5453) % 1;

      positions[i * 3] = (r1 - 0.5) * 16;
      positions[i * 3 + 1] = -1.6 + r2 * 5.4;
      positions[i * 3 + 2] = -8 + r3 * 10;
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.BufferAttribute(positions, 3));
    return { geometry: geo, base: new Float32Array(positions) };
  }, [count]);

  useEffect(() => {
    return () => geometry.dispose();
  }, [geometry]);

  useFrame(({ clock }) => {
    if (reducedMotion || !pointsRef.current) return;
    const t = clock.getElapsedTime();
    const attr = pointsRef.current.geometry.attributes.position;

    for (let i = 0; i < count; i++) {
      const bx = base[i * 3];
      const by = base[i * 3 + 1];
      attr.setX(i, bx + Math.sin(t * 0.38 + i * 0.5) * 0.35);
      attr.setY(i, by + Math.cos(t * 0.48 + i * 0.8) * 0.28);
    }
    attr.needsUpdate = true;
  });

  return (
    <points ref={pointsRef} geometry={geometry}>
      <pointsMaterial
        color="#fef08a"
        size={0.075}
        transparent
        opacity={0.82}
        blending={THREE.AdditiveBlending}
        depthWrite={false}
        sizeAttenuation
      />
    </points>
  );
}

/* Rolls-Royce Weighted Camera Glide */
function BespokeCameraRig({ reducedMotion }) {
  const { camera, pointer } = useThree();
  const goalPos = useMemo(() => new THREE.Vector3(), []);
  const goalLook = useMemo(() => new THREE.Vector3(), []);
  const currentLook = useMemo(() => new THREE.Vector3(0, -0.45, -5), []);

  useFrame(({ clock }) => {
    const t = reducedMotion ? 0 : clock.getElapsedTime();

    if (reducedMotion) {
      camera.position.set(0, 0.15, 6.4);
      camera.lookAt(0, -0.45, -5);
      return;
    }

    const driftX = Math.sin(t * 0.22) * 0.18;
    const driftY = Math.cos(t * 0.18) * 0.08;

    goalPos.set(
      pointer.x * 0.75 + driftX,
      0.15 + pointer.y * 0.35 + driftY,
      6.4
    );
    // Low damping factor (0.028) creates a heavy, luxury suspension feel
    camera.position.lerp(goalPos, 0.028);

    goalLook.set(pointer.x * 0.3, -0.45 + pointer.y * 0.12, -5);
    currentLook.lerp(goalLook, 0.035);
    camera.lookAt(currentLook);
  });

  return null;
}

function LuxuryFallback() {
  return (
    <div
      aria-hidden="true"
      className="h-full w-full bg-gradient-to-b from-[#071913] via-[#133b2d] to-[#78350f] relative overflow-hidden"
    >
      <div className="absolute top-16 left-1/4 h-56 w-56 rounded-full bg-amber-300/25 blur-3xl" />
      <div className="absolute inset-x-0 bottom-0 h-2/5 bg-gradient-to-t from-[#061510] via-[#0f2e23]/90 to-transparent" />
    </div>
  );
}

export default function FarmScene() {
  const [webglAvailable] = useState(() => supportsWebGL());
  const [reducedMotion, setReducedMotion] = useState(() =>
    typeof window !== "undefined"
      ? window.matchMedia("(prefers-reduced-motion: reduce)").matches
      : false
  );

  useEffect(() => {
    const mq = window.matchMedia("(prefers-reduced-motion: reduce)");
    const update = () => setReducedMotion(mq.matches);

    mq.addEventListener("change", update);
    return () => mq.removeEventListener("change", update);
  }, []);
  if (!webglAvailable) {
    return <LuxuryFallback />;
  }

  return (
    <SceneErrorBoundary fallback={<LuxuryFallback />}>
      <div className="h-full w-full">
        <Canvas
          dpr={[1, 1.5]}
          camera={{ position: [0, 0.15, 6.4], fov: 42, near: 0.1, far: 80 }}
          gl={{
            antialias: true,
            powerPreference: "low-power",
            toneMapping: THREE.ACESFilmicToneMapping,
            toneMappingExposure: 1.12,
          }}
        >
          <fogExp2 attach="fog" args={["#1b3d2f", 0.042]} />

          <ambientLight intensity={0.45} color="#fef3c7" />
          <directionalLight
            position={[-4.5, 4.2, -10]}
            intensity={2.4}
            color="#fbbf24"
          />
          <hemisphereLight args={["#fde68a", "#071a14", 0.55]} />

          <BespokeCameraRig reducedMotion={reducedMotion} />
          <SunriseSkyDome />
          <CinematicSun reducedMotion={reducedMotion} />
          <TerracedLandscape reducedMotion={reducedMotion} />
          <GoldenPaddyField reducedMotion={reducedMotion} />
          <GoldenMotes reducedMotion={reducedMotion} />
        </Canvas>
      </div>
    </SceneErrorBoundary>
  );
}