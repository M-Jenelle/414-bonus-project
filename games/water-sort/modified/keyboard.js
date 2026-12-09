  var cursor = 0;

  function focusTube(index) {
    const target = tubesEl.children[index];
    if (!target) return;
    if (tubesEl.children[cursor]) tubesEl.children[cursor].tabIndex = -1;
    cursor = index;
    target.tabIndex = 0;
    target.focus({ preventScroll: true });
  }

  function focusAdjacentRow(direction) {
    const tubes = Array.from(tubesEl.children);
    const current = tubes[cursor];
    const rows = Array.from(new Set(tubes.map(tube => tube.offsetTop))).sort((a, b) => a - b);
    const row = rows[rows.indexOf(current.offsetTop) + direction];
    if (row === undefined) return;
    const distance = tube => Math.abs(tube.offsetLeft - current.offsetLeft);
    const closest = tubes.filter(tube => tube.offsetTop === row)
      .reduce((a, b) => distance(b) < distance(a) ? b : a);
    focusTube(Number(closest.dataset.i));
  }

  window.addEventListener('keydown', function (event) {
    if (!started || won || event.defaultPrevented || event.altKey || event.ctrlKey || event.metaKey) return;
    const key = String(event.key || '').toLowerCase();
    if (event.target.closest?.('input, textarea, select, [contenteditable]')) return;

    if (key >= '0' && key <= '9') {
      const index = key === '0' ? 9 : Number(key) - 1;
      if (index < tubes.length) {
        focusTube(index);
        tapTube(index);
      }
    } else if (key === 'arrowleft' || key === 'a') {
      focusTube((cursor - 1 + tubes.length) % tubes.length);
    } else if (key === 'arrowright' || key === 'd') {
      focusTube((cursor + 1) % tubes.length);
    } else if (key === 'arrowup' || key === 'arrowdown') {
      focusAdjacentRow(key === 'arrowup' ? -1 : 1);
    } else if (key === 'enter' || key === ' ') {
      if (event.target.closest?.('button, a')) return;
      if (!event.repeat) {
        focusTube(cursor);
        tapTube(cursor);
      }
    } else if (key === 'escape') {
      sel = -1;
      paint();
    } else if (key === 'u' || key === 'z') {
      undo();
    } else if (key === 'r') {
      restart();
    } else {
      return;
    }
    event.preventDefault();
  });
