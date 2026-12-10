/* Dear Diary — frontend logic & live API integration */
(() => {
  const $ = id => document.getElementById(id);
  const I = (d, s = 18, w = 1.7) =>
    `<svg class="ic" width="${s}" height="${s}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${d}</svg>`;

  const ICON = {
    flower: '<circle cx="12" cy="12" r="2"/><circle cx="12" cy="6.5" r="3"/><circle cx="17.2" cy="10.3" r="3"/><circle cx="15.2" cy="16.5" r="3"/><circle cx="8.8" cy="16.5" r="3"/><circle cx="6.8" cy="10.3" r="3"/>',
    heart: '<path d="M12 20s-7-4.5-7-10a4 4 0 0 1 7-2.5A4 4 0 0 1 19 10c0 5.5-7 10-7 10z"/>',
    moon: '<path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z"/>',
    feather: '<path d="M20 4C12 4 6 10 6 18l-2 2M6 18c8 0 14-6 14-14M9 15h6M12 12h5"/>',
    send: '<path d="M4 12l16-8-6 16-3-7-7-1z"/>',
    music: '<path d="M9 18V6l10-2v12"/><circle cx="7" cy="18" r="2"/><circle cx="17" cy="16" r="2"/>',
    play: '<path d="M8 5l11 7-11 7z"/>',
    video: '<rect x="3" y="6" width="18" height="12" rx="3"/><path d="M10 9.5l5 2.5-5 2.5z"/>',
    mail: '<rect x="3" y="6" width="18" height="13" rx="2"/><path d="M3 7l9 6 9-6"/>',
    phone: '<path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2z"/>'
  };

  /* Avatar SVGs */
  const FACE = sk => `<ellipse cx="20" cy="22" rx="11.5" ry="11" fill="${sk}"/>`;
  const EARS = sk => `<ellipse cx="8.6" cy="23" rx="1.8" ry="2.4" fill="${sk}"/><ellipse cx="31.4" cy="23" rx="1.8" ry="2.4" fill="${sk}"/>`;
  const EYES = `<ellipse cx="15" cy="23" rx="3.4" ry="3.9" fill="#1E1A18"/><ellipse cx="25" cy="23" rx="3.4" ry="3.9" fill="#1E1A18"/><circle cx="16.2" cy="21.6" r="1.1" fill="#FFFFFF"/><circle cx="26.2" cy="21.6" r="1.1" fill="#FFFFFF"/><circle cx="14.2" cy="24.7" r=".5" fill="#FFFFFF"/><circle cx="24.2" cy="24.7" r=".5" fill="#FFFFFF"/><path d="M11.8 21.4l-1.3-.8M12.2 20.1l-1-1.1M28.2 21.4l1.3-.8M27.8 20.1l1-1.1" stroke="#1E1A18" stroke-width=".7" stroke-linecap="round"/><ellipse cx="12.4" cy="27.6" rx="2.8" ry="1.7" fill="#E79AA6" opacity=".55"/><ellipse cx="27.6" cy="27.6" rx="2.8" ry="1.7" fill="#E79AA6" opacity=".55"/><ellipse cx="20" cy="26.3" rx=".7" ry=".5" fill="#D98C8C"/><path d="M19.2 29 Q20 29.5 20.8 29" stroke="#8C5260" stroke-width=".7" fill="none" stroke-linecap="round"/>`;
  const BODY = c => `<path d="M13.5 40 C13.5 34.5 26.5 34.5 26.5 40Z" fill="${c}"/>`;
  const AV = inner => `<svg width="40" height="40" viewBox="0 0 40 40" aria-hidden="true">${inner}</svg>`;

  const SIS = AV(
    `<path d="M7 20 C7 6 33 6 33 20 L34 40 L6 40Z" fill="#2B2420"/>` +
    BODY('#F4F1EA') +
    FACE('#F2CDB0') +
    `<path d="M8.5 21 C8.5 9 19 8 20 11 C21 8 31.5 9 31.5 21 C29 15 24 13.5 20 13.5 C16 13.5 11 15 8.5 21Z" fill="#2B2420"/>` +
    EYES +
    `<circle cx="29.5" cy="13.5" r="2.1" fill="#D9BAC0"/><circle cx="29.5" cy="13.5" r=".8" fill="#F4F1EA"/>`
  );

  const AVS = [
    AV(
      `<path d="M7 21 C6 7 34 7 33 21 C35 27 32 31 34 37 L6 37 C8 31 5 27 7 21Z" fill="#3B2A20"/>` +
      BODY('#D9BAC0') +
      FACE('#F5D3B8') +
      `<path d="M8.5 22 C8 10 30 7 31.5 20 C27 14 22 15 17 12.5 C14 16 11 18 8.5 22Z" fill="#3B2A20"/>` +
      EYES +
      `<ellipse cx="11.5" cy="15" rx="2.3" ry="1.1" transform="rotate(-35 11.5 15)" fill="#B8BF80"/>`
    ),
    AV(
      `<path d="M8 22 C7 8 33 8 32 22 L32.5 32 L7.5 32Z" fill="#8A4A2B"/>` +
      BODY('#B8BF80') +
      FACE('#EBC3A0') +
      `<path d="M8.6 21.5 C8.6 10 31.4 10 31.4 21.5 L31 18 C27 16.6 13 16.6 9 18Z" fill="#8A4A2B"/>` +
      EYES +
      `<circle cx="13" cy="25.6" r=".35" fill="#A0623F"/><circle cx="14.4" cy="26.2" r=".35" fill="#A0623F"/><circle cx="25.6" cy="26.2" r=".35" fill="#A0623F"/><circle cx="27" cy="25.6" r=".35" fill="#A0623F"/>`
    ),
    AV(
      BODY('#BFBC95') +
      EARS('#C68E64') +
      FACE('#C68E64') +
      `<g fill="#241C1A"><circle cx="10" cy="17" r="3.2"/><circle cx="13" cy="12.5" r="3.4"/><circle cx="17.5" cy="10" r="3.4"/><circle cx="22.5" cy="10" r="3.4"/><circle cx="27" cy="12.5" r="3.4"/><circle cx="30" cy="17" r="3.2"/><circle cx="20" cy="12.5" r="4"/><circle cx="15" cy="14.5" r="3"/><circle cx="25" cy="14.5" r="3"/></g>` +
      EYES
    ),
    AV(
      BODY('#70735F') +
      EARS('#E9BC94') +
      FACE('#E9BC94') +
      `<path d="M9 20 C10 15.5 14 17.5 16 15.5 C18 18.5 22 16.5 24 18.5 C26 16.5 29 17.5 31 20 L31 17 L9 17Z" fill="#7A5638"/><path d="M8 18 C8 6.5 32 6.5 32 18Z" fill="#B8BF80"/><rect x="7.5" y="16" width="25" height="3.6" rx="1.8" fill="#A5AC6E"/><circle cx="20" cy="6.6" r="2.3" fill="#A5AC6E"/>` +
      EYES
    )
  ];

  let buddy = 0;

  /* Flower SVGs */
  const petals = (n, rx, ry, dist, fill, stroke, r0) => {
    let s = '';
    for (let i = 0; i < n; i++) {
      s += `<ellipse cx="50" cy="${50 - dist}" rx="${rx}" ry="${ry}" fill="${fill}" stroke="${stroke}" stroke-width="1" transform="rotate(${r0 + i * 360 / n} 50 50)"/>`;
    }
    return s;
  };

  const FL = {
    hibiscus: {
      name: 'hibiscus',
      displayName: 'hibiscus',
      svg: petals(5, 17, 24, 20, '#E8A5B4', '#C27788', 0) +
        '<circle cx="50" cy="50" r="7" fill="#9E3B52"/><path d="M50 50 L64 26" stroke="#F2D29B" stroke-width="2.5" stroke-linecap="round"/><circle cx="65" cy="24" r="3" fill="#D8A13A"/><circle cx="61" cy="22" r="2" fill="#B5432F"/>'
    },
    lily: {
      name: 'lily',
      displayName: 'lily',
      svg: petals(6, 9, 26, 20, '#FFFFFF', '#BFBC95', 0) +
        petals(6, 3, 14, 16, '#F4C0D1', 'none', 0) +
        '<circle cx="50" cy="50" r="5" fill="#B8BF80"/>'
    },
    peony: {
      name: 'peony',
      displayName: 'peony',
      svg: petals(8, 14, 18, 22, '#F4C0D1', '#D4537E', 0) +
        petals(7, 11, 14, 14, '#ED93B1', '#D4537E', 20) +
        petals(5, 8, 10, 7, '#E57FA0', '#C2577A', 10) +
        '<circle cx="50" cy="50" r="5" fill="#D4537E"/>'
    },
    lavender: {
      name: 'lavender',
      displayName: 'lavender',
      svg: '<path d="M50 92 C50 70 48 45 50 14 M50 70 C40 66 34 60 30 52 M50 70 C60 66 66 60 70 52" stroke="#70735F" stroke-width="2.5" fill="none" stroke-linecap="round"/>' +
        [14, 22, 30, 38, 46, 54].map((y, i) => `<ellipse cx="${i % 2 ? 54 : 46}" cy="${y}" rx="5" ry="7" fill="#AFA9EC" stroke="#7F77DD" stroke-width="1"/>`).join('') +
        '<ellipse cx="30" cy="50" rx="4" ry="6" fill="#AFA9EC"/><ellipse cx="70" cy="50" rx="4" ry="6" fill="#AFA9EC"/>'
    },
    rose: {
      name: 'rose',
      displayName: 'rose',
      svg: petals(6, 15, 17, 18, '#D9BAC0', '#B07884', 0) +
        petals(5, 11, 12, 10, '#C99AA4', '#9E6371', 30) +
        '<path d="M44 50 C44 42 56 42 56 50 C56 56 47 56 47 50 C47 46 53 46 53 50" stroke="#8C5260" stroke-width="2" fill="none"/>'
    }
  };

  const flSvg = (k, s) => `<svg width="${s}" height="${s}" viewBox="0 0 100 100" aria-hidden="true">${(FL[k] || FL.rose).svg}</svg>`;

  /* Colors */
  const COL = {
    rose: { bg: '#D9BAC0', flap: '#C9A3AB', ink: '#3F4134', lace: '#F7EEF0', name: 'dusty rose' },
    sage: { bg: '#B8BF80', flap: '#A5AC6E', ink: '#2E3020', lace: '#F0F2DE', name: 'sage' },
    khaki: { bg: '#BFBC95', flap: '#ADA982', ink: '#3F4134', lace: '#F3F1E6', name: 'khaki' },
    olive: { bg: '#6B705C', flap: '#595D4A', ink: '#FAF7EE', lace: '#E2E5D0', name: 'olive' },
    cream: { bg: '#F4F1EA', flap: '#E3DFD3', ink: '#3F4134', lace: '#FFFFFF', name: 'cream' }
  };

  let col = 'rose', trim = 'lace', seal = 'flower';
  const done = { color: false, name: false, seal: false, avatar: false };
  const order = ['color', 'name', 'seal', 'avatar'];

  const env = $('env'), wrap = $('wrap'), canvas = $('canvas'), dt = $('date');
  dt.value = new Date().toISOString().slice(0, 10);

  const fmt = v => {
    if (!v) return '';
    return new Date(v + 'T12:00:00').toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' }).toLowerCase();
  };
  const shortd = v => {
    if (!v) return '';
    return new Date(v + 'T12:00:00').toLocaleDateString('en-US', { month: 'short', day: 'numeric' }).toLowerCase();
  };
  const wait = ms => new Promise(r => setTimeout(r, ms));

  /* Scale dynamically to fill desktop screen comfortably */
  let H = 420, S = 1.65;
  function fit() {
    const vw = document.documentElement.clientWidth;
    const vh = window.innerHeight || document.documentElement.clientHeight;

    // Available width for the envelope component
    const availW = Math.min(960, vw - 40);
    // Available height for the main content area (accounting for header + padding)
    const availH = Math.max(420, vh - 130);

    // Desktop scale targets (1.35x - 1.95x)
    let targetS = (vw >= 1400) ? 1.9 : (vw >= 1100) ? 1.75 : (vw >= 850) ? 1.55 : (vw >= 640) ? 1.3 : (availW / 480);
    
    // Fit within screen bounds
    const maxSW = availW / 480;
    const maxSH = availH / H;

    S = Math.min(targetS, maxSW);
    if (maxSH > 0.6) {
      S = Math.min(S, maxSH);
    }
    S = Math.max(0.75, Math.min(2.0, S));

    canvas.style.transform = `scale(${S})`;
    wrap.style.width = `${480 * S}px`;
    wrap.style.height = `${H * S}px`;
  }

  function setH(h) {
    H = h;
    fit();
  }

  window.addEventListener('resize', fit);
  fit();

  /* Build controls */
  Object.keys(COL).forEach(k => {
    const b = document.createElement('button');
    b.className = 'dot';
    b.dataset.c = k;
    b.style.background = COL[k].bg;
    b.setAttribute('aria-label', COL[k].name);
    b.onclick = () => {
      col = k;
      done.color = true;
      paint();
      guide();
    };
    $('colors').appendChild(b);
  });

  Object.keys(ICON).slice(0, 4).forEach(k => {
    const b = document.createElement('button');
    b.className = 'mini';
    b.dataset.seal = k;
    b.setAttribute('aria-label', `${k} seal`);
    b.innerHTML = I(ICON[k], 15, 1.8);
    b.onclick = () => {
      seal = k;
      done.seal = true;
      paint();
      guide();
    };
    $('seals').appendChild(b);
  });

  AVS.forEach((s, i) => {
    const b = document.createElement('button');
    b.className = 'mini avb';
    b.dataset.av = i;
    b.setAttribute('aria-label', `look ${i + 1}`);
    b.innerHTML = `<span class="avmini">${s}</span>`;
    b.onclick = () => {
      buddy = i;
      done.avatar = true;
      paint();
      guide();
    };
    $('avs').appendChild(b);
  });

  let nt;
  $('name').oninput = () => {
    clearTimeout(nt);
    paint();
    if ($('name').value.trim()) {
      nt = setTimeout(() => {
        done.name = true;
        guide();
      }, 900);
    }
  };
  $('name').onkeydown = e => {
    if (e.key === 'Enter' && $('name').value.trim()) {
      clearTimeout(nt);
      done.name = true;
      guide();
    }
  };
  dt.oninput = paint;

  $('sendBtn').innerHTML = I(ICON.send, 19, 1.8);
  $('headAv').innerHTML = SIS;
  $('endBtn').insertAdjacentHTML('afterbegin', I(ICON.mail, 16, 1.8));

  function paint() {
    const c = COL[col];
    $('ff').style.background = c.bg;
    $('ff').style.color = c.ink;
    $('fbody').style.background = c.flap;
    $('fpocket').style.background = c.bg;
    $('flap').style.background = c.bg;
    $('flap').style.filter = 'brightness(.96)';
    $('fromb').style.color = c.ink;
    $('fromb').textContent = 'from: ' + ($('name').value.trim() || 'me');

    ['l1', 'l2'].forEach(i => {
      $(i).setAttribute('stroke', c.lace);
      $(i).style.display = trim === 'lace' ? '' : 'none';
    });

    $('seal1').innerHTML = I(ICON[seal], 28, 1.6);
    $('stampi').innerHTML = I(ICON[seal], 26, 1.6);
    $('pld').textContent = fmt(dt.value);
    $('chd').textContent = fmt(dt.value) + ' · always listening';
    if ($('dateDisplay')) {
      $('dateDisplay').textContent = fmt(dt.value);
    }

    document.querySelectorAll('.dot').forEach(s => s.classList.toggle('on', s.dataset.c === col));
    document.querySelectorAll('[data-seal]').forEach(s => s.classList.toggle('on', s.dataset.seal === seal));
    document.querySelectorAll('[data-av]').forEach(s => s.classList.toggle('on', done.avatar && +s.dataset.av === buddy));
  }

  const prep = sel => document.querySelectorAll(sel).forEach(p => {
    const L = p.getTotalLength();
    p.style.transition = 'none';
    p.style.strokeDasharray = L;
    p.style.strokeDashoffset = L;
    p.getBoundingClientRect();
    p.style.transition = '';
  });

  const cta = $('cta');
  function guide() {
    const next = order.find(k => !done[k]);
    const lim = next ? order.indexOf(next) : order.length;
    order.forEach((k, i) => {
      const el = document.querySelector(`.step[data-s="${k}"]`);
      if (el) el.classList.toggle('show', i <= lim);
    });
    
    const allDone = order.every(k => done[k]);
    document.querySelectorAll('.doo .g').forEach(g => {
      const on = !allDone && g.dataset.s === next;
      g.classList.toggle('on', on);
      const p = g.querySelector('path');
      if (p) p.style.strokeDashoffset = on ? 0 : p.getTotalLength();
    });

    const ready = allDone || done.color;
    if (ready && !cta.classList.contains('show')) {
      cta.classList.add('show');
    }
  }

  prep('.doo path');

  /* Chat state */
  let chatMessages = [];
  let support_mode = 'unknown';
  let gentle = false;
  let recs_given = [];
  let shown = [];

  const msgs = $('msgs'), ta = $('ta'), sendBtn = $('sendBtn');

  function addRow(who) {
    const r = document.createElement('div');
    r.className = `row ${who}`;
    const av = document.createElement('div');
    av.className = `av ${who}`;
    av.innerHTML = who === 'sis' ? SIS : (AVS[buddy] || AVS[0]);
    const b = document.createElement('div');
    b.className = 'bub';
    r.appendChild(av);
    r.appendChild(b);
    msgs.appendChild(r);
    msgs.scrollTop = msgs.scrollHeight;
    return b;
  }

  function typeReply(bubbleEl, replyText, song, video, isGentle) {
    bubbleEl.textContent = '';
    const sp = document.createElement('span');
    bubbleEl.appendChild(sp);
    let i = 0;
    const tk = setInterval(() => {
      i += 2;
      sp.textContent = replyText.slice(0, i);
      msgs.scrollTop = msgs.scrollHeight;
      if (i >= replyText.length) {
        clearInterval(tk);
        sp.textContent = replyText;

        /* Append Spotify song card if present */
        if (song) {
          const k = document.createElement('a');
          k.className = 'stk link-card';
          k.href = song.url || '#';
          k.target = '_blank';
          k.rel = 'noopener noreferrer';
          k.innerHTML = `
            ${song.art ? `<img src="${song.art}" class="stk-art" alt="album art" />` : `<div class="sq">${I(ICON.music, 18, 1.8)}</div>`}
            <div style="flex:1;min-width:0">
              <div class="a" style="white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${song.title}</div>
              <div class="b" style="font-size:14px;color:#70735F;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${song.artist} · spotify</div>
            </div>
            ${I(ICON.play, 18, 1.8)}
          `;
          bubbleEl.appendChild(k);
        }

        /* Append YouTube video card if present */
        if (video) {
          const vUrl = video.video_id ? `https://www.youtube.com/watch?v=${video.video_id}` : '#';
          const k = document.createElement('a');
          k.className = 'stk link-card';
          k.href = vUrl;
          k.target = '_blank';
          k.rel = 'noopener noreferrer';
          k.innerHTML = `
            ${video.thumbnail ? `<img src="${video.thumbnail}" class="stk-art" alt="video thumbnail" />` : `<div class="sq">${I(ICON.video, 18, 1.8)}</div>`}
            <div style="flex:1;min-width:0">
              <div class="a" style="white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${video.title}</div>
              <div class="b" style="font-size:14px;color:#70735F;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${video.channel} · youtube</div>
            </div>
            ${I(ICON.play, 18, 1.8)}
          `;
          bubbleEl.appendChild(k);
        }

        /* Append 988 Crisis Lifeline help card if in gentle mode / crisis */
        if (isGentle) {
          const h = document.createElement('div');
          h.className = 'help';
          h.innerHTML = `
            <div style="display:flex;align-items:center;gap:6px;font-weight:bold;margin-bottom:4px">
              ${I(ICON.phone, 16, 1.8)} <span>call or text 988</span>
            </div>
            <div>the suicide &amp; crisis lifeline (us) is free, confidential, and available 24/7. you can also chat online at 988lifeline.org.</div>
          `;
          bubbleEl.appendChild(h);
        }

        msgs.scrollTop = msgs.scrollHeight;
        sendBtn.disabled = false;
        $('endBtn').disabled = false;
      }
    }, 16);
  }

  async function send() {
    const t = ta.value.trim();
    if (!t) return;
    sendBtn.disabled = true;
    $('endBtn').disabled = true;

    // Display user bubble
    addRow('me').textContent = t;
    chatMessages.push({ role: 'user', text: t });
    ta.value = '';

    // Add typing indicator bubble for Big Sis
    const sisBubble = addRow('sis');
    sisBubble.innerHTML = '<span class="dots"><span></span><span></span><span></span></span>';

    try {
      const res = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          messages: chatMessages,
          support_mode: support_mode,
          recs_given: recs_given
        })
      });

      if (!res.ok) {
        throw new Error(`HTTP ${res.status}`);
      }

      const data = await res.json();
      support_mode = data.support_mode || support_mode;
      gentle = !!data.gentle;

      if (data.song) {
        recs_given.push({ type: 'song', title: data.song.title, subtitle: data.song.artist, url: data.song.url });
        shown.push(['music', data.song.title, data.song.artist, data.song.url]);
      }
      if (data.video) {
        const vUrl = `https://www.youtube.com/watch?v=${data.video.video_id}`;
        recs_given.push({ type: 'video', title: data.video.title, subtitle: data.video.channel, url: vUrl });
        shown.push(['video', data.video.title, data.video.channel, vUrl]);
      }

      chatMessages.push({ role: 'sis', text: data.message });
      typeReply(sisBubble, data.message, data.song, data.video, data.gentle);
    } catch (err) {
      console.error('Chat API error:', err);
      const fallbackText = "i'm right here with you. you don't have to carry everything alone tonight. i'm listening, no pressure at all.";
      chatMessages.push({ role: 'sis', text: fallbackText });
      typeReply(sisBubble, fallbackText, null, null, true);
    }
  }

  sendBtn.onclick = send;
  ta.onkeydown = e => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      send();
    }
  };

  /* Open sequence */
  const chatL = $('chatL'), ci = $('ci');
  $('start').onclick = async () => {
    $('doo').classList.add('hide');
    cta.classList.add('hide');
    env.classList.add('turn');
    await wait(1050);
    env.classList.add('crack');
    await wait(400);
    env.classList.add('flip');
    await wait(400);
    env.classList.add('behind');
    await wait(100);
    setH(590);
    env.style.top = '300px';
    env.classList.add('half');
    await wait(1000);
    env.classList.add('full');
    await wait(1000);
    chatL.classList.add('on');
    env.classList.add('hidepl');
    await wait(60);
    env.classList.add('away');
    chatL.classList.add('big');
    setH(632);
    await wait(800);
    ci.classList.add('on');
    setTimeout(() => ta.focus(), 300);
  };

  /* Seal sequence */
  $('endBtn').onclick = async () => {
    $('endBtn').disabled = true;
    sendBtn.disabled = true;
    ci.classList.remove('on');
    await wait(350);
    chatL.classList.remove('big');
    env.classList.remove('away');
    setH(590);
    await wait(850);
    env.classList.remove('hidepl');
    chatL.classList.remove('on');
    await wait(60);
    env.classList.remove('half', 'full');
    await wait(1000);
    env.style.top = '70px';
    setH(420);
    await wait(700);
    env.classList.remove('flip', 'behind');
    await wait(800);
    $('msg').textContent = 'pick a flower to seal today’s letter';
    $('picker').classList.remove('gone');
  };

  Object.keys(FL).forEach(k => {
    const b = document.createElement('button');
    b.className = 'fl';
    b.innerHTML = flSvg(k, 56) + '<span></span>';
    b.querySelector('span').textContent = FL[k].displayName;
    b.onclick = () => pickFlower(k);
    $('picker').appendChild(b);
  });

  async function pickFlower(k) {
    $('picker').classList.add('gone');
    $('msg').textContent = '';
    $('tuck').innerHTML = flSvg(k, 100);
    env.classList.add('flower');
    await wait(550);
    env.classList.add('sealed');
    await wait(600);

    let summaryText = 'you opened a letter today and took a quiet moment to reflect with big sis.';
    let sessionMood = 'reflective';

    try {
      const res = await fetch('/api/seal', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ messages: chatMessages })
      });
      if (res.ok) {
        const data = await res.json();
        if (data.summary) summaryText = data.summary;
        if (data.mood) sessionMood = data.mood;
      }
    } catch (e) {
      console.warn('Seal API error, using fallback summary:', e);
    }

    saveLetter(k, summaryText, sessionMood);
    $('msg').textContent = `sealed with a ${FL[k].displayName} · saved to past letters`;
    $('doneRow').classList.remove('gone');
  }

  /* Storage */
  const KEY = 'dear-diary-letters';
  const load = () => {
    try {
      const v = localStorage.getItem(KEY);
      return v ? JSON.parse(v) : [];
    } catch (e) {
      return [];
    }
  };
  const store = a => {
    try {
      localStorage.setItem(KEY, JSON.stringify(a));
    } catch (e) {}
  };

  let letters = load();

  function saveLetter(flowerKey, summaryText, moodText) {
    letters.unshift({
      id: Date.now(),
      date: dt.value,
      flower: flowerKey,
      color: col,
      mood: moodText || 'reflective',
      summary: summaryText,
      recs: shown.slice()
    });
    store(letters);
  }

  function renderPast() {
    const L = $('plist');
    L.innerHTML = '';
    $('detailWrap').innerHTML = '';
    if (!letters.length) {
      L.innerHTML = '<div class="empty">no sealed letters yet. your first one will land here.</div>';
      return;
    }
    letters.forEach(l => {
      const b = document.createElement('button');
      b.className = 'pcard';
      b.innerHTML = `
        <div class="menv" style="background:${(COL[l.color] || COL.rose).bg}">
          ${flSvg(l.flower, 30)}
        </div>
        <div style="flex:1">
          <div class="d" style="font-size:19px"></div>
          <div class="m" style="font-size:15px;color:var(--muted)"></div>
        </div>
      `;
      b.querySelector('.d').textContent = fmt(l.date);
      b.querySelector('.m').textContent = `${l.mood} · sealed with a ${(FL[l.flower] || FL.rose).displayName}`;
      b.onclick = () => openLetter(l);
      L.appendChild(b);
    });
  }

  function openLetter(l) {
    const w = $('detailWrap');
    w.innerHTML = '';
    const d = document.createElement('div');
    d.className = 'detail';
    d.innerHTML = `
      <div style="display:flex;align-items:center;gap:12px">
        ${flSvg(l.flower, 54)}
        <div>
          <h3></h3>
          <div class="mm" style="font-size:16px;color:#70735F"></div>
        </div>
      </div>
      <p class="sm"></p>
      <div class="rc"></div>
    `;
    d.querySelector('h3').textContent = fmt(l.date);
    d.querySelector('.mm').textContent = `${l.mood} · ${(FL[l.flower] || FL.rose).displayName}`;
    d.querySelector('.sm').textContent = `big sis's summary: ${l.summary}`;

    const rc = d.querySelector('.rc');
    if (!l.recs || !l.recs.length) {
      rc.innerHTML = '<p style="color:#70735F;font-size:16px">no songs or videos this time, just talking.</p>';
    } else {
      l.recs.forEach(s => {
        const k = document.createElement('a');
        k.className = 'stk link-card';
        k.href = s[3] || '#';
        k.target = '_blank';
        k.rel = 'noopener noreferrer';
        k.innerHTML = `
          <div class="sq">${I(ICON[s[0] === 'video' ? 'video' : 'music'], 18, 1.8)}</div>
          <div style="flex:1;min-width:0">
            <div class="a" style="white-space:nowrap;overflow:hidden;text-overflow:ellipsis"></div>
            <div class="b" style="font-size:14px;color:#70735F;white-space:nowrap;overflow:hidden;text-overflow:ellipsis"></div>
          </div>
          ${I(ICON.play, 18, 1.8)}
        `;
        k.querySelector('.a').textContent = s[1];
        k.querySelector('.b').textContent = `${s[2]} · ${s[0] === 'video' ? 'youtube' : 'spotify'}`;
        rc.appendChild(k);
      });
    }
    w.appendChild(d);
    d.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }

  const showPast = () => {
    renderPast();
    $('mainView').classList.add('gone');
    $('pastView').classList.remove('gone');
    window.scrollTo({ top: 0 });
  };
  const showMain = () => {
    $('pastView').classList.add('gone');
    $('mainView').classList.remove('gone');
    fit();
  };

  $('pastBtn').onclick = showPast;
  $('viewPast').onclick = showPast;
  $('backBtn').onclick = showMain;

  /* New letter: keep envelope design, flip back to front */
  $('newLetter').onclick = async () => {
    $('doneRow').classList.add('gone');
    $('msg').textContent = '';
    env.classList.remove('sealed', 'flower');
    await wait(300);
    env.classList.remove('crack', 'turn');
    chatMessages = [];
    support_mode = 'unknown';
    gentle = false;
    recs_given = [];
    shown = [];
    msgs.querySelectorAll('.row').forEach(r => r.remove());
    $('doo').classList.remove('hide');
    cta.classList.remove('hide');
    guide();
  };

  paint();
  setTimeout(guide, 400);
})();
