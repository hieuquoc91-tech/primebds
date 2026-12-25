/* Nghe bản tin – mp3 giọng nam AI (VieNeu-TTS, giọng Hải Đăng); chưa có mp3 thì dùng giọng đọc của trình duyệt (ưu tiên giọng nam) */
(function () {
  var bars = document.querySelectorAll('.bt-listen');
  if (!bars.length) return;
  var RATES = [1, 1.25, 1.5, 0.85];

  function fmt(s) { s = Math.max(0, Math.round(s || 0)); return Math.floor(s / 60) + ':' + ('0' + s % 60).slice(-2); }

  function pickVoice() {
    var vs = (window.speechSynthesis && speechSynthesis.getVoices()) || [];
    var vi = vs.filter(function (v) { return /^vi/i.test(v.lang); });
    return vi.filter(function (v) { return /NamMinh|Nam Minh|\bAn\b|male|nam/i.test(v.name) && !/female|HoaiMy|Linh/i.test(v.name); })[0] || vi[0] || null;
  }

  function readText(sel) {
    var parts = [];
    document.querySelectorAll(sel).forEach(function (el) {
      var c = el.cloneNode(true);
      c.querySelectorAll('figure,figcaption,script,style').forEach(function (x) { x.remove(); });
      c.querySelectorAll('tr').forEach(function (tr) { tr.appendChild(document.createTextNode('. ')); });
      c.querySelectorAll('td,th').forEach(function (td) { td.appendChild(document.createTextNode(', ')); });
      c.querySelectorAll('p,li,h2,h3').forEach(function (p) { p.appendChild(document.createTextNode('. ')); });
      parts.push(c.textContent);
    });
    return parts.join('. ').replace(/TP\.\s?HCM/g, 'Thành phố Hồ Chí Minh').replace(/BĐS/g, 'bất động sản')
      .replace(/(\d)\s*[–-]\s*(\d)/g, '$1 đến $2').replace(/≈/g, 'khoảng ').replace(/m²/g, ' mét vuông')
      .replace(/\s+/g, ' ').replace(/(\.\s*){2,}/g, '. ');
  }

  bars.forEach(function (bar) {
    var play = bar.querySelector('.bl-play'), fill = bar.querySelector('.bl-bar i'),
        rateBtn = bar.querySelector('.bl-rate'), timeEl = bar.querySelector('.bl-time'),
        sub = bar.querySelector('.bl-info span'), src = bar.dataset.src, ri = 0, audio = null, tts = null;

    if (!src && !('speechSynthesis' in window)) {
      if (bar.dataset.href) { play.onclick = function () { location.href = bar.dataset.href; }; }
      else bar.hidden = true;
      return;
    }
    function state(on) { bar.classList.toggle('on', on); play.setAttribute('aria-label', on ? 'Tạm dừng' : 'Nghe'); }

    if (src) {
      audio = new Audio(); audio.preload = 'none'; audio.src = src;
      audio.addEventListener('play', function () { state(true); });
      audio.addEventListener('pause', function () { state(false); });
      audio.addEventListener('ended', function () { state(false); fill.style.width = '0'; });
      audio.addEventListener('timeupdate', function () {
        if (!audio.duration) return;
        fill.style.width = (100 * audio.currentTime / audio.duration) + '%';
        if (timeEl) timeEl.textContent = fmt(audio.currentTime) + ' / ' + fmt(audio.duration);
      });
      play.onclick = function () {
        if (audio.paused) audio.play().catch(function () {}); else audio.pause();
      };
      var seek = bar.querySelector('.bl-bar');
      seek.onclick = function (ev) {
        if (!audio.duration) return;
        var r = seek.getBoundingClientRect(); audio.currentTime = audio.duration * (ev.clientX - r.left) / r.width;
      };
    } else {
      if (sub) sub.textContent = 'Giọng đọc của trình duyệt';
      var chunks = [], idx = 0, speaking = false;
      function next() {
        if (idx >= chunks.length) { speaking = false; state(false); fill.style.width = '0'; return; }
        var u = new SpeechSynthesisUtterance(chunks[idx]); var v = pickVoice();
        u.lang = 'vi-VN'; if (v) u.voice = v; u.rate = RATES[ri]; u.pitch = 0.9;
        u.onend = function () { if (!speaking) return; idx++; fill.style.width = (100 * idx / chunks.length) + '%'; next(); };
        speechSynthesis.speak(u);
      }
      play.onclick = function () {
        if (speaking && !speechSynthesis.paused) { speechSynthesis.pause(); state(false); return; }
        if (speaking && speechSynthesis.paused) { speechSynthesis.resume(); state(true); return; }
        chunks = (readText(bar.dataset.read || '.bt-body').match(/[^.!?;]+[.!?;]*/g) || [])
          .map(function (s) { return s.trim(); }).filter(Boolean);
        idx = 0; speaking = true; speechSynthesis.cancel(); state(true); next();
      };
      window.addEventListener('beforeunload', function () { speechSynthesis.cancel(); });
    }

    if (rateBtn) rateBtn.onclick = function () {
      ri = (ri + 1) % RATES.length; rateBtn.textContent = String(RATES[ri]).replace('.', ',') + '×';
      if (audio) audio.playbackRate = RATES[ri];
    };

    /* giữ thanh nghe dính đáy màn hình khi đang phát và đã cuộn qua */
    if ('IntersectionObserver' in window && !bar.classList.contains('bt-listen-mast')) {
      var ph = document.createElement('div'); bar.parentNode.insertBefore(ph, bar);
      new IntersectionObserver(function (en) {
        var away = !en[0].isIntersecting && en[0].boundingClientRect.top < 0;
        bar.classList.toggle('dock', away && bar.classList.contains('on'));
        ph.style.height = bar.classList.contains('dock') ? bar.offsetHeight + 'px' : '0';
      }).observe(ph);
    }
  });
})();
