/* home.js: results slider + packages (4 / 12 weeks) — both re-render on language change */
(function () {
    var t = function (k) { return I18N.t(k); };
    var esc = function (s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };

    /* ---------- RESULTS (before / after) ---------- */
    // The slides live in js/results.js (name, title and sub line are set per client).
    var RESULTS = window.RESULTS_DATA || [];
    var FLAGS = {
        eg: '<svg viewBox="0 0 30 20" aria-hidden="true"><rect width="30" height="7" fill="#ce1126"/><rect y="7" width="30" height="6" fill="#fff"/><rect y="13" width="30" height="7" fill="#000"/><circle cx="15" cy="10" r="1.8" fill="#c09300"/></svg>',
        kw: '<svg viewBox="0 0 30 20" aria-hidden="true"><rect width="30" height="6.67" fill="#007a3d"/><rect y="6.67" width="30" height="6.66" fill="#fff"/><rect y="13.33" width="30" height="6.67" fill="#ce1126"/><path d="M0 0L7.5 6.67v6.66L0 20z" fill="#000"/></svg>',
        qa: '<svg viewBox="0 0 30 20" aria-hidden="true"><rect width="30" height="20" fill="#8a1538"/><polygon points="0,0 8,0.00 12,1.11 8,2.22 12,3.33 8,4.44 12,5.56 8,6.67 12,7.78 8,8.89 12,10.00 8,11.11 12,12.22 8,13.33 12,14.44 8,15.56 12,16.67 8,17.78 12,18.89 8,20 0,20" fill="#fff"/></svg>',
        ae: '<svg viewBox="0 0 30 20" aria-hidden="true"><rect width="30" height="20" fill="#fff"/><rect x="7.5" width="22.5" height="6.67" fill="#00732f"/><rect x="7.5" y="13.33" width="22.5" height="6.67" fill="#000"/><rect width="7.5" height="20" fill="#ff0000"/></svg>',
        ma: '<svg viewBox="0 0 30 20" aria-hidden="true"><rect width="30" height="20" fill="#c1272d"/><path d="M15.00 4.80 L18.06 14.21 L10.05 8.39 L19.95 8.39 L11.94 14.21 Z" fill="none" stroke="#006233" stroke-width="0.75" stroke-linejoin="miter"/></svg>',
        tn: '<svg viewBox="0 0 30 20" aria-hidden="true"><rect width="30" height="20" fill="#e70013"/><circle cx="15" cy="10" r="5.8" fill="#fff"/><circle cx="15" cy="10" r="4.6" fill="#e70013"/><circle cx="16.5" cy="10" r="3.8" fill="#fff"/><polygon points="16.60,7.50 17.19,9.19 18.98,9.23 17.55,10.31 18.07,12.02 16.60,11.00 15.13,12.02 15.65,10.31 14.22,9.23 16.01,9.19" fill="#e70013"/></svg>'
    };
    var FLAG_NAMES = {
        eg: { ar: 'مصر', en: 'Egypt' },
        kw: { ar: 'الكويت', en: 'Kuwait' },
        qa: { ar: 'قطر', en: 'Qatar' },
        ae: { ar: 'الإمارات', en: 'United Arab Emirates' },
        tn: { ar: 'تونس', en: 'Tunisia' },
        ma: { ar: 'المغرب', en: 'Morocco' }
    };
    // every spelling people are likely to type in results.js (English or Arabic) -> the 2-letter code
    var FLAG_ALIAS = {
        egypt: 'eg', misr: 'eg', 'مصر': 'eg',
        kuwait: 'kw', 'الكويت': 'kw',
        qatar: 'qa', 'قطر': 'qa',
        uae: 'ae', emirates: 'ae', 'united arab emirates': 'ae', 'الإمارات': 'ae', 'الامارات': 'ae',
        tunisia: 'tn', tunis: 'tn', tunisie: 'tn', 'تونس': 'tn',
        morocco: 'ma', maroc: 'ma', 'المغرب': 'ma'
    };
    function flagHtml(code) {
        if (code === false || code === null) return '';
        var k = String(code == null ? 'eg' : code).trim().toLowerCase(); k = FLAG_ALIAS[k] || k;
        if (!FLAGS[k]) return '';
        return '<span class="lp-flag" role="img" aria-label="' + FLAG_NAMES[k][I18N.lang === 'ar' ? 'ar' : 'en'] + '">' + FLAGS[k] + '</span>';
    }
    var TARGET = '<svg viewBox="0 0 40 40" aria-hidden="true"><circle cx="18" cy="22" r="12"/><circle cx="18" cy="22" r="6.5"/><circle cx="18" cy="22" r="1.5"/><path d="M18 22L33 7M28 6h6v6"/></svg>';
    var slider = null;
    // text can be a plain string or { ar: '..', en: '..' }
    function L(v) { return v == null ? '' : (typeof v === 'string' ? v : (v[I18N.lang] || v.ar || v.en || '')); }

    // give the photos of the slides around the visible one their real src (the rest wait, so the page loads fast)
    function loadNear(sw) {
        for (var i = sw.activeIndex - 1; i <= sw.activeIndex + 2; i++) {
            var s = sw.slides[i]; if (!s) continue;
            s.querySelectorAll('img[data-src]').forEach(function (im) { im.src = im.getAttribute('data-src'); im.removeAttribute('data-src'); });
        }
    }

    function renderResults() {
        var wrap = document.getElementById('lpTransWrap'); if (!wrap) return;
        if (slider) { slider.destroy(true, true); slider = null; }
        wrap.innerHTML = RESULTS.map(function (r, idx) {
            var srcAttr = idx < 3 ? 'src' : 'data-src';   // slides far from the first one get their photos later (see loadNear)
            var name = r.name ? esc(r.name) : '', title = L(r.title), sub = L(r.sub);
            var alt = esc((r.name || '') + ' ');
            var flag = flagHtml(r.flag);
            var goal = (title || sub) ? '<div class="lp-tgoal">' + TARGET + '<div>' +
                (title ? '<b dir="auto">' + esc(title) + '</b>' : '') + (sub ? '<span dir="auto">' + esc(sub) + '</span>' : '') + '</div></div>' : '';
            return '<div class="swiper-slide"><article class="lp-tcard"><div class="lp-tcard-in"><div class="lp-tpair">' +
                '<span class="lp-pill b" data-i18n="res.before"></span><span class="lp-pill a" data-i18n="res.after"></span>' +
                '<img ' + srcAttr + '="' + esc(r.before) + '" alt="' + alt + t('res.before') + '" loading="lazy" decoding="async"><img ' + srcAttr + '="' + esc(r.after) + '" alt="' + alt + t('res.after') + '" loading="lazy" decoding="async"></div>' +
                '<div class="lp-tbar' + (goal ? '' : ' lp-tbar-solo') + '" dir="ltr"><div class="lp-tname"><b dir="auto">' + name + '</b>' + flag + '</div>' + goal + '</div></div></article></div>';
        }).join('');
        I18N.apply(wrap);
        document.getElementById('lpTrans').setAttribute('dir', I18N.lang === 'ar' ? 'rtl' : 'ltr');
        slider = new Swiper('#lpTrans', {
            slidesPerView: 1, spaceBetween: 0, grabCursor: true, loop: true,
            autoplay: { delay: 6000, disableOnInteraction: false },
            pagination: { el: '#lpTransDots', clickable: true },
            on: { init: loadNear, slideChange: loadNear }
        });
    }

    /* ---------- CLIENT VIDEOS (list lives in js/videos.js) ---------- */
    function renderVideos() {
        var row = document.getElementById('vidRow'); if (!row) return;
        var V = window.VIDEOS_DATA || [];
        if (!V.length) {      // nothing added yet -> neutral placeholders
            row.innerHTML = [1, 2, 3].map(function () { return '<div class="vid-card vid-ph"><i></i><span data-i18n="vid.soon"></span></div>'; }).join('');
            I18N.apply(row); return;
        }
        row.innerHTML = V.map(function (v) {
            var label = esc(v.name || '');
            if (v.youtube) {
                var id = esc(String(v.youtube).replace(/[^\w-]/g, ''));
                return '<div class="vid-card"><button type="button" class="vid-yt" data-yt="' + id + '" aria-label="' + label + '"><img src="' + (v.poster ? esc(v.poster) : 'https://i.ytimg.com/vi/' + id + '/hqdefault.jpg') + '" alt="' + label + '" loading="lazy" decoding="async"><i></i></button></div>';
            }
            return '<div class="vid-card"><video controls playsinline preload="none"' + (v.poster ? ' poster="' + esc(v.poster) + '"' : '') + ' aria-label="' + label + '"><source src="' + esc(v.src || '') + '"></video></div>';
        }).join('');
    }
    document.addEventListener('click', function (e) {
        var b = e.target.closest && e.target.closest('.vid-yt'); if (!b) return;
        var f = document.createElement('iframe');
        f.src = 'https://www.youtube-nocookie.com/embed/' + b.getAttribute('data-yt') + '?autoplay=1&rel=0&playsinline=1';
        f.allow = 'autoplay; encrypted-media; picture-in-picture; fullscreen'; f.allowFullscreen = true; f.title = b.getAttribute('aria-label') || 'video';
        b.replaceWith(f);
    });
    // playing one video pauses the others
    document.addEventListener('play', function (e) {
        if (!e.target.closest || !e.target.closest('.vid-row')) return;
        document.querySelectorAll('.vid-row video').forEach(function (v) { if (v !== e.target) v.pause(); });
    }, true);

    /* ---------- CLIENT FEEDBACK slider ---------- */
    function initFeedback() {
        var sec = document.getElementById('feedback');
        if (sec) {   // load the section's background photo just before it scrolls into view
            var on = function () { sec.classList.add('fb-ready'); };
            if ('IntersectionObserver' in window) {
                var io = new IntersectionObserver(function (es) { if (es[0].isIntersecting) { on(); io.disconnect(); } }, { rootMargin: '700px 0px' });
                io.observe(sec);
            } else on();
        }
        var card = document.getElementById('fbCard'); if (!card) return;
        var slides = card.querySelectorAll('.fb-slide'), i = 0, x0 = null;
        function go(n) { slides[i].classList.remove('active'); i = (n + slides.length) % slides.length; slides[i].classList.add('active'); }
        card.querySelector('.fb-prev').addEventListener('click', function () { go(i - 1); });
        card.querySelector('.fb-next').addEventListener('click', function () { go(i + 1); });
        card.addEventListener('touchstart', function (e) { x0 = e.touches[0].clientX; }, { passive: true });
        card.addEventListener('touchend', function (e) {
            if (x0 === null) return; var dx = e.changedTouches[0].clientX - x0; x0 = null;
            if (Math.abs(dx) > 40) { var rtl = document.documentElement.dir === 'rtl'; go(i + ((dx < 0) !== rtl ? 1 : -1)); }
        }, { passive: true });
        // missing avatar photo -> a round badge with the first letter instead of a broken image
        card.querySelectorAll('img.fb-av').forEach(function (img) {
            function bad() { var s = document.createElement('span'); s.className = 'fb-av'; var cap = img.parentNode.querySelector('figcaption'); s.textContent = ((cap && cap.textContent.trim()) || img.alt || '?').charAt(0).toUpperCase(); img.replaceWith(s); }
            if (img.complete && img.naturalWidth === 0 && img.currentSrc) bad(); else img.addEventListener('error', bad, { once: true });
        });
    }

    /* ---------- PACKAGES ---------- */
    // Fallback prices (used only until /api/packages/ answers; Django Admin is the source of truth).
    // null = price not set -> the price line is hidden for that card.
    var PRICES = {
        gold:      { 4: 1500, 12: 3000 },
        vip:       { 4: null, 12: 4500 },
        nutrition: { 4: 1000, 12: 2000 },
        training:  { 4: 1000, 12: null }
    };
    var OLD = { gold: { 12: 4500 }, vip: { 12: 6000 } };   // price before discount (display only)
    var PK = [
        { id: 'nutrition', cls: 'pk-nutri', tk: 'nutri', icon: '<path d="M6 24h36c0 10-7 17-18 17S6 34 6 24z"/><path d="M24 22c0-7 3-11 10-12 0 7-3 11-10 12zM24 22c0-5-2-8-8-9 0 5 2 8 8 9z"/>' },
        { id: 'gold', cls: 'pk-gold', tk: 'gold', icon: '<circle class="dot" cx="9" cy="18" r="2.8"/><circle class="dot" cx="24" cy="14" r="2.8"/><circle class="dot" cx="39" cy="18" r="2.8"/><path d="M6 36l3-18 9 9 6-13 6 13 9-9 3 18z"/><path d="M6 42h36"/>' },
        { id: 'vip', cls: 'pk-vip', tk: 'vip', only12: true, icon: '<path d="M12 8h24l8 10-20 24L4 18z"/><path d="M4 18h40M18 8l-4 10 10 24M30 8l4 10-10 24"/>' },
        { id: 'training', cls: 'pk-train', tk: 'train', only4: true, icon: '<path d="M15 12v24M33 12v24M15 24h18M9 16v16M39 16v16M5 21v6M43 21v6"/>' }
    ];
    var CUR = {}, LIVE = null;   // filled from /api/packages/ (prices, currency & visibility are managed in Django Admin)
    var weeks = 12;   // the page opens on the 12-week plans
    var FLAME = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2c1 4 5 6 5 11a5 5 0 0 1-10 0c0-2 1-3 2-4 0 2 1 3 2 3 0-4-1-6 1-10z"/></svg>';
    var GEM = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 4h12l4 6-10 11L2 10z"/><path d="M2 10h20M9 4l-2 6 5 11M15 4l2 6-5 11"/></svg>';
    var TICKS = '<svg viewBox="0 0 14 22" aria-hidden="true"><path d="M3 4l6 3M2 11h8M3 18l6-3"/></svg>';

    function money(p, cur) { return t('pk.price.' + (cur || 'EGP')).replace('{p}', Number(p).toLocaleString('en-US')); }

    function renderPackages() {
        var box = document.getElementById('pkList'); if (!box) return;
        var list = PK.filter(function (p) { return (!p.only12 || weeks === 12) && (!p.only4 || weeks === 4) && (!LIVE || LIVE[p.id + '|' + weeks]); });
        box.classList.toggle('pk-four', list.length > 3);
        box.innerHTML = list.map(function (p) {
            var price = PRICES[p.id][weeks], cur = CUR[p.id + weeks];
            var old = (OLD[p.id] || {})[weeks];
            if (old && !(price && old > price)) old = null;
            var badge = p.id === 'gold' ? '<span class="pk-badge pk-hot"><span data-i18n="pk.best"></span>' + FLAME + '</span>'
                : p.id === 'vip' ? '<span class="pk-badge pk-prem">' + GEM + '<span data-i18n="pk.prem"></span></span>' : '';
            return '<article class="pk-card ' + p.cls + '">' + badge +
                '<svg class="pk-ico" viewBox="0 0 48 48" aria-hidden="true">' + p.icon + '</svg>' +
                '<h3 data-i18n="pk.' + p.tk + '.t" data-i18n-html></h3>' +
                '<p class="pk-meta"><span data-i18n="pk.' + p.tk + '.m"></span> | <span data-i18n="pk.w' + weeks + '"></span></p>' +
                (price ? '<div class="pk-prices">' + (old ? '<s class="pk-old">' + money(old, cur) + '</s>' : '') +
                    '<b class="pk-price">' + money(price, cur) + '</b></div>' : '') +
                (old ? '<p class="pk-save">' + TICKS + '<span>' + t('pk.save').replace('{p}', money(old - price, cur)) + '</span>' + TICKS + '</p>' : '') +
                '<p class="pk-tag" data-i18n="pk.' + p.tk + '.g"></p>' +
                '<a class="pk-btn" href="package.html?pkg=' + p.id + '&weeks=' + weeks + '"><span data-i18n="pk.btn"></span></a></article>';
        }).join('');
        I18N.apply(box);
    }

    document.addEventListener('click', function (e) {
        var tab = e.target.closest('.pk-tab'); if (!tab) return;
        weeks = +tab.getAttribute('data-weeks');
        document.querySelectorAll('.pk-tab').forEach(function (x) { x.classList.toggle('active', x === tab); });
        renderPackages();
    });
    document.addEventListener('langchange', function () { renderResults(); renderPackages(); });
    renderVideos(); initFeedback();
    fetch('/api/packages/', { cache: 'no-store' }).then(function (r) { return r.json(); }).then(function (j) {
        LIVE = {};
        (j.packages || []).forEach(function (x) {
            LIVE[x.code + '|' + x.weeks] = true;
            if (PRICES[x.code]) {
                PRICES[x.code][x.weeks] = x.price == null ? null : +x.price; CUR[x.code + x.weeks] = x.currency;
                OLD[x.code] = OLD[x.code] || {}; OLD[x.code][x.weeks] = x.old_price ? +x.old_price : null;
            }
        });
        renderPackages();
    }).catch(function () { });
})();