'use strict';

// Both viewers use the same model. Only the molded parts have opaqueColor in
// the Blender export. Leave the paper label, screws and board materials alone.
window.createCartridgeFinish = function (root) {
  // The shell meshes have no texture coordinates. Project a fine, matte grain in the
  // model's own millimetres so it turns with the plastic and fades below pixel size.
  function moldedPlastic(shader) {
    shader.vertexShader = 'varying vec2 vGrain;\n' + shader.vertexShader.replace(
      '#include <begin_vertex>', `#include <begin_vertex>
      vGrain = (position.xz + position.y * vec2(.72, .69)) * 4.6;`);
    shader.fragmentShader = 'varying vec2 vGrain;\n' + shader.fragmentShader.replace(
      '#include <color_fragment>', `#include <color_fragment>
      vec2 cell = floor(vGrain);
      vec2 f = smoothstep(0.0, 1.0, fract(vGrain));
      float grain = mix(mix(rand(cell), rand(cell + vec2(1, 0)), f.x),
                        mix(rand(cell + vec2(0, 1)), rand(cell + vec2(1)), f.x), f.y);
      vec2 footprint = fwidth(vGrain);
      float fade = 1.0 - smoothstep(.8, 2.0, max(footprint.x, footprint.y));
      diffuseColor.rgb *= 1.0 + .15 * fade * (grain - .5);`);
  }

  const caseParts = [], plastics = new Map();
  let recess;
  root.traverse(node => {
    const isCase = node.userData.cpPart === 'case';
    if (isCase) caseParts.push(node);
    for (const material of [].concat(node.material || [])) {
      // Keep the print just above its adhesive at grazing angles.
      if (isCase && material.map) {
        material.polygonOffset = true;
        material.polygonOffsetFactor = -.25;
        material.polygonOffsetUnits = -1;
      }
      const solid = material.userData;
      if (!solid.opaqueColor || plastics.has(material)) continue;

      // Blend the tinted walls over the full-resolution board. Screen-space
      // refraction blurred it once per wall. Molded recesses carry more pigment.
      const wall = material.transmission > .5;
      const tint = material.color.clone();
      // Concentrate the pale transmission tint for low-opacity alpha blending.
      if (wall) tint.multiply(tint).multiply(tint).multiplyScalar(.4);
      else tint.multiplyScalar(.6);
      if (material.name.endsWith(' | molding shadow')) recess = material;
      plastics.set(material, {
        clear: {
          color: tint, roughness: .32, clearcoat: .16, clearcoatRoughness: .28,
          specularIntensity: 1, transparent: true, opacity: wall ? .2 : .42,
          depthWrite: false, onBeforeCompile: material.onBeforeCompile
        },
        opaque: {
          color: solid.opaqueColor, roughness: Math.max(.58, solid.opaqueRoughness),
          clearcoat: 0, specularIntensity: .65, transparent: false, opacity: 1,
          depthWrite: true, onBeforeCompile: moldedPlastic
        }
      });
      material.transmission = 0;
      material.metalness = 0;
    }
  });

  // Match the raised letters to the registration mark so they stay legible
  // without relying on a moving reflection across the top of each stroke.
  if (recess) {
    for (const part of caseParts) {
      if (/ \| (molded imprint|reverse )/.test(part.userData.name)) part.material = recess;
    }
  }

  return mode => {
    for (const part of caseParts) part.visible = mode !== 'board';
    if (mode === 'board') return;
    for (const [material, finishes] of plastics) {
      material.setValues(finishes[mode]);
      material.needsUpdate = true;
    }
  };
};
