/* the one jQuery easing the questionnaire uses (Robert Penner's easeOutQuint) - replaces the jquery-easing CDN plugin */
jQuery.extend(jQuery.easing, {
    easeOutQuint: function (x, t, b, c, d) { return c * ((t = t / d - 1) * t * t * t * t + 1) + b; }
});
