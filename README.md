# Qo'shiq Top Bot

Telegram orqali qo'shiq nomi/ijrochi bo'yicha qidiradigan va audio/voice
parchasidan qo'shiqni aniqlaydigan Python bot.

## Imkoniyatlar

- Telefon raqamini Telegram kontakt tugmasi orqali majburiy qabul qilish
- Qo'shiq nomi bo'yicha qidirish
- Ijrochi bo'yicha qidirish
- `ijrochi + qo'shiq` qidiruvi
- Top-5 natija
- Apple Music havolasi
- YouTube qidiruv havolasi
- Spotify qidiruv havolasi
- Audio/voice orqali AudD bilan qo'shiqni aniqlash
- SQLite foydalanuvchi/qidiruv statistikasi
- Adminlarga foydalanuvchi telefoni va qidiruv so'rovlarini yuborish
- `/stats` admin statistikasi
- Docker va docker-compose
- Render worker konfiguratsiyasi
- GitHub Actions orqali Google Cloud VM auto-deploy

> Bot mualliflik huquqi bilan himoyalangan qo'shiqlarni Telegram orqali
> yuklab bermaydi. U qo'shiqni topadi/aniqlaydi va rasmiy yoki qidiruv
> havolalarini ko'rsatadi.

## 1. Telegram bot token olish

Telegram ichida `@BotFather` ga kiring:

1. `/newbot`
2. Bot nomini kiriting
3. Username kiriting
4. Berilgan tokenni nusxalang

## 2. `.env` yaratish

`.env` ichida:

```env
BOT_TOKEN=TELEGRAM_BOT_TOKEN
AUDD_API_TOKEN=test
ADMIN_IDS=123456789
DATABASE_PATH=data/bot.db
MAX_AUDIO_MB=15
```

`ADMIN_IDS` ga administrator Telegram numeric ID raqamini yozing. Bir nechta
admin bo'lsa vergul bilan ajrating:

```env
ADMIN_IDS=123456789,987654321
```

Adminlar foydalanuvchi telefon raqam yuborganini, matn orqali nimani
qidirganini va audio qidiruv natijasini botdan xabar sifatida oladi.

## 3. AudD token

Audio yoki voice orqali qo'shiq aniqlash uchun AudD token kerak.

Demo uchun:

```env
AUDD_API_TOKEN=test
```

ishlatish mumkin, ammo demo token cheklangan. Barqaror ishlashi uchun
AudD hisobingizdagi shaxsiy API tokenni yozing.

Agar `AUDD_API_TOKEN` bo'sh bo'lsa, botning matn orqali qidirish qismi
baribir ishlaydi.

## 4. Docker bilan ishga tushirish

Loyiha papkasida:

```bash
docker compose up -d --build
```

Loglarni ko'rish:

```bash
docker compose logs -f
```

To'xtatish:

```bash
docker compose down
```

## 5. Docker ishlatmasdan ishga tushirish

Python 3.10+ kerak.

Virtual environment:

```bash
python -m venv .venv
```

Windows:

```powershell
.venv\Scripts\activate
```

Linux/macOS:

```bash
source .venv/bin/activate
```

Kutubxonalar:

```bash
pip install -r requirements.txt
```

Ishga tushirish:

```bash
python -m app.main
```

## 6. Render

Repositoryni GitHub'ga yuklang va Render'da yangi service yarating.
`render.yaml` Docker worker sifatida ishlashga tayyor.

Render Environment Variables ichiga quyidagilarni kiriting:

- `BOT_TOKEN`
- `AUDD_API_TOKEN`
- `ADMIN_IDS`

Eslatma: bepul/ephemeral fayl tizimida SQLite bazasi doimiy saqlanmasligi
mumkin. Doimiy statistika kerak bo'lsa VPS yoki doimiy disk ishlating.

## 7. Google Cloud VM auto deploy

Repositoryda GitHub Actions workflow bor:

```text
.github/workflows/deploy-google-cloud.yml
```

`main` branchga har safar commit/push qilinganda GitHub Actions Google Cloud VM
serverga SSH orqali ulanadi, kodni yangilaydi va botni Docker orqali qayta
ishga tushiradi.

GitHub repository ichida `Settings -> Secrets and variables -> Actions` orqali
quyidagi Secrets qo'shing:

```text
GCP_HOST=server_ip_manzili
GCP_USER=server_ssh_user
GCP_SSH_KEY=private_ssh_key
GCP_PORT=22
GCP_APP_DIR=/home/server_ssh_user/qoshiqtop
```

`GCP_APP_DIR` ixtiyoriy. Bo'sh qoldirilsa, workflow serverda `$HOME/qoshiqtop`
papkasini ishlatadi.

Google Cloud VM ichida birinchi marta Docker, Docker Compose va Git o'rnatilgan
bo'lishi kerak. Bot tokenlari esa serverdagi loyiha papkasida `.env` fayl
sifatida saqlanadi:

```env
BOT_TOKEN=telegram_bot_token
AUDD_API_TOKEN=test
ADMIN_IDS=telegram_admin_id
DATABASE_PATH=data/bot.db
MAX_AUDIO_MB=15
```

`.env` GitHub'ga yuborilmaydi.

## Foydalanish

Botga avval `/start` yuboring va telefon raqamingizni tugma orqali ulashing.
Keyin:

```text
Imagine Dragons Believer
```

yuboring yoki Telegram'dan audio/voice jo'nating.
