  function animate(duration, render) {
    return new Promise(resolve => {
      const start = performance.now();
      function frame(now) {
        const progress = Math.min(1, (now - start) / duration);
        render(progress);
        if (progress < 1) requestAnimationFrame(frame);
        else resolve();
      }
      render(0);
      requestAnimationFrame(frame);
    });
  }

  async function resolve() {
    for (let combo = 1; ; combo++) {
      const matches = findMatches();
      if (matches.size === 0) break;
      await animate(400, progress => {
        const pop = Math.max(0, (progress - 0.4) / 0.6);
        draw({ matches, pop });
      });
      score += matches.size * 10 * combo;

      const falling = new Map();
      const refills = [];
      for (let c = 0; c < N; c++) {
        let destination = N - 1;
        for (let r = N - 1; r >= 0; r--) {
          if (matches.has(r + ',' + c)) continue;
          grid[destination][c] = grid[r][c];
          if (destination !== r) falling.set(destination + ',' + c, r);
          destination--;
        }
        const gap = destination + 1;
        for (let r = destination; r >= 0; r--) {
          grid[r][c] = -1;
          refills.push({ row: r, column: c, value: rand(), from: r - gap });
        }
      }

      if (falling.size) {
        await animate(340, progress => draw({ fromRows: falling, progress: progress ** 2 }));
      } else {
        draw();
      }

      const entering = new Map();
      for (const { row, column, value, from } of refills) {
        grid[row][column] = value;
        entering.set(row + ',' + column, from);
      }
      await animate(300, progress => draw({ fromRows: entering, progress: progress ** 2 }));
    }
    scoreEl.textContent = String(score);
    if (score > best) { best = score; bestEl.textContent = String(best); try { localStorage.setItem(BEST_KEY, String(best)); } catch (e) {} }
  }
