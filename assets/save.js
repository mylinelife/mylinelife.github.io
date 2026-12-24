(function () {
  var out = document.querySelector('.arkan-form [id$="-out"],#ny-out');
  if (!out || !window.HTMLCanvasElement) return;
  var W = 1080, P = 60, GAP = 24, IN = 32;
  var box = document.createElement('div'), btn = document.createElement('button');
  box.hidden = true;
  box.style.marginTop = '18px';
  btn.type = 'button';
  btn.className = 'btn btn-sm';
  btn.textContent = 'Сохранить картинку';
  box.appendChild(btn);
  out.after(box);

  function family(el) { return getComputedStyle(el).fontFamily; }

  function wrap(ctx, text, width) {
    var lines = [], line = '';
    text.split(/\s+/).forEach(function (word) {
      var next = line ? line + ' ' + word : word;
      if (line && ctx.measureText(next).width > width) { lines.push(line); line = word; } else line = next;
    });
    if (line) lines.push(line);
    return lines;
  }

  function block(ctx, el, style, width) {
    ctx.font = style.font;
    return { lines: wrap(ctx, el.textContent.trim().replace(/^[\d+]+ = /, '').replace(style.cut || '', ''), width), style: style };
  }

  function height(blocks) {
    return blocks.reduce(function (sum, b) { return sum + b.lines.length * b.style.lh + b.style.after; }, 0);
  }

  function write(ctx, blocks, x, y) {
    blocks.forEach(function (b) {
      ctx.font = b.style.font;
      ctx.fillStyle = b.style.color;
      b.lines.forEach(function (line) { ctx.fillText(line, x, y + b.style.lh * 0.76); y += b.style.lh; });
      y += b.style.after;
    });
  }

  function picture(svg) {
    if (!svg) return Promise.resolve(null);
    var copy = svg.cloneNode(true), img = new Image();
    copy.setAttribute('xmlns', 'http://www.w3.org/2000/svg');
    copy.setAttribute('width', 680);
    copy.setAttribute('height', 590);
    copy.setAttribute('font-family', 'Arial,sans-serif');
    copy.removeAttribute('style');
    return new Promise(function (ok, fail) {
      img.onload = function () { ok(img); };
      img.onerror = fail;
      img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(new XMLSerializer().serializeToString(copy));
    });
  }

  function draw(img) {
    var h1 = document.querySelector('h1'), head = family(h1), body = family(document.body);
    var S = {
      title: { font: '700 54px ' + head, color: '#f5dca8', lh: 62, after: 34, cut: /:.*$/ },
      eyebrow: { font: '600 24px ' + body, color: '#e8c27a', lh: 32, after: 8 },
      h3: { font: '700 38px ' + head, color: '#efe9ff', lh: 46, after: 10 },
      p: { font: '400 26px ' + body, color: '#d8d0ec', lh: 37, after: 10 },
      foot: { font: '600 28px ' + body, color: '#f5dca8', lh: 38, after: 4 },
      small: { font: '400 22px ' + body, color: '#b5abd1', lh: 30, after: 0 }
    };
    var canvas = document.createElement('canvas'), ctx = canvas.getContext('2d');
    var items = [].slice.call(out.querySelectorAll('.daily-in')), cols = items.length > 4 ? 2 : 1;
    var cw = (W - 2 * P - (cols - 1) * GAP) / cols;
    var title = [block(ctx, h1, S.title, W - 2 * P)];
    var top = P + height(title), y = top + (img ? 590 + GAP : 0);
    var cards = items.map(function (item) {
      var parts = [].slice.call(item.querySelectorAll('.eyebrow,h3,p:not(.note)'));
      return parts.map(function (el) {
        return block(ctx, el, S[el.classList.contains('eyebrow') ? 'eyebrow' : el.tagName.toLowerCase()], cw - 2 * IN);
      });
    });
    var places = [];
    for (var i = 0; i < cards.length; i += cols) {
      var row = cards.slice(i, i + cols), h = Math.max.apply(null, row.map(height)) + 2 * IN;
      row.forEach(function (c, n) { places.push({ c: c, x: P + n * (cw + GAP), y: y, h: h }); });
      y += h + GAP;
    }
    var foot = [
      { lines: ['mylinelife.ru'], style: S.foot },
      { lines: ['Развлекательный материал, не предсказание'], style: S.small }
    ];
    canvas.width = W;
    canvas.height = Math.ceil(y + 16 + height(foot) + P);
    ctx.fillStyle = '#120d1f';
    ctx.fillRect(0, 0, W, canvas.height);
    write(ctx, title, P, P);
    if (img) ctx.drawImage(img, (W - 680) / 2, top, 680, 590);
    places.forEach(function (p) {
      ctx.fillStyle = '#221a3a';
      ctx.fillRect(p.x, p.y, cw, p.h);
      ctx.strokeStyle = '#3a2f5c';
      ctx.lineWidth = 2;
      ctx.strokeRect(p.x, p.y, cw, p.h);
      write(ctx, p.c, p.x + IN, p.y + IN);
    });
    write(ctx, foot, P, y + 16);
    return new Promise(function (ok, fail) {
      canvas.toBlob(function (blob) { if (blob) ok(URL.createObjectURL(blob)); else fail(); }, 'image/png');
    });
  }

  function reset() {
    var old = box.querySelector('img');
    if (old) URL.revokeObjectURL(old.src);
    while (btn.nextSibling) btn.nextSibling.remove();
    box.hidden = !out.querySelector('.daily-in');
  }

  function note(text) {
    var p = document.createElement('p');
    p.className = 'muted';
    p.style.marginTop = '12px';
    p.setAttribute('role', 'status');
    p.textContent = text;
    box.appendChild(p);
  }

  btn.addEventListener('click', function () {
    var svg = out.querySelector('svg');
    btn.disabled = true;
    Promise.all([picture(svg), document.fonts ? document.fonts.ready : null]).then(function (r) {
      return draw(r[0]);
    }).then(function (url) {
      var a = document.createElement('a'), img = new Image();
      reset();
      note('Если файл не скачался, удержи картинку пальцем и выбери «Сохранить».');
      img.src = url;
      img.alt = 'Картинка с результатом расчёта';
      img.style.cssText = 'display:block;width:100%;max-width:320px;height:auto;margin-top:12px;border:1px solid var(--line);border-radius:12px';
      box.appendChild(img);
      a.href = url;
      a.download = 'mylinelife-' + (location.pathname.split('/').filter(Boolean).pop() || 'result') + '.png';
      document.body.appendChild(a);
      a.click();
      a.remove();
      if (window.ym) ym(113777002, 'reachGoal', 'save_image');
    }).catch(function () {
      reset();
      note('Не получилось создать картинку. Сделай снимок экрана.');
    }).then(function () { btn.disabled = false; });
  });

  new MutationObserver(reset).observe(out, { childList: true });
  reset();
})();
