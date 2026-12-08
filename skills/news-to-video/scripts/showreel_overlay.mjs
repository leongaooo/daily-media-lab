const namespace = 'http://www.w3.org/2000/svg';
const ink = '#EDF4F5';
const secondary = '#B8C9D1';
const accent = '#F0BE72';
const teal = '#88D8D0';
const statuses = { future: '未来安排', reported: '运营方披露', pending: '采购方待核', reference: '产品参考' };

function svg(parent, tag, attributes) {
  const element = document.createElementNS(namespace, tag);
  for (const [key, value] of Object.entries(attributes)) element.setAttribute(key, value);
  parent.append(element);
  return element;
}

function label(parent, x, y, text, size = 30, fill = ink) {
  const value = svg(parent, 'text', { x, y, 'font-size': size, fill });
  value.textContent = text;
  return value;
}

function box(parent, x, y, width, height, fill, radius = 0) {
  return svg(parent, 'rect', { x, y, width, height, fill, rx: radius });
}

function line(parent, x1, y1, x2, y2, stroke) {
  svg(parent, 'line', { x1, y1, x2, y2, stroke });
}

function drawFlex(parent, overlay, state, width) {
  const closure = state.policy_progress ?? 0;
  const plot = svg(parent, 'g', { opacity: 1 - closure });
  const left = 78;
  const span = width - 155;
  const task = overlay.task;
  if (state.task_id !== task.id) throw new Error('Joint mechanism lost its task identity');

  label(plot, left, 174, '预测出力（示意）', 29);
  line(plot, left, 354, left + span, 354, '#56707F');
  label(plot, left - 10, 383, '较低', 24, secondary);
  label(plot, left + span - 48, 383, '较高', 24, secondary);
  const clip = svg(plot, 'clipPath', { id: `curve-${overlay.overlay_id}` });
  box(clip, left - 4, 188, (span + 8) * state.prediction_progress, 165, 'white');
  svg(plot, 'path', {
    d: `M ${left} 320 C ${left + span * 0.15} 320, ${left + span * 0.22} 348, ${left + span * 0.35} 296 S ${left + span * 0.68} 198, ${left + span} 214`,
    stroke: teal, 'stroke-width': 5, fill: 'none', 'clip-path': `url(#curve-${overlay.overlay_id})`,
  });

  label(plot, left, 430, task.label);
  line(plot, left, 517, left + span, 517, '#56707F');
  const before = svg(plot, 'g', { opacity: Math.min(1, state.task_progress * 5) });
  const priorX = left + span * task.from;
  const currentX = left + span * state.task_x;
  const outline = box(before, priorX, 458, span * task.width, 48, 'none', 5);
  outline.setAttribute('stroke', secondary);
  outline.setAttribute('stroke-dasharray', '7 6');
  label(before, priorX, 550, '原安排', 24, secondary);
  box(plot, currentX, 458, span * task.width, 48, accent, 5);
  label(plot, currentX + 14, 491, '任务 A', 25, '#14232A');
  label(plot, left + span - 112, 585, '时间 →', 25, secondary);
  if (state.result_visible) {
    label(plot, currentX, 550, '调整后', 24, accent);
    label(plot, left + 100, 610, '任务相同，安排时段改变', 26, secondary);
  }

  for (const [index, caveat] of (overlay.caveats ?? []).entries()) {
    const card = svg(parent, 'g', { opacity: closure * state.caveat_progress[index] });
    const y = 190 + index * 160;
    box(card, 40, y, width - 80, 116, '#1B3443', 8);
    box(card, 40, y, 4, 116, accent);
    label(card, 64, y + 68, caveat.text, 36);
  }
}

function drawStatus(parent, overlay, state, width) {
  const reference = overlay.reference;
  if (reference) {
    svg(parent, 'image', { href: encodeURI(reference.asset), x: 40, y: 140, width: width - 80, height: 195 });
    label(parent, 40, 370, reference.label, 25, secondary);
  }
  for (const [index, card] of overlay.cards.entries()) {
    const row = svg(parent, 'g', { opacity: state.card_progress[index] });
    const y = reference ? 380 + index * 112 : 165 + index * 142;
    line(row, 40, y, width - 40, y, '#3E596A');
    if (overlay.status_label_mode !== 'header') {
      label(row, 40, y + (reference ? 24 : 32), statuses[card.status], reference ? 20 : 22, accent);
    }
    label(row, 40, y + (reference ? 54 : 72), card.title, reference ? 26 : 29);
    label(row, 40, y + (reference ? 92 : 112), card.detail, 32);
  }
}

export async function prepareOverlay(layer, directing) {
  const overlays = new Map(directing.overlays.map((item) => [item.overlay_id, item]));
  const probe = svg(layer, 'g', { visibility: 'hidden' });
  for (const overlay of overlays.values()) {
    const width = overlay.panel[2];
    const texts = [[overlay.title, 42, width - 80], [overlay.identity, 26, width - 80]];
    if (overlay.kind === 'cavern-flex-v3') {
      texts.push([overlay.task.label, 30, width - 150]);
      texts.push(...(overlay.caveats ?? []).map(({ text }) => [text, 36, width - 120]));
    } else {
      for (const card of overlay.cards) {
        texts.push([card.title, overlay.reference ? 26 : 29, width - 120], [card.detail, 32, width - 120]);
      }
      if (overlay.reference) {
        const image = new Image();
        image.src = encodeURI(overlay.reference.asset);
        await image.decode();
        texts.push([overlay.reference.label, 25, width - 100]);
      }
    }
    for (const [text, size, available] of texts) {
      const measured = label(probe, 0, 0, text, size);
      if (measured.getComputedTextLength() > available + 1) {
        throw new Error(`Joint overlay ${overlay.overlay_id} exceeds its width: ${text}`);
      }
    }
  }
  probe.remove();

  return (frame) => {
    const current = directing.frames[frame];
    if (!current) throw new Error(`Missing joint overlay frame ${frame}`);
    layer.replaceChildren();
    for (const state of current.overlays) {
      const overlay = overlays.get(state.overlay_id);
      if (!overlay) throw new Error(`Unknown joint overlay ${state.overlay_id}`);
      const [x, y, width, height] = overlay.panel;
      const inkLayer = svg(layer, 'g', { opacity: state.panel_progress });
      const anchor = current.anchor;
      if (anchor.visible && anchor.x >= 0 && anchor.x < x - 24 && anchor.y >= 100 && anchor.y < 880) {
        const guide = svg(inkLayer, 'g', { fill: 'none', stroke: teal, 'stroke-width': 2, opacity: 0.7 });
        svg(guide, 'circle', { cx: anchor.x, cy: anchor.y, r: 6 });
        svg(guide, 'path', { d: `M ${anchor.x + 8} ${anchor.y} H ${x - 28} V ${y + 66} H ${x}` });
      }
      const panel = svg(inkLayer, 'g', { transform: `translate(${x},${y + (1 - state.panel_progress) * 14})` });
      box(panel, 0, 0, width, height, '#10222E', 12);
      box(panel, 0, 0, width, 3, accent);
      const policy = (state.policy_progress ?? 0) > 0.5;
      label(panel, 40, 64, policy ? '政策方向' : overlay.title, 42);
      label(panel, 40, 108, policy ? '政策探索 · 非投产证明' : overlay.identity, 26, secondary);
      if (overlay.kind === 'cavern-flex-v3') drawFlex(panel, overlay, state, width);
      else drawStatus(panel, overlay, state, width);
    }
  };
}
