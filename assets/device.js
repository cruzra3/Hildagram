/* ============================================================================
   BLOQUE: Política de experiencia de usuario para dispositivos móviles.
   Función: adaptar el feed a iPadOS y pantallas pequeñas, incluso
   cuando su User-Agent se presenta como navegador de escritorio.
   ============================================================================ */
(function () {
  'use strict';
  const userAgent = navigator.userAgent || '';
  const conventionalMobile = /Android|iPhone|iPad|iPod|Mobile|Windows Phone|BlackBerry|Opera Mini|webOS|Tablet/i.test(userAgent);
  const masqueradingIPad = /Macintosh/i.test(userAgent) && navigator.maxTouchPoints > 1;
  const narrowViewport = window.matchMedia('(max-width: 768px)').matches;
  const mobile = conventionalMobile || masqueradingIPad || narrowViewport;
  const address = new URL(window.location.href);
  const markedMobile = address.searchParams.get('_hd_mobile') === '1';
  if (mobile !== markedMobile) {
    if (mobile) {
      address.searchParams.set('_hd_mobile', '1');
    } else {
      address.searchParams.delete('_hd_mobile');
    }
    window.location.replace(address.toString());
  }
})();
