/* Brand data for the direct-automation emulator (insta/index.html).
   Tire Service: tyre service on Rybalko 17k6 and Chkalova 14 (network link not confirmed - уточнить у владельца).
   Booking lives in YClients (B.external): the bot answers with ONE phone number, the YClients link and the
   current load of the points (same localStorage key the site and the bot emulator use).
   Prices are "from" for R16 from data/config.json (placeholders, демо). The handle is a placeholder. */
(function () {
  const PHONE = '+375 33 994-41-76', TEL = '+375339944176';
  const YC = 'https://yclients.com/';           // TODO: real YClients link (config.json business.yclients_url)
  const YC_PLACEHOLDER = true;
  const LEVELS = { low: ['🟢', 'низкая'], mid: ['🟡', 'средняя'], high: ['🔴', 'высокая'] };
  const POINTS = [['rybalko', 'Рыбалко'], ['chkalova', 'Чкалова']];
  const DEFAULT = { rybalko: 'high', chkalova: 'mid' };
  function load() {
    let v = {};
    try { v = JSON.parse(localStorage.getItem('tireservice:load') || '{}') || {}; } catch (e) { v = {}; }
    return Object.assign({}, DEFAULT, v);
  }
  function loadHtml() {
    const l = load();
    return POINTS.map(([id, n]) => LEVELS[l[id]][0] + ' ' + n + ': загрузка ' + LEVELS[l[id]][1]).join('<br>') +
      '<br><span class="muted">Без записи лучше всего до 10:00</span>';
  }
  function ycNote() {
    if (!YC_PLACEHOLDER) return true;
    const log = document.getElementById('log');
    if (log) {
      const d = document.createElement('div'); d.className = 'sep';
      d.textContent = '↗ Открылась онлайн-запись YClients (демо: ссылка уточняется)';
      log.appendChild(d); log.scrollTop = log.scrollHeight;
    }
    return false;
  }
  const ycBtn = t => ({ t: t || 'Записаться онлайн', href: YC, ext: true, onclick: ycNote });

  window.BRAND = {
    name: 'Tire Service',
    handle: 'tireservice.demo',
    initials: 'TS',
    category: 'Шиномонтаж · Хранение шин',
    city: 'Рыбалко · Чкалова',
    address: 'Минск, ул. Рыбалко 17к6',
    phone: PHONE,
    phoneTel: TEL,
    rating: '★ 4,3 · 21 отзыв в Google',
    hours: { text: '9:00-20:00 (примерно)', open: 9, close: 20 },
    masters: ['мастер'],
    masterOnDuty: 'Мастер',
    currency: 'BYN',
    priceNote: 'Цены «от», примерно (демо), для R16.',

    links: { booking: YC, bot: '../bot/', back: '../' },

    /* booking is external: one number + YClients link + load hint */
    external: {
      html: () => '<div class="ct">Запись онлайн</div>' +
        '<p>Свободное время и точка - в онлайн-записи, без звонка.</p>' +
        '<p>📞 Один номер: <b style="white-space:nowrap">' + PHONE + '</b></p>' +
        '<p>' + loadHtml() + '</p>',
      buttons: () => [ycBtn(), { t: 'Позвонить', href: 'tel:' + TEL }],
      after: 'Шины на хранение - в Telegram-боте, весной напомним.',
      leadNote: 'Получил ссылку на онлайн-запись и номер'
    },

    classes: [
      { t: 'Легковой', short: 'Легковой', keys: ['легков', 'седан', 'хэтч', 'универсал', 'легкову'] },
      { t: 'Кроссовер', short: 'Кроссовер', keys: ['кроссовер', 'паркетник'] },
      { t: 'Внедорожник', short: 'Внедорожник', keys: ['внедорож', 'джип', 'suv'] }
    ],

    services: [
      { id: 'swap', name: 'Переобувка, 4 колеса', short: 'Переобувка', keys: ['переобу', 'резин', 'шин', 'сезон', 'колес', 'летн', 'зимн'], p: [56, 64, 73], dur: '~40-60 минут' },
      { id: 'balance', name: 'Балансировка 4 колёс', short: 'Балансировка', keys: ['баланс', 'бьет', 'вибрац', 'руль трясет'], p: [30, 35, 39], dur: '~30 минут' },
      { id: 'puncture', name: 'Ремонт прокола', short: 'Прокол', keys: ['прокол', 'спуск', 'гвоздь', 'саморез', 'дыр'], p: [24, 28, 31], dur: '~30 минут' }
    ],

    times: ['09:00', '10:30', '12:00', '14:00', '15:30', '17:00', '18:30'],

    quick: ['Сколько стоит переобувка R16?', 'Сейчас большая очередь?', 'Какой у вас номер?', 'Есть хранение шин?'],

    intents: [
      { keys: ['очеред', 'загруз', 'много машин', 'без записи', 'сейчас можно', 'подъехать'],
        get html() { return '<p>' + loadHtml() + '</p><p>Чтобы не ждать - запишитесь онлайн.</p>'; },
        buttons: [ycBtn()] },
      { keys: ['номер', 'телефон', 'вывеск', 'дозвон', 'позвонить'],
        html: '<p>📞 Один номер для всех точек: <b style="white-space:nowrap">' + PHONE + '</b></p><p>Онлайн-запись - быстрее звонка в сезон.</p>',
        buttons: [ycBtn(), { t: 'Позвонить', href: 'tel:' + TEL }] },
      { keys: ['хранен', 'хранить', 'оставить шины'],
        html: '<p>Хранение шин - примерно от 60 BYN за сезон (демо).</p><p>Оформление за минуту в Telegram: номер места и квитанция в боте.</p>',
        buttons: [{ t: 'Оформить в Telegram', href: '../bot/', ext: true }] },
      { keys: ['r17', 'r18', 'r19', 'r20', 'r21', 'r22', 'r13', 'r14', 'r15', 'радиус'],
        html: '<p>Цена зависит от радиуса и типа авто.</p><p>Калькулятор R13-R22 - на сайте, цена «от».</p>',
        buttons: [{ t: 'Калькулятор на сайте', href: '../site/#price', ext: true }] },
      { keys: ['чкалов', 'рыбалко', 'точк', 'адрес'],
        html: '<p>📍 Рыбалко 17к6 и Чкалова 14 (данные Чкалова - демо).</p><p>Загрузку обеих точек видно на сайте.</p>',
        buttons: [{ t: 'Точки на сайте', href: '../site/#points', ext: true }] }
    ],

    text: {
      priceAll: 'Цены «от» по типу авто 👇',
      priceDepends: ', зависит от типа авто',
      priceBook: 'Записаться онлайн?',
      hoursWho: 'Работаем ',
      photosChip: 'Фото',
      photosIntro: 'Как у нас 👇 (фото условные)',
      photosOutro: 'Цена и запись - на сайте.',
      bookAsk: 'Что нужно сделать?',
      clsAsk: 'Какая машина?',
      clsLabel: 'Авто',
      btnSite: 'Записаться онлайн',
      btnBot: 'Хранение шин в Telegram',
      afterBook: 'Шины на хранение - в Telegram-боте.',
      commentAsk: 'Какая машина и радиус?',
      leadsTitle: 'Вопросов в директ',
      onDuty: 'мастер с 9:00 (примерно)',
      confirmHello: ', добрый день!',
      pricePrefix: 'от ',
      clsLower: true,
      asideH1: 'Спросили «есть очередь?» - ответ за 3 секунды',
      asideLead: 'Один номер, ссылка на онлайн-запись и загрузка точек.',
      asideList: '<li><b>Один номер</b> вместо двух</li><li><b>Ссылка</b> на онлайн-запись</li><li><b>Загрузка</b> точек прямо сейчас</li>',
      asideHint: 'Нажмите «Смотреть сценарий». Демо, цены примерные, аккаунт условный.'
    },

    works: [
      { src: '../img/shop.jpg', cap: 'Шиномонтажный пост (фото условное)' },
      { src: '../img/stack.jpg', cap: 'Шины (фото условное)' },
      { src: '../img/storage.jpg', cap: 'Хранение шин (фото условное)' },
      { src: '../img/balance.jpg', cap: 'Балансировка (фото условное)' }
    ],

    story: {
      img: '../img/winter.jpg',
      text: 'Сезон переобувки · запись онлайн',
      service: 'swap',
      reply: 'А сейчас очередь большая?',
      cls: 0
    },

    post: {
      img: '../img/stack.jpg',
      caption: 'Сезон переобувки. Загрузка точек и запись онлайн - в директ за пару секунд.',
      likes: 0,
      comments: [],
      comment: 'цена?',
      service: 'swap'
    },

    demo: {
      start: '13:40',
      client: { name: 'Марина', handle: 'marina.mnsk', initials: 'М', phone: '+375 29 000-00-01' }
    },

    // demo leads (invented placeholders, for the master tab)
    leads: [
      { name: 'Андрей (тест)', handle: 'test.andrei', initials: 'А', src: 'direct', time: '12:52', svc: 'swap', cls: 0,
        status: 'new', quote: 'Какой номер правильный? На вывеске другой', note: 'Получил один номер и ссылку на онлайн-запись' },
      { name: 'Ольга (тест)', handle: 'test.olga', initials: 'О', src: 'comment', time: '12:16', svc: 'swap', cls: 1,
        status: 'new', quote: 'цена?', note: 'Получила цены «от» в директ' },
      { name: 'Ирина (тест)', handle: 'test.irina', initials: 'И', src: 'story', time: '11:34', svc: 'swap', cls: 0,
        status: 'new', quote: 'Сейчас очередь большая?', note: 'Увидела загрузку, ушла в онлайн-запись' }
    ]
  };
})();
