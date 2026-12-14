import * as THREE from 'three';

function makeCanvasTexture(w, h, drawFn, opts = {}) {
  const canvas = document.createElement('canvas');
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext('2d');
  drawFn(ctx, w, h);
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  if (opts.repeatX || opts.repeatY) {
    tex.wrapS = THREE.RepeatWrapping;
    tex.wrapT = THREE.RepeatWrapping;
    tex.repeat.set(opts.repeatX || 1, opts.repeatY || 1);
  }
  tex.needsUpdate = true;
  return tex;
}

/**
 * Rere's exact Reference-Sheet cozy Roblox chibi face texture aligned 1:1 with Blender Revva_Head UVs
 * Matches the 2x2 Expressions grid + Hero + Head Icon (UI):
 *   'normal' | 'happy' | 'wink' | 'surprised' | 'pout'
 * flipY=false matches Blender glTF UV mapping (y=0 top of face)!
 */
export function createRevvaFaceTexture(expression = 'normal', forGltf = true) {
  const mode = typeof expression === 'boolean' ? (expression ? 'happy' : 'normal') : expression;
  const tex = makeCanvasTexture(512, 512, (ctx, w, h) => {
    // Exact warm peach skin tone matching Blender Revva_Skin (#fad0b8) for zero-seam face blend!
    ctx.fillStyle = '#fad0b8';
    ctx.fillRect(0, 0, w, h);

    // Pure luminous creamy peach center glow (same-tone transparent edge = zero halo!)
    const glow = ctx.createRadialGradient(w * 0.5, h * 0.49, 28, w * 0.5, h * 0.49, 175);
    glow.addColorStop(0, 'rgba(255, 228, 206, 0.40)');
    glow.addColorStop(1, 'rgba(250, 208, 184, 0)');
    ctx.fillStyle = glow;
    ctx.fillRect(0, 0, w, h);

    // Soft rosy coral-peach cheek blush tucked cleanly below the outer lower rims of the slim wide glasses!
    const blushAlpha = mode === 'happy' || mode === 'pout' ? 0.78 : 0.68;
    const drawBlush = (cx, cy) => {
      const rg = ctx.createRadialGradient(cx, cy, 8, cx, cy, 68);
      rg.addColorStop(0, `rgba(242, 128, 134, ${blushAlpha})`);
      rg.addColorStop(0.58, `rgba(242, 136, 142, ${blushAlpha * 0.42})`);
      rg.addColorStop(1, 'rgba(242, 136, 142, 0)');
      ctx.fillStyle = rg;
      ctx.beginPath();
      ctx.ellipse(cx, cy, 68, 44, 0, 0, Math.PI * 2);
      ctx.fill();
    };
    drawBlush(128, 338);
    drawBlush(384, 338);

    // Clean short dark-espresso eyebrows sitting neatly ABOVE the rectangular glasses top bar!
    ctx.strokeStyle = '#261514';
    ctx.lineWidth = 10;
    ctx.lineCap = 'round';
    if (mode === 'pout') {
      // Exact Expressions #4 (bottom-right): cute furrowed grumpy-pout eyebrows!
      ctx.beginPath();
      ctx.moveTo(116, 178);
      ctx.quadraticCurveTo(162, 186, 206, 200);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(306, 200);
      ctx.quadraticCurveTo(350, 186, 396, 178);
      ctx.stroke();
    } else if (mode === 'surprised') {
      // Exact Expressions #3 (bottom-left): slightly raised cute brows!
      ctx.beginPath();
      ctx.moveTo(116, 172);
      ctx.quadraticCurveTo(162, 152, 208, 170);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(304, 170);
      ctx.quadraticCurveTo(350, 152, 396, 172);
      ctx.stroke();
    } else {
      const by = mode === 'happy' ? 182 : 186;
      ctx.beginPath();
      ctx.moveTo(116, by + 6);
      ctx.quadraticCurveTo(162, by - 14, 208, by + 4);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(304, by + 4);
      ctx.quadraticCurveTo(350, by - 14, 396, by + 6);
      ctx.stroke();
    }

    const drawOpenEye = (side, cx, cy, opts = {}) => {
      const { wide = false, halfLid = false } = opts;
      const rx = wide ? 50 : 48;
      const ry = wide ? 36 : 33;

      // Large bright almond sclera filling the wide glasses cleanly
      ctx.fillStyle = '#fffbf7';
      ctx.beginPath();
      ctx.ellipse(cx, cy, rx, ry, 0, 0, Math.PI * 2);
      ctx.fill();

      // Large plump espresso-brown iris
      const ir = wide ? 39 : 37;
      ctx.fillStyle = '#301a16';
      ctx.beginPath();
      ctx.ellipse(cx, cy, ir, ir * 0.88, 0, 0, Math.PI * 2);
      ctx.fill();

      // Warm honey-amber lower iris glow (exact zoomed crop!)
      ctx.fillStyle = '#a86640';
      ctx.beginPath();
      ctx.ellipse(cx, cy + 12, ir * 0.73, ir * 0.44, 0, 0, Math.PI * 2);
      ctx.fill();

      // Deep cozy pupil
      ctx.fillStyle = '#180d0c';
      ctx.beginPath();
      ctx.arc(cx, cy, 14.5, 0, Math.PI * 2);
      ctx.fill();

      // Crisp bright twin catchlights
      ctx.fillStyle = '#ffffff';
      ctx.beginPath();
      ctx.arc(cx - 12, cy - 11, 7.6, 0, Math.PI * 2);
      ctx.fill();
      ctx.beginPath();
      ctx.arc(cx + 13, cy + 10, 4.4, 0, Math.PI * 2);
      ctx.fill();

      if (halfLid) {
        // Subtle cute grumpy-pout flat upper eyelid matching Expressions #4!
        ctx.fillStyle = '#fad0b8';
        ctx.fillRect(cx - rx - 6, cy - ry - 10, (rx + 6) * 2, 22);
        ctx.strokeStyle = '#1a0f10';
        ctx.lineWidth = 12;
        ctx.beginPath();
        ctx.moveTo(cx - rx - 2, cy - ry + 11);
        ctx.lineTo(cx + rx + 2, cy - ry + 11);
        ctx.stroke();
      } else {
        // Delicate subtle upper eyelid crease arc (exact zoomed crop!)
        ctx.strokeStyle = 'rgba(184, 126, 106, 0.62)';
        ctx.lineWidth = 3.2;
        ctx.lineCap = 'round';
        ctx.beginPath();
        ctx.ellipse(cx, cy - 16, rx - 2, ry - 4, 0, Math.PI * 1.13, Math.PI * 1.87);
        ctx.stroke();

        // Lush thick upper dark lash arch + cute outer lash wing (exact zoomed crop!)
        ctx.strokeStyle = '#180e10';
        ctx.lineWidth = 14;
        ctx.lineCap = 'round';
        ctx.beginPath();
        ctx.ellipse(cx, cy - 2, rx + 4, ry + 2, 0, Math.PI * 1.04, Math.PI * 1.96);
        ctx.stroke();

        // Winged outer lash flick!
        const wx0 = cx + side * (rx - 4);
        const wy0 = cy - 15;
        ctx.fillStyle = '#180e10';
        ctx.beginPath();
        ctx.moveTo(wx0 - side * 8, wy0 - 7);
        ctx.lineTo(wx0 + side * 15, wy0 - 12);
        ctx.lineTo(wx0 + side * 6, wy0 + 5);
        ctx.closePath();
        ctx.fill();
      }
    };

    const drawClosedHappyEye = (cx, cy) => {
      // Exact Expressions #2 & Hero curved joyful eyes (^ ^) inside wide glasses!
      ctx.strokeStyle = '#221416';
      ctx.lineWidth = 12;
      ctx.lineCap = 'round';
      ctx.beginPath();
      ctx.arc(cx, cy + 16, 34, Math.PI * 1.15, Math.PI * 1.85);
      ctx.stroke();
    };

    const drawWinkEye = (cx, cy) => {
      // Exact Head Icon (UI) playful curved wink!
      ctx.strokeStyle = '#221416';
      ctx.lineWidth = 11.5;
      ctx.lineCap = 'round';
      ctx.beginPath();
      ctx.arc(cx, cy + 15, 33, Math.PI * 1.17, Math.PI * 1.83);
      ctx.stroke();
    };

    if (mode === 'happy') {
      drawClosedHappyEye(162, 274);
      drawClosedHappyEye(350, 274);
      ctx.fillStyle = '#ee8092';
      ctx.beginPath();
      ctx.arc(256, 358, 19, 0, Math.PI);
      ctx.closePath();
      ctx.fill();
      ctx.fillStyle = '#f8a8b6';
      ctx.beginPath();
      ctx.ellipse(256, 369, 10, 5.5, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = '#964e4a';
      ctx.lineWidth = 5;
      ctx.lineCap = 'round';
      ctx.beginPath();
      ctx.arc(256, 358, 19, 0.08, Math.PI - 0.08);
      ctx.stroke();
    } else if (mode === 'wink') {
      drawOpenEye(-1, 162, 274);
      drawWinkEye(350, 274);
      ctx.strokeStyle = '#92524c';
      ctx.lineWidth = 6;
      ctx.lineCap = 'round';
      ctx.beginPath();
      ctx.arc(256, 356, 19, Math.PI * 0.16, Math.PI * 0.84);
      ctx.stroke();
    } else if (mode === 'surprised') {
      drawOpenEye(-1, 162, 274, { wide: true });
      drawOpenEye(1, 350, 274, { wide: true });
      ctx.fillStyle = '#ee8392';
      ctx.beginPath();
      ctx.ellipse(256, 368, 14, 17, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = '#985054';
      ctx.lineWidth = 4.5;
      ctx.stroke();
    } else if (mode === 'pout') {
      drawOpenEye(-1, 162, 276, { halfLid: true });
      drawOpenEye(1, 350, 276, { halfLid: true });
      ctx.strokeStyle = '#9e5a56';
      ctx.lineWidth = 5.5;
      ctx.lineCap = 'round';
      ctx.beginPath();
      ctx.moveTo(237, 368);
      ctx.quadraticCurveTo(246, 361, 256, 367);
      ctx.quadraticCurveTo(266, 373, 275, 366);
      ctx.stroke();
    } else {
      drawOpenEye(-1, 162, 274);
      drawOpenEye(1, 350, 274);
      ctx.strokeStyle = '#92524c';
      ctx.lineWidth = 6;
      ctx.lineCap = 'round';
      ctx.beginPath();
      ctx.arc(256, 356, 19, Math.PI * 0.18, Math.PI * 0.82);
      ctx.stroke();
    }
  });
  if (forGltf) {
    tex.flipY = false;
  }
  return tex;
}

/**
 * Revva's open cream patterned shirt over white inner tee
 */
export function createRevvaShirtTexture() {
  return makeCanvasTexture(256, 256, (ctx, w, h) => {
    // Cream outer shirt background
    ctx.fillStyle = '#f4ead8';
    ctx.fillRect(0, 0, w, h);

    // Subtle woven texture checks
    ctx.fillStyle = 'rgba(218, 200, 176, 0.28)';
    for (let y = 0; y < h; y += 32) {
      for (let x = (y / 32) % 2 === 0 ? 0 : 16; x < w; x += 32) {
        ctx.fillRect(x, y, 16, 16);
      }
    }

    // Center white inner tee
    ctx.fillStyle = '#ffffff';
    ctx.fillRect(w * 0.3, 0, w * 0.4, h);

    // Collar curve of white tee
    ctx.fillStyle = '#f2e8df';
    ctx.beginPath();
    ctx.arc(w * 0.5, 8, 34, 0, Math.PI);
    ctx.fill();

    // Open cream shirt lapel edges
    ctx.strokeStyle = '#d8c7b0';
    ctx.lineWidth = 5;
    ctx.beginPath();
    ctx.moveTo(w * 0.3, 0);
    ctx.lineTo(w * 0.3, h);
    ctx.moveTo(w * 0.7, 0);
    ctx.lineTo(w * 0.7, h);
    ctx.stroke();

    // Cute subtle dark botanical/line-art motifs on the cream shirt flaps (matching reference!)
    ctx.strokeStyle = '#5c4e48';
    ctx.lineWidth = 4;
    ctx.lineCap = 'round';
    const drawDoodle = (ox, oy) => {
      ctx.beginPath();
      ctx.moveTo(ox, oy);
      ctx.bezierCurveTo(ox + 12, oy - 18, ox + 28, oy - 6, ox + 16, oy + 14);
      ctx.bezierCurveTo(ox + 4, oy + 26, ox + 26, oy + 32, ox + 32, oy + 16);
      ctx.stroke();
    };
    drawDoodle(26, 75);
    drawDoodle(195, 115);
    drawDoodle(30, 170);
  });
}

/**
 * Revva's faded wide-leg light blue denim jeans
 */
export function createRevvaJeansTexture() {
  return makeCanvasTexture(256, 256, (ctx, w, h) => {
    const grad = ctx.createLinearGradient(0, 0, 0, h);
    grad.addColorStop(0, '#7e9ac2');
    grad.addColorStop(0.45, '#9ab3d4');
    grad.addColorStop(1, '#7995be');
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, w, h);

    // Subtle denim grain
    ctx.fillStyle = 'rgba(255,255,255,0.08)';
    for (let y = 0; y < h; y += 6) {
      ctx.fillRect(0, y, w, 2);
    }

    // Faded knee/thigh wash
    const wash = ctx.createRadialGradient(w * 0.5, h * 0.45, 10, w * 0.5, h * 0.45, 85);
    wash.addColorStop(0, 'rgba(230,240,255,0.28)');
    wash.addColorStop(1, 'rgba(230,240,255,0)');
    ctx.fillStyle = wash;
    ctx.fillRect(0, 0, w, h);

    // Seam stitching & bottom cuff
    ctx.strokeStyle = '#5f7aa3';
    ctx.lineWidth = 4;
    ctx.strokeRect(6, 6, w - 12, h - 12);
    ctx.fillStyle = '#6f8bb3';
    ctx.fillRect(0, h - 24, w, 24);
  });
}

/**
 * Grandpa Owner's warm smiling face texture
 */
export function createOwnerFaceTexture() {
  return makeCanvasTexture(256, 256, (ctx, w, h) => {
    ctx.fillStyle = '#f8d2b4';
    ctx.fillRect(0, 0, w, h);

    // Rosy grandpa cheeks
    const drawBlush = (cx, cy) => {
      const rg = ctx.createRadialGradient(cx, cy, 4, cx, cy, 30);
      rg.addColorStop(0, 'rgba(235, 138, 128, 0.52)');
      rg.addColorStop(1, 'rgba(235, 138, 128, 0)');
      ctx.fillStyle = rg;
      ctx.beginPath();
      ctx.arc(cx, cy, 30, 0, Math.PI * 2);
      ctx.fill();
    };
    drawBlush(68, 152);
    drawBlush(188, 152);

    // Fluffy silver eyebrows
    ctx.strokeStyle = '#d7d5dc';
    ctx.lineWidth = 12;
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.moveTo(60, 96);
    ctx.quadraticCurveTo(84, 86, 106, 98);
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(150, 98);
    ctx.quadraticCurveTo(172, 86, 196, 96);
    ctx.stroke();

    // Warm happy closed eyes (^ ^)
    ctx.strokeStyle = '#3b2b28';
    ctx.lineWidth = 8;
    ctx.beginPath();
    ctx.arc(84, 138, 18, Math.PI * 1.15, Math.PI * 1.85);
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(172, 138, 18, Math.PI * 1.15, Math.PI * 1.85);
    ctx.stroke();

    // Gentle mouth peeking beneath 3D mustache
    ctx.fillStyle = '#d16b6b';
    ctx.beginPath();
    ctx.arc(128, 178, 14, 0, Math.PI);
    ctx.fill();
  });
}

/**
 * Grandpa Owner's cream shirt with brown suspenders
 */
export function createOwnerShirtTexture() {
  return makeCanvasTexture(256, 256, (ctx, w, h) => {
    ctx.fillStyle = '#efe2cf';
    ctx.fillRect(0, 0, w, h);

    // Center placket & buttons
    ctx.strokeStyle = '#d5c1a8';
    ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.moveTo(w * 0.5, 0);
    ctx.lineTo(w * 0.5, h);
    ctx.stroke();

    ctx.fillStyle = '#b99d80';
    for (let y = 52; y < h - 30; y += 46) {
      ctx.beginPath();
      ctx.arc(w * 0.5, y, 5, 0, Math.PI * 2);
      ctx.fill();
    }

    // Brown suspenders
    ctx.fillStyle = '#6f5140';
    ctx.fillRect(46, 0, 28, h);
    ctx.fillRect(w - 74, 0, 28, h);

    // Gold buckle clips
    ctx.fillStyle = '#d9b56c';
    ctx.fillRect(43, h - 42, 34, 14);
    ctx.fillRect(w - 77, h - 42, 34, 14);

    // Collar V
    ctx.fillStyle = '#e5d3bc';
    ctx.beginPath();
    ctx.moveTo(w * 0.5 - 38, 0);
    ctx.lineTo(w * 0.5, 36);
    ctx.lineTo(w * 0.5 + 38, 0);
    ctx.closePath();
    ctx.fill();
  });
}

/**
 * Capybara cute snout texture
 */
export function createCapySnoutTexture() {
  return makeCanvasTexture(128, 128, (ctx, w, h) => {
    ctx.fillStyle = '#7e5a47';
    ctx.fillRect(0, 0, w, h);

    // Subtle soft highlight
    const grad = ctx.createRadialGradient(w * 0.5, h * 0.35, 8, w * 0.5, h * 0.5, 70);
    grad.addColorStop(0, 'rgba(170,125,102,0.4)');
    grad.addColorStop(1, 'rgba(90,62,48,0.1)');
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, w, h);

    // Cute nostrils
    ctx.fillStyle = '#472f23';
    ctx.beginPath();
    ctx.ellipse(42, 46, 9, 6, -0.35, 0, Math.PI * 2);
    ctx.fill();
    ctx.beginPath();
    ctx.ellipse(86, 46, 9, 6, 0.35, 0, Math.PI * 2);
    ctx.fill();

    // Cute w-mouth
    ctx.strokeStyle = '#4d3326';
    ctx.lineWidth = 5;
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.moveTo(64, 58);
    ctx.lineTo(64, 86);
    ctx.moveTo(46, 94);
    ctx.quadraticCurveTo(56, 98, 64, 86);
    ctx.quadraticCurveTo(72, 98, 82, 94);
    ctx.stroke();
  });
}

/**
 * Pink & white striped Store awning
 */
export function createAwningTexture() {
  return makeCanvasTexture(256, 128, (ctx, w, h) => {
    const stripes = 8;
    const sw = w / stripes;
    for (let i = 0; i < stripes; i++) {
      ctx.fillStyle = i % 2 === 0 ? '#f3a4b6' : '#fff8f4';
      ctx.fillRect(i * sw, 0, sw, h);
    }
    // Soft bottom shadow
    const g = ctx.createLinearGradient(0, h - 22, 0, h);
    g.addColorStop(0, 'rgba(140,80,95,0)');
    g.addColorStop(1, 'rgba(140,80,95,0.22)');
    ctx.fillStyle = g;
    ctx.fillRect(0, h - 22, w, 22);
  });
}

/**
 * Wooden "STORE" signboard
 */
export function createStoreSignTexture() {
  return makeCanvasTexture(512, 160, (ctx, w, h) => {
    ctx.fillStyle = '#f6e8d5';
    ctx.fillRect(0, 0, w, h);
    ctx.strokeStyle = '#a87d56';
    ctx.lineWidth = 14;
    ctx.strokeRect(8, 8, w - 16, h - 16);

    ctx.fillStyle = '#8b5e3c';
    ctx.font = 'bold 88px Fredoka, Nunito, sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText('STORE', w / 2, h / 2 + 4);
  });
}

/**
 * Cute wooden Capybara farm signpost (matches reference sheets!)
 */
export function createCapySignTexture() {
  return makeCanvasTexture(256, 200, (ctx, w, h) => {
    ctx.fillStyle = '#c28c5c';
    ctx.fillRect(0, 0, w, h);
    // Plank lines
    ctx.strokeStyle = '#a47044';
    ctx.lineWidth = 4;
    ctx.strokeRect(8, 8, w - 16, h - 16);
    ctx.beginPath();
    ctx.moveTo(8, h * 0.5);
    ctx.lineTo(w - 8, h * 0.5);
    ctx.stroke();

    // Carved Capybara face icon
    ctx.fillStyle = '#e5bc92';
    ctx.beginPath();
    ctx.arc(82, 66, 16, 0, Math.PI * 2);
    ctx.arc(174, 66, 16, 0, Math.PI * 2);
    ctx.fill();

    ctx.beginPath();
    ctx.ellipse(128, 108, 56, 46, 0, 0, Math.PI * 2);
    ctx.fill();

    ctx.fillStyle = '#7b553d';
    ctx.beginPath();
    ctx.arc(105, 96, 6, 0, Math.PI * 2);
    ctx.arc(151, 96, 6, 0, Math.PI * 2);
    ctx.fill();

    ctx.beginPath();
    ctx.ellipse(128, 114, 14, 10, 0, 0, Math.PI * 2);
    ctx.fill();

    ctx.strokeStyle = '#7b553d';
    ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.moveTo(128, 124);
    ctx.lineTo(128, 134);
    ctx.moveTo(118, 138);
    ctx.quadraticCurveTo(128, 142, 138, 138);
    ctx.stroke();
  });
}

/**
 * Warm cozy glowing window texture
 */
export function createWindowTexture() {
  return makeCanvasTexture(128, 128, (ctx, w, h) => {
    const grad = ctx.createRadialGradient(w * 0.5, h * 0.5, 8, w * 0.5, h * 0.5, 76);
    grad.addColorStop(0, '#fff7c4');
    grad.addColorStop(0.65, '#ffd778');
    grad.addColorStop(1, '#f0b156');
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, w, h);

    // Wooden window frame & cross bars
    ctx.strokeStyle = '#8b6548';
    ctx.lineWidth = 12;
    ctx.strokeRect(6, 6, w - 12, h - 12);
    ctx.lineWidth = 8;
    ctx.beginPath();
    ctx.moveTo(w / 2, 0);
    ctx.lineTo(w / 2, h);
    ctx.moveTo(0, h / 2);
    ctx.lineTo(w, h / 2);
    ctx.stroke();
  });
}

/**
 * High-res island ground map with lush pastel grass & warm winding dirt paths
 * connecting Dock (South), Owner's House (West), Store (North), Farm (East)
 */
export function createIslandGroundTexture() {
  return makeCanvasTexture(1024, 1024, (ctx, w, h) => {
    // Base lush pastel meadow green
    ctx.fillStyle = '#97cf74';
    ctx.fillRect(0, 0, w, h);

    // Soft organic meadow shading patches
    const patches = [
      [280, 320, 210, '#8cc768'],
      [740, 340, 220, '#a3d87d'],
      [512, 560, 240, '#9cd477'],
      [300, 720, 180, '#8ec96a'],
      [740, 700, 190, '#a5d97f'],
    ];
    for (const [px, py, pr, col] of patches) {
      const g = ctx.createRadialGradient(px, py, 10, px, py, pr);
      g.addColorStop(0, col);
      g.addColorStop(1, 'rgba(151,207,116,0)');
      ctx.fillStyle = g;
      ctx.beginPath();
      ctx.arc(px, py, pr, 0, Math.PI * 2);
      ctx.fill();
    }

    // Subtle grass tuft speckles
    for (let i = 0; i < 450; i++) {
      const gx = Math.random() * w;
      const gy = Math.random() * h;
      ctx.fillStyle = i % 2 === 0 ? 'rgba(115,175,82,0.38)' : 'rgba(195,232,140,0.35)';
      ctx.beginPath();
      ctx.arc(gx, gy, 3 + Math.random() * 5, 0, Math.PI * 2);
      ctx.fill();
    }

    // Helper: world coords (-26..+26) -> canvas (0..1024)
    const toPx = (x, z) => [((x + 26) / 52) * w, ((z + 26) / 52) * h];

    const drawPath = (pts, width, color) => {
      ctx.strokeStyle = color;
      ctx.lineWidth = width;
      ctx.lineCap = 'round';
      ctx.lineJoin = 'round';
      ctx.beginPath();
      pts.forEach(([x, z], idx) => {
        const [px, py] = toPx(x, z);
        if (idx === 0) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      });
      ctx.stroke();
    };

    const routes = [
      // Dock -> Central Plaza -> Store
      [
        [0, 20],
        [0, 11],
        [0, 2],
        [0, -9.5],
      ],
      // Central Plaza -> Owner's House (West)
      [
        [0, 2.5],
        [-5.5, 2.5],
        [-11.5, 1.5],
      ],
      // Central Plaza -> Farm Gate (East)
      [
        [0, 2.5],
        [5.5, 3.0],
        [10.2, 4.2],
      ],
      // Cozy loop from Owner's House -> Store
      [
        [-10.5, 1.0],
        [-8.5, -5.5],
        [-3.5, -9.2],
        [0, -9.5],
      ],
      // Cozy loop from Store -> Farm
      [
        [0, -9.5],
        [6.5, -8.5],
        [10.5, -3.5],
        [10.5, 3.5],
      ],
    ];

    // Path soft outer border
    routes.forEach((r) => drawPath(r, 82, '#d5bc96'));
    // Main warm sandy cream path
    routes.forEach((r) => drawPath(r, 64, '#ead7b9'));

    // Central plaza circle
    const [cx, cy] = toPx(0, 2.5);
    ctx.fillStyle = '#d5bc96';
    ctx.beginPath();
    ctx.arc(cx, cy, 76, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = '#eddcc2';
    ctx.beginPath();
    ctx.arc(cx, cy, 64, 0, Math.PI * 2);
    ctx.fill();

    // Subtle cobblestone dots along central plaza & paths
    ctx.fillStyle = 'rgba(196, 168, 132, 0.45)';
    for (let a = 0; a < 14; a++) {
      const ang = (a / 14) * Math.PI * 2;
      ctx.beginPath();
      ctx.ellipse(
        cx + Math.cos(ang) * 44,
        cy + Math.sin(ang) * 44,
        8,
        6,
        ang,
        0,
        Math.PI * 2
      );
      ctx.fill();
    }

    // Soft farm paddock slightly warmer lush grass
    const [fx, fy] = toPx(11, 5.2);
    const fg = ctx.createRadialGradient(fx, fy, 15, fx, fy, 130);
    fg.addColorStop(0, 'rgba(176, 224, 128, 0.55)');
    fg.addColorStop(1, 'rgba(176, 224, 128, 0)');
    ctx.fillStyle = fg;
    ctx.beginPath();
    ctx.arc(fx, fy, 130, 0, Math.PI * 2);
    ctx.fill();
  });
}

/**
 * Barn red wood planks texture
 */
export function createBarnPlankTexture() {
  return makeCanvasTexture(256, 256, (ctx, w, h) => {
    ctx.fillStyle = '#c45550';
    ctx.fillRect(0, 0, w, h);
    ctx.fillStyle = '#b44843';
    for (let x = 0; x < w; x += 24) {
      ctx.fillRect(x, 0, 3, h);
    }
    ctx.fillStyle = 'rgba(255,220,210,0.08)';
    for (let x = 10; x < w; x += 48) {
      ctx.fillRect(x, 0, 12, h);
    }
  });
}
