/**
 * Shared lightweight static orthographic axonometric geometry SVGs for
 * Landing Footer asymmetric flanks and Authentication contextual backdrop.
 *
 * Pure static vector markup (no Three.js, no animation libraries, no text,
 * fixed viewBox, aria-hidden decorative semantics) so Landing and Auth stay
 * completely isolated from 3D simulation bundles.
 *
 * All polyhedra share the exact Axo orthographic camera (azimuth 32 deg,
 * elevation 24 deg) used by the Landing closing cube.
 */

export type AuthGeometryVariant = "login" | "register" | "recovery" | "verify";

/** Orthographic square pyramid S.ABCD with planar section and altitude SH. */
export function GeoSquarePyramidSvg({ className }: { className?: string }) {
  return (
    <svg
      className={className}
      viewBox="24 22 152 146"
      width="152"
      height="146"
      fill="none"
      aria-hidden="true"
      focusable="false"
    >
      <path
        className="axo-geo-fill-accent"
        d="M93.3 68.5 L129.1 77.7 L106.7 92.3 L70.9 83.1 Z"
      />
      <path
        className="axo-geo-edge-hidden"
        d="M86 101.3 L160.6 120.3 M86 101.3 L39.4 131.7 M86 101.3 L100 38.3 M86 101.3 L114 150.7 M160.6 120.3 L39.4 131.7"
        strokeLinecap="round"
      />
      <path
        className="axo-geo-accent-dashed"
        d="M100 38.3 L100 126 M93.3 68.5 L129.1 77.7 M93.3 68.5 L70.9 83.1"
        strokeLinecap="round"
      />
      <path
        className="axo-geo-edge-solid"
        d="M160.6 120.3 L114 150.7 L39.4 131.7 M100 38.3 L160.6 120.3 M100 38.3 L114 150.7 M100 38.3 L39.4 131.7"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <path
        className="axo-geo-accent-solid"
        d="M129.1 77.7 L106.7 92.3 L70.9 83.1"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <circle className="axo-geo-dot-accent" cx="100" cy="38.3" r="2.3" />
      <circle className="axo-geo-dot-accent" cx="106.7" cy="92.3" r="2.1" />
      <circle className="axo-geo-dot-muted" cx="100" cy="126" r="1.9" />
    </svg>
  );
}

/** Orthographic sphere with equator ellipse, meridian and radius vector. */
export function GeoSphereMeridianSvg({ className }: { className?: string }) {
  return (
    <svg
      className={className}
      viewBox="20 20 160 160"
      width="160"
      height="160"
      fill="none"
      aria-hidden="true"
      focusable="false"
    >
      <ellipse
        className="axo-geo-fill-accent"
        cx="100"
        cy="100"
        rx="68"
        ry="22"
        transform="rotate(-12 100 100)"
      />
      <path
        className="axo-geo-edge-hidden"
        d="M33.5 114.1 A68 22 -12 0 1 166.5 85.9"
        strokeLinecap="round"
      />
      <path
        className="axo-geo-edge-hidden"
        d="M85.9 33.5 A24 68 -12 0 0 114.1 166.5"
        strokeLinecap="round"
      />
      <circle className="axo-geo-edge-solid" cx="100" cy="100" r="68" />
      <path
        className="axo-geo-accent-solid"
        d="M166.5 85.9 A68 22 -12 0 1 33.5 114.1"
        strokeLinecap="round"
      />
      <path
        className="axo-geo-edge-soft"
        d="M85.9 33.5 A24 68 -12 0 1 114.1 166.5"
        strokeLinecap="round"
      />
      <path
        className="axo-geo-accent-dashed"
        d="M100 100 L147.8 58.6"
        strokeLinecap="round"
      />
      <circle className="axo-geo-dot-muted" cx="100" cy="100" r="2.2" />
      <circle className="axo-geo-dot-accent" cx="147.8" cy="58.6" r="2.5" />
    </svg>
  );
}

/**
 * Orthographic 3-block modular geometry under construction (Auth Register):
 * - Lower-left foundation cube
 * - Stepped right-back companion cuboid
 * - Upper assembling cube descending along dashed vertical alignment guides
 */
export function GeoBuildingBlocksSvg({ className }: { className?: string }) {
  return (
    <svg
      className={className}
      viewBox="10 46 172 170"
      width="172"
      height="170"
      fill="none"
      aria-hidden="true"
      focusable="false"
    >
      {/* Block A: lower-left foundation cube */}
      <path
        className="axo-geo-fill-accent"
        d="M18 144.9 L65.5 157 L95.2 137.6 L47.7 125.6 Z"
      />
      <path
        className="axo-geo-edge-hidden"
        d="M47.7 174.7 L18 194 M47.7 174.7 L95.2 186.8 M47.7 174.7 L47.7 125.6"
        strokeLinecap="round"
      />
      <path
        className="axo-geo-edge-solid"
        d="M18 194 L65.5 206.1 L95.2 186.8 M18 144.9 L65.5 157 L95.2 137.6 L47.7 125.6 Z M18 194 L18 144.9 M65.5 206.1 L65.5 157 M95.2 186.8 L95.2 137.6"
        strokeLinecap="round"
        strokeLinejoin="round"
      />

      {/* Block B: stepped offset companion block on the right */}
      <path
        className="axo-geo-edge-hidden"
        d="M131.1 177.1 L104.4 194.5 M131.1 177.1 L173.9 188 M131.1 177.1 L131.1 137.2"
        strokeLinecap="round"
      />
      <path
        className="axo-geo-edge-solid"
        d="M104.4 194.5 L147.2 205.3 L173.9 188 M104.4 154.6 L147.2 165.4 L173.9 148.1 L131.1 137.2 Z M104.4 194.5 L104.4 154.6 M147.2 205.3 L147.2 165.4 M173.9 188 L173.9 148.1"
        strokeLinecap="round"
        strokeLinejoin="round"
      />

      {/* Vertical dashed construction alignment guides (Block C -> Block A top face) */}
      <path
        className="axo-geo-accent-dashed"
        d="M31.9 109.8 L31.9 143.6 M70.8 119.7 L70.8 153.5 M95.2 103.9 L95.2 137.6"
        strokeLinecap="round"
      />

      {/* Block C: upper constructing cube assembling into position */}
      <path
        className="axo-geo-fill-accent"
        d="M31.9 70.9 L70.8 80.8 L95.2 65 L56.2 55.1 Z"
      />
      <path
        className="axo-geo-accent-dashed"
        d="M56.2 94 L31.9 109.8 M56.2 94 L95.2 103.9 M56.2 94 L56.2 55.1"
        strokeLinecap="round"
      />
      <path
        className="axo-geo-accent-solid"
        d="M31.9 109.8 L70.8 119.7 L95.2 103.9 M31.9 70.9 L70.8 80.8 L95.2 65 L56.2 55.1 Z M31.9 109.8 L31.9 70.9 M70.8 119.7 L70.8 80.8 M95.2 103.9 L95.2 65"
        strokeLinecap="round"
        strokeLinejoin="round"
      />

      {/* Vertex construction anchors */}
      <circle className="axo-geo-dot-accent" cx="70.8" cy="80.8" r="2.4" />
      <circle className="axo-geo-dot-accent" cx="95.2" cy="65" r="2.1" />
      <circle className="axo-geo-dot-accent" cx="70.8" cy="153.5" r="2" />
      <circle className="axo-geo-dot-muted" cx="147.2" cy="165.4" r="2" />
    </svg>
  );
}

/** Compact orthographic unit cube used as lower-left asymmetric counterweight in Landing Footer. */
export function GeoSmallCubeSvg({ className }: { className?: string }) {
  return (
    <svg
      className={className}
      viewBox="10 8 99 105"
      width="99"
      height="105"
      fill="none"
      aria-hidden="true"
      focusable="false"
    >
      <path
        className="axo-geo-fill-accent"
        d="M18 37.2 L68.9 50.1 L100.7 29.4 L49.8 16.5 Z"
      />
      <path
        className="axo-geo-edge-hidden"
        d="M49.8 71.3 L18 92 M49.8 71.3 L100.7 84.2 M49.8 71.3 L49.8 16.5"
        strokeLinecap="round"
      />
      <path
        className="axo-geo-edge-solid"
        d="M18 92 L68.9 104.9 L100.7 84.2 M18 37.2 L68.9 50.1 L100.7 29.4 L49.8 16.5 Z M18 92 L18 37.2 M68.9 104.9 L68.9 50.1 M100.7 84.2 L100.7 29.4"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <path
        className="axo-geo-accent-solid"
        d="M18 37.2 L68.9 50.1 L100.7 29.4"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <circle className="axo-geo-dot-accent" cx="68.9" cy="50.1" r="2.6" />
    </svg>
  );
}

/** Orthographic cube with midpoint regular hexagon cross-section (Auth Login). */
export function GeoCubeSectionSvg({ className }: { className?: string }) {
  return (
    <svg
      className={className}
      viewBox="56 6 248 248"
      width="248"
      height="248"
      fill="none"
      aria-hidden="true"
      focusable="false"
    >
      <path
        className="axo-geo-fill-accent"
        d="M113 40.8 L221.9 30.6 L288.9 119.8 L247 219.2 L138.1 229.4 L71.1 140.2 Z"
      />
      <path
        className="axo-geo-edge-hidden"
        d="M154.9 157.9 L71.1 212.4 M154.9 157.9 L288.9 191.9 M154.9 157.9 L154.9 13.6"
        strokeLinecap="round"
      />
      <path
        className="axo-geo-edge-solid"
        d="M71.1 212.4 L205.1 246.4 L288.9 191.9 M71.1 68.1 L205.1 102.1 L288.9 47.6 L154.9 13.6 Z M71.1 212.4 L71.1 68.1 M205.1 246.4 L205.1 102.1 M288.9 191.9 L288.9 47.6"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <path
        className="axo-geo-accent-dashed"
        d="M221.9 30.6 L288.9 119.8 M247 219.2 L138.1 229.4 M71.1 140.2 L113 40.8"
        strokeLinecap="round"
      />
      <path
        className="axo-geo-accent-solid"
        d="M113 40.8 L221.9 30.6 M288.9 119.8 L247 219.2 M138.1 229.4 L71.1 140.2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <circle className="axo-geo-dot-accent" cx="113" cy="40.8" r="3" />
      <circle className="axo-geo-dot-accent" cx="288.9" cy="119.8" r="3" />
      <circle className="axo-geo-dot-accent" cx="138.1" cy="229.4" r="3" />
    </svg>
  );
}

/** Shared contextual decorative geometry positioned in the bottom-right corner of Auth pages. */
export function AuthGeometryBackdrop({ variant }: { variant: AuthGeometryVariant }) {
  return (
    <div
      className={`auth-geo-backdrop is-${variant}`}
      data-auth-geo-variant={variant}
      aria-hidden="true"
    >
      {variant === "login" && <GeoCubeSectionSvg className="auth-geo-svg" />}
      {variant === "register" && <GeoBuildingBlocksSvg className="auth-geo-svg" />}
      {variant === "recovery" && <GeoSphereMeridianSvg className="auth-geo-svg" />}
      {variant === "verify" && <GeoSquarePyramidSvg className="auth-geo-svg" />}
    </div>
  );
}
