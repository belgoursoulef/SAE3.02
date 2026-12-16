/**
 * shadergradient-bg.js — macOS Oceanic Blue WebGL Ribbon Shader
 *
 * Renders a lightweight, hardware-accelerated Three.js GLSL fluid gradient
 * with cobalt, sapphire, cerulean, and glacial-sky blue ribbon waves.
 */

"use strict";

import * as THREE from "https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js";

/**
 * Initialize and animate the Three.js WebGL oceanic blue mesh shader.
 */
function initShaderGradient() {
  const canvas = document.getElementById("shadergradient-webgl");
  if (!canvas) return;

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(
    55,
    window.innerWidth / window.innerHeight,
    0.1,
    100
  );
  camera.position.z = 2.2;

  const renderer = new THREE.WebGLRenderer({
    canvas,
    antialias: true,
    alpha: false,
    powerPreference: "high-performance",
  });
  renderer.setSize(window.innerWidth, window.innerHeight);
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));

  const geometry = new THREE.PlaneGeometry(6.0, 4.5, 96, 96);

  const material = new THREE.ShaderMaterial({
    uniforms: {
      uTime: { value: 0.0 },
      uColor1: { value: new THREE.Color("#081a38") },
      uColor2: { value: new THREE.Color("#13458e") },
      uColor3: { value: new THREE.Color("#2570d4") },
      uColor4: { value: new THREE.Color("#68aff6") },
      uColor5: { value: new THREE.Color("#dbeffe") },
    },
    vertexShader: `
      varying vec2 vUv;
      varying float vElevation;
      uniform float uTime;

      void main() {
        vUv = uv;
        vec3 pos = position;

        float wave1 = sin((pos.x * 1.35 + pos.y * 0.95) * 1.2 + uTime * 0.32) * 0.28;
        float wave2 = cos((pos.x * 0.85 - pos.y * 1.25) * 1.4 + uTime * 0.40) * 0.16;
        float wave3 = sin((pos.x * 0.7 + pos.y * 1.6) + uTime * 0.25) * 0.08;

        pos.z += wave1 + wave2 + wave3;
        vElevation = pos.z;

        gl_Position = projectionMatrix * modelViewMatrix * vec4(pos, 1.0);
      }
    `,
    fragmentShader: `
      varying vec2 vUv;
      varying float vElevation;
      uniform float uTime;
      uniform vec3 uColor1;
      uniform vec3 uColor2;
      uniform vec3 uColor3;
      uniform vec3 uColor4;
      uniform vec3 uColor5;

      void main() {
        float diagonal = (vUv.x * 0.65 + vUv.y * 0.75) + sin(uTime * 0.12) * 0.08;
        float factorElev = smoothstep(-0.32, 0.36, vElevation);
        float waveMotion = sin((vUv.x - vUv.y) * 2.4 + uTime * 0.26) * 0.5 + 0.5;

        vec3 deepOcean = mix(uColor1, uColor2, smoothstep(0.08, 0.85, diagonal));
        vec3 skyBlue = mix(uColor3, uColor4, waveMotion);
        vec3 oceanGradient = mix(deepOcean, skyBlue, factorElev * 0.65 + waveMotion * 0.35);
        vec3 finalGradient = mix(oceanGradient, uColor5, smoothstep(0.18, 0.42, vElevation) * 0.45);

        gl_FragColor = vec4(finalGradient, 1.0);
      }
    `,
  });

  scene.add(new THREE.Mesh(geometry, material));

  window.addEventListener("resize", () => {
    camera.aspect = window.innerWidth / window.innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(window.innerWidth, window.innerHeight);
  });

  const clock = new THREE.Clock();
  function animate() {
    requestAnimationFrame(animate);
    if (document.hidden) return;
    material.uniforms.uTime.value = clock.getElapsedTime();
    renderer.render(scene, camera);
  }
  animate();
}

initShaderGradient();
