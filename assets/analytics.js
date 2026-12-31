(() => {
  const GA4_MEASUREMENT_ID = 'G-K8QGNE6XNB';
  const { hostname, origin, pathname, search, hash } = window.location;
  if (!GA4_MEASUREMENT_ID || (hostname !== 'giulioni.com' && hostname !== 'www.giulioni.com')) return;

  let successEvent;
  const success = pathname === '/contact/thanks/' && hash.match(/^#consult-success=([\da-f-]{36})$/);
  if (success) {
    const cookieName = `consult_success_${success[1]}`;
    const cookie = document.cookie.split('; ').find(entry => entry.startsWith(`${cookieName}=`));
    document.cookie = `${cookieName}=; Max-Age=0; Path=/contact/thanks/; SameSite=Lax; Secure`;
    window.history.replaceState(null, '', pathname + search);
    const marker = cookie?.slice(cookieName.length + 1);
    if (marker === 'consult') successEvent = 'generate_lead';
    if (marker === 'address_check') successEvent = 'address_check';
  }

  window.dataLayer = window.dataLayer || [];
  function gtag() { window.dataLayer.push(arguments); }
  window.gtag = gtag;
  // Set privacy defaults before initialization so they apply to the first page view.
  gtag('set', {
    allow_google_signals: false,
    allow_ad_personalization_signals: false,
    page_location: origin + pathname,
    page_referrer: document.referrer ? new URL(document.referrer).origin + '/' : '',
  });
  gtag('js', new Date());
  gtag('config', GA4_MEASUREMENT_ID, { send_page_view: false });
  gtag('event', 'page_view');
  if (successEvent) gtag('event', successEvent);

  document.addEventListener('click', event => {
    const href = event.target.closest?.('a[href]')?.getAttribute('href').toLowerCase();
    if (href === 'tel:+14632239952') gtag('event', 'phone_click');
    if (href?.split('?')[0] === 'sms:+14632239952') gtag('event', 'text_click');
  });

  const tag = document.createElement('script');
  tag.async = true;
  tag.referrerPolicy = 'no-referrer';
  tag.src = `https://www.googletagmanager.com/gtag/js?id=${GA4_MEASUREMENT_ID}`;
  document.head.append(tag);
})();
