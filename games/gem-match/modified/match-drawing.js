        const marked = motion?.matches?.has(r + ',' + c);
        ctx.save();
        if (marked) {
          const scale = 1 + 0.35 * motion.pop;
          ctx.translate(x + TILE / 2, y + TILE / 2);
          ctx.scale(scale, scale);
          ctx.translate(-x - TILE / 2, -y - TILE / 2);
          ctx.globalAlpha = 1 - motion.pop;
          ctx.strokeStyle = '#fff4bc';
          ctx.lineWidth = 4;
          roundRect(ctx, x + 3, y + 3, TILE - 6, TILE - 6, 9);
          ctx.stroke();
        }
