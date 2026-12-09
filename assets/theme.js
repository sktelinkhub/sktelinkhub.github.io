/* AI Link 화면 설정을 그리기 전에 적용(깜빡임 방지). <head>에서 defer 없이 불러온다.
 * ailink:theme = "light" | "dark" (없으면 OS 설정을 따름), ailink:fs = "lg" (기사 글자 크게) */
(function () {
  try {
    var d = document.documentElement, t = localStorage.getItem('ailink:theme'), f = localStorage.getItem('ailink:fs');
    if (t === 'light' || t === 'dark') d.setAttribute('data-theme', t);
    if (f === 'lg') d.setAttribute('data-fs', 'lg');
  } catch (e) { }
})();
