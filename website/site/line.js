// The line on the web. <svg class="ln" data-draw="laptop"> : runs in from the left edge and becomes the drawing. It draws once, on load.
{
  const D = { // the same drawings as studio/src/Line.tsx
    laptop: ['M8 140 H184 C192 140 196 134 196 127 C196 120 192 114 184 114 H164 V36 C164 28 159 23 151 23 H49 C41 23 36 28 36 36 V102 C36 110 40 114 48 114 H100', 118, 114],
    chip: ['M8 80 H40 V52 C40 42 46 36 56 36 H74 V14 M74 36 H126 V14 M126 36 H144 C154 36 160 42 160 52 V108 C160 118 154 124 144 124 H126 V146 M126 124 H74 V146 M74 124 H56 C46 124 40 118 40 108 V80 H82', 100, 80],
    file: ['M14 138 H52 V30 C52 22 57 17 65 17 H118 L150 49 V130 C150 138 145 143 137 143 H86 C78 143 74 138 74 130 V96 H100', 118, 96],
    chat: ['M12 146 L46 122 C30 110 26 94 26 78 C26 42 58 20 100 20 C142 20 174 42 174 76 C174 110 142 128 104 128 C84 128 70 120 70 104 C70 88 82 78 96 78', 114, 78],
    loop: ['M8 124 H92 C136 124 160 104 160 76 C160 46 136 26 104 26 C72 26 50 46 50 74 C50 90 62 100 76 100 C92 100 100 90 100 78', 100, 60],
    stack: ['M10 134 H150 C162 134 168 128 168 118 C168 108 162 102 150 102 H56 C44 102 38 96 38 86 C38 76 44 70 56 70 H146 C158 70 164 64 164 54 C164 44 158 38 146 38 H98', 78, 38],
    clock: ['M10 146 H100 C140 146 168 118 168 82 C168 44 140 18 102 18 C64 18 38 46 38 82 C38 104 50 118 66 118 M66 118 C84 118 98 108 100 92 V60', 100, 42],
    lock: ['M10 138 H148 C156 138 160 133 160 126 V84 C160 76 156 72 148 72 H52 C44 72 40 76 40 84 V112 C40 120 45 124 53 124 H64 C64 124 66 72 66 54 C66 32 80 16 100 16 C120 16 134 32 134 54 V72 M134 72 V100 H118', 100, 100],
    mug: ['M8 140 H124 C140 140 148 130 148 116 V52 H46 V108 C46 120 54 126 66 126 M148 66 H160 C176 66 182 76 182 88 C182 102 172 112 156 112 H148 M46 52 C62 40 58 28 72 24 C88 20 88 34 102 26', 120, 18],
    graph: ['M12 140 H40 C62 140 60 112 78 112 C98 112 96 60 116 34 C130 16 140 60 148 96 C152 114 160 122 172 122', 186, 122],
    play: ['M8 140 H52 V34 C52 20 64 14 76 21 L162 71 C173 77 173 89 162 95 L96 133', 100, 83],
    book: ['M8 140 H100 C122 126 150 126 174 136 V40 C150 28 122 28 100 44 C78 28 50 28 26 40 V106 C50 96 78 96 100 110 V84', 100, 74],
    out: ['M8 140 H128 C138 140 144 134 144 124 V98 M36 140 V52 C36 42 42 36 52 36 H88 M92 92 L142 42', 152, 32],
    ask: ['M8 140 H20 C40 140 48 128 48 110 V60 C48 32 70 14 98 14 C128 14 148 34 148 58 C148 78 134 86 118 94 C104 101 100 106 100 112', 100, 140],
    bookmark: ['M8 140 H60 V30 C60 20 66 14 76 14 H136 C146 14 152 20 152 30 V132 L106 98 L84 114', 106, 60],
  };
  const place = (d, k, x, y) => d.replace(/([MLHVC])([^MLHVC]*)/g, (_, c, a) => c + a.trim().split(/[\s,]+/).filter(Boolean).map(Number).map((v, i) => (c === 'H' ? v * k + x : c === 'V' ? v * k + y : i % 2 ? v * k + y : v * k + x).toFixed(1)).join(' '));
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  for (const svg of document.querySelectorAll('svg.ln')) {
    const [d, nx, ny] = D[svg.dataset.draw], sx = +/^M(\S+)/.exec(d)[1], sy = +/^M\S+ (\S+)/.exec(d)[1]; let first = true;
    const draw = () => {
      const W = document.documentElement.clientWidth, H = svg.clientHeight, small = W < 760, h = small ? Math.min(150, W * .36) : Math.min(H * .62, W * +(svg.dataset.size || .3)), k = h / 150, w = 13.5 * k, gy = H - (small ? 44 : Math.max(48, H * .11)), right = W - (small ? 40 : Math.max(40, (W - 1200) / 2 + 20)), x = right - 186 * k, y = gy - (sy > 110 ? sy : 146) * k;
      svg.innerHTML = `<path d="M-40 ${gy} H${(sx * k + x).toFixed(1)}${sy > 110 ? '' : ` V${(sy * k + y).toFixed(1)}`} ${place(d.replace(/^M\S+ \S+/, ''), k, x, y)}" fill="none" stroke="currentColor" stroke-width="${w.toFixed(1)}" stroke-linecap="round" stroke-linejoin="round" pathLength="1000"/><circle cx="${nx * k + x}" cy="${ny * k + y}" r="${w * 1.15}" fill="currentColor"/>`;
      if (first && !still && svg.animate) { const [p, c] = svg.children; p.animate([{ strokeDasharray: '0 1000' }, { strokeDasharray: '1000 1000' }], { duration: 1300, easing: 'cubic-bezier(.65,0,.35,1)' }); c.animate([{ r: 0, offset: 0 }, { r: 0, offset: .82 }, { r: w * 1.15, offset: 1 }], { duration: 1600, easing: 'linear' }); }
      first = false;
    };
    new ResizeObserver(draw).observe(svg); draw();
  }
}
