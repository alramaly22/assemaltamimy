/* form.html: counter, progress bar, validation and choice limits (the step animation stays in mianform.js) */
(function () {
    var form = document.getElementById('msform'), sets = [].slice.call(form.querySelectorAll('fieldset'));
    var intro = document.getElementById('fmIntro'), now = 0;
    var LIMITS = { 'postgraduate_qualifications[]': 3, 'carbohydrate_preference[]': 3, food: 2, fruits: 2 };
    var T = {
        ar: { h: 'خلينا نعرفك كويس', p: 'إجاباتك هي أساس خطتك. الموضوع بياخد حوالي ٥ دقايق.', of: 'من', q: 'سؤال', fill: 'جاوب على السؤال عشان تكمل.', mail: 'اكتب إيميل صحيح.', max: 'تقدر تختار لحد ' },
        en: { h: 'Tell us about you', p: 'Your answers shape your plan. It takes about 5 minutes.', of: 'of', q: 'Question', fill: 'Answer this question to continue.', mail: 'Enter a valid email.', max: 'Choose up to ' }
    };
    function t() { return T[window.I18N && I18N.lang === 'en' ? 'en' : 'ar']; }
    function paint() {
        var s = t();
        document.getElementById('fmH').textContent = s.h;
        document.getElementById('fmP').textContent = s.p;
        document.getElementById('fmCount').textContent = s.q + ' ' + (now + 1) + ' ' + s.of + ' ' + sets.length;
        document.getElementById('fmFill').style.width = ((now + 1) / sets.length * 100) + '%';
        form.querySelectorAll('.fm-hint').forEach(function (h) { h.textContent = s.max + h.dataset.max; });
    }
    Object.keys(LIMITS).forEach(function (name) {
        var first = form.querySelector('input[name="' + name + '"]');
        var h = document.createElement('p'); h.className = 'fm-hint'; h.dataset.max = LIMITS[name];
        first.closest('.checkbox-container').before(h);
    });
    form.addEventListener('change', function (e) {
        var max = LIMITS[e.target.name]; if (!max) return;
        var all = [].slice.call(form.querySelectorAll('input[name="' + e.target.name + '"]'));
        var full = all.filter(function (i) { return i.checked; }).length >= max;
        all.forEach(function (i) { i.disabled = full && !i.checked; });
    });
    function problem(fs) {
        var fields = [].slice.call(fs.querySelectorAll('input:not([type=button]):not([type=range]), textarea'));
        var groups = {};
        for (var i = 0; i < fields.length; i++) {
            var f = fields[i];
            if (f.type === 'radio' || f.type === 'checkbox') { groups[f.name] = groups[f.name] || f.checked; continue; }
            if (!f.value.trim()) return 'fill';
            if (f.type === 'email' && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(f.value.trim())) return 'mail';
        }
        delete groups['CAT_Custom_5[]'];   // problems with a previous coach: optional
        if (form.querySelector('#diet-no:checked')) delete groups.last_diet;
        return Object.keys(groups).every(function (k) { return groups[k]; }) ? '' : 'fill';
    }
    // capture phase: runs before the old handlers and can stop them
    document.addEventListener('click', function (e) {
        var b = e.target.closest && e.target.closest('#msform .action-button'); if (!b) return;
        if (window.jQuery && jQuery(':animated').length) { e.stopPropagation(); return; }
        var fs = b.parentNode, old = fs.querySelector('.fm-err'); if (old) old.remove();
        if (!b.classList.contains('previous')) {
            var bad = problem(fs);
            if (bad) {
                e.stopPropagation();
                var p = document.createElement('p'); p.className = 'fm-err'; p.setAttribute('role', 'alert'); p.textContent = t()[bad]; fs.appendChild(p);
                return;
            }
        }
        if (b.id !== 'sendToWhatsApp') {
            now = sets.indexOf(fs) + (b.classList.contains('previous') ? -1 : 1);
            paint(); window.scrollTo({ top: 0, behavior: 'smooth' });
        }
    }, true);
    form.addEventListener('keydown', function (e) {
        if (e.key !== 'Enter' || e.target.tagName !== 'INPUT') return;
        e.preventDefault();
        var n = sets[now].querySelector('.next'); if (n) n.click();
    });
    document.getElementById('toggleButton').addEventListener('click', function () { intro.style.display = 'none'; });
    document.addEventListener('langchange', paint);
    paint();
})();
