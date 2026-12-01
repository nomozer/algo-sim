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

/** Orthographic sphere with equator ellipse, meridian and radius vector (Landing). */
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

/**
 * Orthographic architectural interlocking L-frame with sliding modular cube (Auth Login):
 * - Neutral stepped plinth + rear upright structural pillar
 * - Primary blue accent block sliding along horizontal dashed alignment rails
 */
export function GeoLoginAssemblySvg({ className }: { className?: string }) {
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
      {/* Part 1: neutral low stepped plinth */}
      <path
        className="axo-geo-edge-hidden"
        d="M96.4 166.3 L66.1 186 M96.4 166.3 L167.6 184.4 M96.4 166.3 L96.4 141.7"
        strokeLinecap="round"
      />
      <path
        className="axo-geo-edge-solid"
        d="M66.1 186 L137.3 204.1 L167.6 184.4 M66.1 161.4 L137.3 179.5 L167.6 159.8 L96.4 141.7 Z M66.1 186 L66.1 161.4 M137.3 204.1 L137.3 179.5 M167.6 184.4 L167.6 159.8"
        strokeLinecap="round"
        strokeLinejoin="round"
      />

      {/* Part 2: neutral rear upright structural pillar */}
      <path
        className="axo-geo-edge-hidden"
        d="M132.9 151 L109.8 166.1 M132.9 151 L167.6 159.8 M132.9 151 L132.9 62"
        strokeLinecap="round"
      />
      <path
        className="axo-geo-edge-solid"
        d="M109.8 166.1 L144.5 174.9 L167.6 159.8 M109.8 77 L144.5 85.9 L167.6 70.8 L132.9 62 Z M109.8 166.1 L109.8 77 M144.5 174.9 L144.5 85.9 M167.6 159.8 L167.6 70.8"
        strokeLinecap="round"
        strokeLinejoin="round"
      />

      {/* Horizontal dashed +X alignment rails into the L-bay */}
      <path
        className="axo-geo-accent-dashed"
        d="M75.6 100.7 L131.2 114.8 M53.9 114.8 L109.5 128.9 M53.9 152.1 L109.5 166.3"
        strokeLinecap="round"
      />

      {/* Part 3: primary blue accent modular block */}
      <path
        className="axo-geo-fill-accent"
        d="M19.3 106 L53.9 114.8 L75.6 100.7 L40.9 91.9 Z"
      />
      <path
        className="axo-geo-accent-dashed"
        d="M40.9 129.2 L19.3 143.3 M40.9 129.2 L75.6 138 M40.9 129.2 L40.9 91.9"
        strokeLinecap="round"
      />
      <path
        className="axo-geo-accent-solid"
        d="M19.3 143.3 L53.9 152.1 L75.6 138 M19.3 106 L53.9 114.8 L75.6 100.7 L40.9 91.9 Z M19.3 143.3 L19.3 106 M53.9 152.1 L53.9 114.8 M75.6 138 L75.6 100.7"
        strokeLinecap="round"
        strokeLinejoin="round"
      />

      {/* Vertex construction anchors */}
      <circle className="axo-geo-dot-accent" cx="53.9" cy="114.8" r="2.4" />
      <circle className="axo-geo-dot-accent" cx="75.6" cy="100.7" r="2.1" />
      <circle className="axo-geo-dot-accent" cx="109.5" cy="128.9" r="2" />
      <circle className="axo-geo-dot-muted" cx="144.5" cy="85.9" r="2" />
    </svg>
  );
}

/**
 * Orthographic reconstructing triangular prism with elevated accent cap (Auth Recovery):
 * - Neutral lower-left companion reference block
 * - Neutral right-center triangular base prism
 * - Elevated blue accent triangular cap connected by dashed vertical reconstruction guides
 */
export function GeoRecoveryPrismSvg({ className }: { className?: string }) {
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
      {/* Lower-left companion reference block */}
      <path
        className="axo-geo-edge-hidden"
        d="M42 161.6 L19.5 176.3 M42 161.6 L78.1 170.8 M42 161.6 L42 132.9"
        strokeLinecap="round"
      />
      <path
        className="axo-geo-edge-solid"
        d="M19.5 176.3 L55.6 185.4 L78.1 170.8 M19.5 147.6 L55.6 156.8 L78.1 142.1 L42 132.9 Z M19.5 176.3 L19.5 147.6 M55.6 185.4 L55.6 156.8 M78.1 170.8 L78.1 142.1"
        strokeLinecap="round"
        strokeLinejoin="round"
      />

      {/* Neutral triangular base prism */}
      <path
        className="axo-geo-fill-accent"
        d="M114.2 122.2 L166.9 142.1 L83.7 151.5 Z"
      />
      <path
        className="axo-geo-edge-hidden"
        d="M114.2 171.3 L166.9 191.2 M114.2 171.3 L83.7 200.7 M114.2 171.3 L114.2 122.2"
        strokeLinecap="round"
      />
      <path
        className="axo-geo-edge-solid"
        d="M83.7 200.7 L166.9 191.2 M114.2 122.2 L166.9 142.1 L83.7 151.5 Z M83.7 200.7 L83.7 151.5 M166.9 191.2 L166.9 142.1"
        strokeLinecap="round"
        strokeLinejoin="round"
      />

      {/* Vertical dashed reconstruction guides */}
      <path
        className="axo-geo-accent-dashed"
        d="M114.2 88.5 L114.2 122.2 M166.9 108.3 L166.9 142.1 M83.7 117.8 L83.7 151.5"
        strokeLinecap="round"
      />

      {/* Elevated blue accent triangular cap */}
      <path
        className="axo-geo-fill-accent"
        d="M114.2 70.1 L166.9 89.9 L83.7 99.4 Z"
      />
      <path
        className="axo-geo-accent-dashed"
        d="M114.2 88.5 L166.9 108.3 M114.2 88.5 L83.7 117.8 M114.2 88.5 L114.2 70.1"
        strokeLinecap="round"
      />
      <path
        className="axo-geo-accent-solid"
        d="M83.7 117.8 L166.9 108.3 M114.2 70.1 L166.9 89.9 L83.7 99.4 Z M83.7 117.8 L83.7 99.4 M166.9 108.3 L166.9 89.9"
        strokeLinecap="round"
        strokeLinejoin="round"
      />

      {/* Vertex construction anchors */}
      <circle className="axo-geo-dot-accent" cx="83.7" cy="99.4" r="2.4" />
      <circle className="axo-geo-dot-accent" cx="166.9" cy="89.9" r="2.1" />
      <circle className="axo-geo-dot-accent" cx="83.7" cy="151.5" r="2" />
      <circle className="axo-geo-dot-muted" cx="55.6" cy="156.8" r="2" />
    </svg>
  );
}

/**
 * Orthographic corner-beveled polyhedral assembly (Auth Verify Email & Account Activation):
 * - Lower-left sloped wedge footing
 * - Corner-beveled neutral primary cuboid with exposed triangular bevel recess
 * - Lifted complementary blue corner tetrahedron aligned along vertical dashed construction guides
 */
export function GeoPolyhedralAssemblySvg({ className }: { className?: string }) {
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
      {/* Lower-left sloped wedge footing */}
      <path
        className="axo-geo-edge-hidden"
        d="M70.6 162.1 L42.3 154.9"
        strokeLinecap="round"
      />
      <path
        className="axo-geo-edge-solid"
        d="M20.0 169.4 L48.3 176.6 M20.0 169.4 L42.3 154.9 M20.0 169.4 L48.3 152.9 M48.3 176.6 L70.6 162.1 M48.3 176.6 L48.3 152.9 M70.6 162.1 L70.6 138.3 M42.3 154.9 L70.6 138.3 M48.3 152.9 L70.6 138.3"
        strokeLinecap="round"
        strokeLinejoin="round"
      />

      {/* Corner-beveled primary neutral cuboid */}
      <path
        className="axo-geo-edge-hidden"
        d="M83.8 186.8 L111.6 168.6 M111.6 168.6 L111.6 107.6 M111.6 168.6 L172.0 184.0"
        strokeLinecap="round"
      />
      <path
        className="axo-geo-edge-solid"
        d="M83.8 186.8 L83.8 125.7 M83.8 186.8 L144.1 202.1 M83.8 125.7 L111.6 107.6 M83.8 125.7 L114.7 133.6 M111.6 107.6 L172.0 122.9 M114.7 133.6 L161.2 130.0 M114.7 133.6 L144.1 173.9 M161.2 130.0 L144.1 173.9 M161.2 130.0 L172.0 122.9 M144.1 173.9 L144.1 202.1 M144.1 202.1 L172.0 184.0 M172.0 184.0 L172.0 122.9"
        strokeLinecap="round"
        strokeLinejoin="round"
      />

      {/* Vertical dashed alignment guides from bevel recess to lifted keystone */}
      <path
        className="axo-geo-accent-dashed"
        d="M114.7 133.6 L115.1 63.5 M161.2 130.0 L161.6 59.9 M144.1 173.9 L144.5 103.8"
        strokeLinecap="round"
      />

      {/* Complementary blue accent corner keystone */}
      <path
        className="axo-geo-fill-accent"
        d="M144.5 71.0 L115.1 63.5 L161.6 59.9 Z"
      />
      <path
        className="axo-geo-accent-solid"
        d="M144.5 71.0 L115.1 63.5 M144.5 71.0 L161.6 59.9 M144.5 71.0 L144.5 103.8 M115.1 63.5 L161.6 59.9 M115.1 63.5 L144.5 103.8 M161.6 59.9 L144.5 103.8"
        strokeLinecap="round"
        strokeLinejoin="round"
      />

      {/* Vertex construction anchors */}
      <circle className="axo-geo-dot-accent" cx="144.5" cy="71.0" r="2.4" />
      <circle className="axo-geo-dot-accent" cx="115.1" cy="63.5" r="2.0" />
      <circle className="axo-geo-dot-accent" cx="144.1" cy="173.9" r="2.0" />
      <circle className="axo-geo-dot-muted" cx="48.3" cy="152.9" r="1.9" />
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
      {variant === "login" && <GeoLoginAssemblySvg className="auth-geo-svg" />}
      {variant === "register" && <GeoBuildingBlocksSvg className="auth-geo-svg" />}
      {variant === "recovery" && <GeoRecoveryPrismSvg className="auth-geo-svg" />}
      {variant === "verify" && <GeoPolyhedralAssemblySvg className="auth-geo-svg" />}
    </div>
  );
}
