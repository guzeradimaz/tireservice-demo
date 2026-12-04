# Tire Service: proposal, demos and a working tyre-storage bot

A commercial proposal with live demos, made for a tyre service in Minsk (17k6 Rybalko St, «Шиномонтажный центр №1» in Google: 4.3, 21 reviews). It is probably one point of the «Tire Service» network (another point on 14 Chkalova St), but that is not confirmed: the demos say «Tire Service» neutrally, points come from the config, the network link is marked «уточнить у владельца». The business has no website; online booking runs in YClients. The demos are concepts made without the business's involvement. Prices, tariffs, hours, the Chkalova point and the YClients link are placeholders.

Live: https://guzerchuk.site/demo/tireservice/

| Path | What it is |
| --- | --- |
| `public/index.html` | Commercial proposal (КП): pains, the offer, embedded demos, price, timeline |
| `public/site/` | One-page site: hero with ONE phone number and a big «Записаться онлайн» button to YClients (no own booking), «Сейчас загрузка» per point + best time without booking, point cards (address, hours, how to drive in, load), «from» price calculator (vehicle x R13-R22 x job), storage tariffs. `?admin=1` opens a demo load switch |
| `public/bot/` | Web emulator of the Telegram bot, client and owner views, no token: price, YClients button, tyre storage with place number and receipt, «⏩ весна» (bot writes «Ваши шины ждут»), «Старт сезона» with a delivery log, clients by season, load switch that updates the site. «▶ Сценарий» autoplays the show |
| `public/insta/` | Instagram Direct emulator (generic `index.html`, brand data in `brand.js`): answers with one number, the YClients link and the current load; handle is a placeholder |
| `public/data/` | `config.json` (copy of `bot/config.json`), `engine.js` (JS port of pricing), `live.js` (load sync site <-> emulator via localStorage + BroadcastChannel) |
| `public/tokens.css` | Shared design tokens (concrete-white, rubber-black, cobalt accent, Manrope + Onest) |
| `public/img/` | Wikimedia Commons photos; see `img/CREDITS.txt` |
| `bot/` | The real bot: Python 3.11 + aiogram 3 + FastAPI + SQLite, pytest suite with a fake Telegram session, Docker, API on port 8827. See `bot/README.md` (Russian) |
| `DEMO_SCRIPT.md` | 2-minute phone show script and questions for the owner (Russian) |

## Run

The web pages are static HTML/CSS/JS with no build step:

```bash
cd public && python3 -m http.server 8080   # http://localhost:8080/
```

Without the bot API the site runs in demo mode: the load set in the bot emulator (owner view, «🚦 Загрузка») or in `site/?admin=1` shows up on the site open on the same device.

## Bot

```bash
cd bot
python3.11 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m tireservice_bot.main --check   # dry run, no token needed
.venv/bin/python -m pytest -q
cp .env.example .env && docker compose up -d --build   # with BOT_TOKEN and ADMIN_IDS
```

Prices, points, hours, storage tariffs, load levels and texts live in one file, `bot/config.json`; after editing run `python -m tireservice_bot.sync_config` to copy it to `public/data/`.

## Docker

```bash
docker build -t tireservice-site . && docker run -p 8080:80 tireservice-site   # static pages via nginx
cd bot && docker compose up -d --build                                        # bot + API on 127.0.0.1:8827
```

## Deploy

- Demo host: `./deploy.sh` (rsync of `public/` to guzerchuk.site).
- Vercel: `npx vercel deploy public --prod`; Netlify: `npx netlify deploy --dir public --prod`.
- For the real site put `public/site/` at the domain root together with `public/data/` and `public/tokens.css` (or fix the relative paths), remove the «Демо-версия» bar, set the real YClients link and `yclients_placeholder: false`.
- With the real bot: proxy `/api/` of the site domain to `127.0.0.1:8827/api/` (nginx), so the site reads `/api/load`.

## Для владельца: один номер в Google и Яндексе (общие рекомендации)

Сейчас в Google указан +375 33 994-41-76, а на вывеске +375 29 883-33-78. Клиент должен видеть один и тот же номер везде. Это общий порядок действий, интерфейсы сервисов меняются.

**Сначала решить, какой номер основной** - тот, на который точно отвечают в сезон. Второй можно оставить дополнительным, но не показывать его клиентам как главный.

**Google Business Profile**

1. Войти в Google-аккаунт, который управляет карточкой «Шиномонтажный центр №1» (business.google.com или поиск «мой бизнес»). Если доступа нет - «Заявить права» на карточку, подтверждение по телефону или видео.
2. «Изменить профиль» → «Контакты» → «Номер телефона»: основной номер. Дополнительный - только если на нём тоже отвечают.
3. Там же «Ссылки для записи»: ссылка на онлайн-запись YClients. «Сайт»: адрес нового сайта.
4. Если у Чкалова 14 своя карточка - то же самое в ней (один номер сети или свой номер точки, но одинаковый везде).
5. Изменения проходят проверку, от нескольких минут до пары дней. Проверить в Google Картах через несколько дней.

**Яндекс Бизнес (Яндекс Карты)**

1. Войти на yandex.by/sprav (Яндекс Бизнес) под аккаунтом владельца. Если организации нет в кабинете - найти её и «Получить доступ».
2. «Данные об организации» → «Телефоны»: основной номер первым, лишние убрать. «Сайт»: адрес нового сайта, «Онлайн-запись»: ссылка YClients.
3. Сохранить, дождаться модерации. Проверить карточку на Яндекс Картах.

**Вывеска и всё остальное**

- Переделать номер на вывеске (или наклейку поверх) на основной - вывеску видят те, кто приехал в пик и звонит из машины.
- Тот же номер - в шапке Instagram, в YClients, в Telegram-боте и на сайте (на сайте он берётся из `config.json`).
- Если старый номер на вывеске остаётся рабочим - поставить на нём переадресацию на основной на время перехода.

Author: Dmitry Guzerchuk, [guzerchuk.site](https://guzerchuk.site), [@guzerchuk](https://t.me/guzerchuk)
