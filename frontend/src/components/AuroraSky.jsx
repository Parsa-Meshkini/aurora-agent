import { useEffect, useRef } from "react";

// Live northern-lights backdrop: rippling curtains of light with rays fading
// upward, twinkling stars and a mountain horizon. Rendered at reduced
// resolution (the soft look is the point) and throttled to ~30 fps.
//
// The sky follows the conversation: it brightens and breathes while Aurora is
// thinking, and flares and moves faster while a reply streams in.

const CURTAINS = [
  // rgb, vertical position (fraction of height), ray height, speed, brightness
  { rgb: [62, 242, 160], y: 0.34, ray: 0.26, speed: 0.12, alpha: 0.55 },
  { rgb: [56, 210, 248], y: 0.27, ray: 0.2, speed: -0.08, alpha: 0.38 },
  { rgb: [167, 139, 250], y: 0.2, ray: 0.17, speed: 0.06, alpha: 0.32 },
];

// How bright and fast the curtains get for each chat state.
const ACTIVITY = {
  idle: { energy: 1, pulse: 0 },
  thinking: { energy: 1.3, pulse: 0.15 },
  speaking: { energy: 1.65, pulse: 0.05 },
};
const EASE = 0.05; // fraction of the gap to the target closed per frame (~1 s)

const RENDER_SCALE = 0.5;
const FRAME_MS = 1000 / 30;
const COLUMN = 2; // px per ray at render scale

// Vertical strip: bright at the curtain's lower edge, fading upward into a ray.
function makeRaySprite([r, g, b]) {
  const sprite = document.createElement("canvas");
  sprite.width = 1;
  sprite.height = 256;
  const ctx = sprite.getContext("2d");
  const grad = ctx.createLinearGradient(0, 0, 0, 256);
  grad.addColorStop(0, `rgba(${r},${g},${b},0)`);
  grad.addColorStop(0.55, `rgba(${r},${g},${b},0.35)`);
  grad.addColorStop(0.9, `rgba(${r},${g},${b},1)`);
  grad.addColorStop(1, `rgba(${r},${g},${b},0)`);
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 1, 256);
  return sprite;
}

function makeStars(count) {
  return Array.from({ length: count }, () => ({
    x: Math.random(),
    y: Math.random() * 0.75,
    r: Math.random() * 0.8 + 0.3,
    phase: Math.random() * Math.PI * 2,
    speed: Math.random() * 1.5 + 0.5,
  }));
}

// Mountain ridge as fractions of width/height.
const RIDGE = [
  [0, 0.86], [0.08, 0.8], [0.15, 0.83], [0.27, 0.72], [0.37, 0.81], [0.46, 0.77],
  [0.58, 0.84], [0.68, 0.74], [0.79, 0.82], [0.9, 0.78], [1, 0.84],
];

export default function AuroraSky({ activity = "idle" }) {
  const canvasRef = useRef(null);
  const activityRef = useRef(activity);

  useEffect(() => {
    activityRef.current = activity;
  }, [activity]);

  useEffect(() => {
    const canvas = canvasRef.current;
    const ctx = canvas.getContext("2d");
    const sprites = CURTAINS.map((c) => makeRaySprite(c.rgb));
    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let stars = [];
    let width = 0;
    let height = 0;
    let energy = 1;
    let clock = 0; // animation time; runs faster while Aurora is speaking

    const resize = () => {
      width = Math.max(1, Math.round(window.innerWidth * RENDER_SCALE));
      height = Math.max(1, Math.round(window.innerHeight * RENDER_SCALE));
      canvas.width = width;
      canvas.height = height;
      stars = makeStars(Math.round((width * height) / 900));
    };

    const draw = (t, boost = 1) => {
      ctx.globalCompositeOperation = "source-over";
      const sky = ctx.createLinearGradient(0, 0, 0, height);
      sky.addColorStop(0, "#060a12");
      sky.addColorStop(0.6, "#0a1119");
      sky.addColorStop(1, "#0a0d10");
      ctx.fillStyle = sky;
      ctx.fillRect(0, 0, width, height);

      for (const s of stars) {
        const twinkle = 0.45 + 0.55 * Math.sin(t * s.speed + s.phase) ** 2;
        ctx.fillStyle = `rgba(220,235,255,${0.55 * twinkle})`;
        ctx.fillRect(s.x * width, s.y * height, s.r, s.r);
      }

      ctx.globalCompositeOperation = "lighter";
      CURTAINS.forEach((c, i) => {
        const sprite = sprites[i];
        const drift = t * c.speed;
        for (let x = 0; x < width; x += COLUMN) {
          const u = x / width;
          // Rippling lower edge of the curtain.
          const edge =
            height *
            (c.y +
              0.05 * Math.sin(u * 5.5 + drift * 2.1 + i) +
              0.025 * Math.sin(u * 13 - drift * 3.3) +
              0.012 * Math.sin(u * 31 + drift * 5));
          // Brightness shimmering along the curtain, fading at the screen edges.
          const shimmer =
            0.5 +
            0.3 * Math.sin(u * 9 - drift * 4 + i * 2) +
            0.2 * Math.sin(u * 23 + drift * 6.5);
          const fade = Math.sin(Math.PI * Math.min(1, Math.max(0, u * 1.05 - 0.025)));
          const a = Math.min(1, c.alpha * boost * Math.max(0, shimmer) * fade);
          if (a < 0.01) continue;
          const rayHeight = height * c.ray * (0.75 + 0.35 * shimmer) * (0.8 + 0.2 * boost);
          ctx.globalAlpha = a;
          ctx.drawImage(sprite, x, edge - rayHeight, COLUMN, rayHeight * 1.12);
        }
      });
      ctx.globalAlpha = 1;

      ctx.globalCompositeOperation = "source-over";
      ctx.fillStyle = "#05080c";
      ctx.beginPath();
      ctx.moveTo(0, height);
      for (const [px, py] of RIDGE) ctx.lineTo(px * width, py * height);
      ctx.lineTo(width, height);
      ctx.closePath();
      ctx.fill();
    };

    resize();
    window.addEventListener("resize", resize);

    if (reduceMotion) {
      draw(12);
      return () => window.removeEventListener("resize", resize);
    }

    let frame;
    let last = 0;
    const loop = (now) => {
      frame = requestAnimationFrame(loop);
      if (now - last < FRAME_MS) return;
      const dt = last ? Math.min(0.1, (now - last) / 1000) : 0;
      last = now;
      const target = ACTIVITY[activityRef.current] ?? ACTIVITY.idle;
      energy += (target.energy - energy) * EASE;
      clock += dt * (1 + (energy - 1) * 1.2);
      // Slow breathing pulse while thinking; fades out with the ease.
      const pulse = target.pulse * Math.sin(now / 320) * (energy - 1);
      draw(clock, energy + pulse);
    };
    frame = requestAnimationFrame(loop);

    return () => {
      cancelAnimationFrame(frame);
      window.removeEventListener("resize", resize);
    };
  }, []);

  return (
    <canvas
      ref={canvasRef}
      aria-hidden="true"
      className="pointer-events-none fixed inset-0 z-0 h-full w-full"
    />
  );
}
