# Rapid Quiz — Proje & Deployment Notları (opencode.md)

> Son güncelleme: 2026-12-17
> Bu dosya, yeni bir OpenCode oturumunda projeye ve deployment'a hızlıca devam edebilmek için tutulan notlardır.
> **Sıradaki iş:** DigitalOcean deployment'ını **manuel olarak tarayıcı (DigitalOcean Cloud paneli) üzerinden** yapmak. Kullanıcı, bir sonraki oturumda sıfırdan **App Platform (Docker backend)** ve **Static Site (Vue frontend)** deploy adımlarını adım adım anlatmamızı isteyecek. **DO CLI / DO MCP / API araçları kullanılmayacak** (kullanıcı manuel yapacak, biz yönlendireceğiz).

---

## 1. Proje Özeti

**Rapid Quiz:** 5 kategoride (Yazılım, Yapay Zeka, Bilgisayar Mühendisliği, Ülkeler, Fizik) her biri 20 soruluk, soru başına 5 saniye süreli hızlı quiz uygulaması. Skorlar anonim takma adla kaydedilir, kategori bazlı ve genel Top 10 tablosu vardır.

- **Spec dokümanı:** `C:\Users\akino\Desktop\RapidQuizBackend\docs\rapid_quiz_proje_d_k_man.md` (Deployment bölümü: §11)
- **Backend repo (bu workspace):** `C:\Users\akino\Desktop\RapidQuizBackend`
  - Remote: `https://github.com/gokturkakinozsoy/RapidQuizBackend.git` (branch `master`)
  - Son commit: `f0a52fb` (Initial backend setup) — `opencode.md` eklenince yeni commit atılacak.
- **Frontend repo:** `C:\Users\akino\Desktop\RapidQuizFrontend`
  - Remote: `https://github.com/gokturkakinozsoy/RapidQuizFrontend.git` (branch `master`)
  - Son commit: `7f62581` (`chore: declare Node >=22.12 engine for deployment`)
- İki ayrı Git repo'su vardır.

---

## 2. Teknoloji Yığını

### Backend (`RapidQuizBackend`)
- Python 3.12, Django 5.2.x, Django REST Framework, drf-spectacular (Swagger/Redoc), django-cors-headers, WhiteNoise, dj-database-url, psycopg3, gunicorn, python-dotenv.
- PostgreSQL 15+ (lokal Docker'da `postgres:15-alpine`); `DATABASE_URL` yoksa geliştirme/test için SQLite (`db.sqlite3`) fallback.
- Docker: `Dockerfile` (python:3.12-slim) + `entrypoint.sh`:
  - `python manage.py migrate --noinput`
  - `python manage.py collectstatic --noinput`
  - `exec gunicorn config.wsgi:application --bind 0.0.0.0:${PORT:-8000} --workers 3 --timeout 60 --access-logfile - --error-logfile -`
- `docker-compose.yml`: `db` (postgres:15-alpine, port 5432, volume `postgres_data`) + `web` (port 8000, volume bind `.:/app`).
- `requirements.txt`: Django>=5.2,<6.0; DRF>=3.16,<4.0; drf-spectacular; django-cors-headers; dj-database-url; python-dotenv; psycopg[binary]; whitenoise; gunicorn.

### Frontend (`RapidQuizFrontend`)
- Vue 3.5 (Composition API, `<script setup>`), Vite 8, Pinia 4, Vue Router 5 (`createWebHistory`), Tailwind CSS v4 (CSS-first: `@import "tailwindcss"` + `@theme`), Axios.
- Font: Plus Jakarta Sans; açık tema; kategori renkleri:
  - Yazılım `#3B82F6`, Yapay Zeka `#8B5CF6`, Bilgisayar Mühendisliği `#06B6D4`, Ülkeler `#10B981`, Fizik `#F97316`.
- **Node şartı:** Vite 8 için Node `^20.19.0 || >=22.12.0`; `package.json` içinde `"engines": { "node": ">=22.12.0" }` eklendi.
- Build: `npm run build` → `dist/` (output).
- Host'ta Node/npm yok; build/test için Docker `node:22-alpine` kullanıldı:
  ```powershell
  docker run --rm -v "C:\Users\akino\Desktop\RapidQuizFrontend:/app" -v rapidquiz_frontend_node_modules:/app/node_modules -w /app node:22-alpine sh -c "npm install && npm run build"
  ```
- API adresi: `VITE_API_BASE_URL` (build-time), yoksa `http://localhost:8000/api/v1`.
- Sayfa yenilemede SPA route kaybı olmaması için barındırmada **Catchall Document = `index.html`** şart.

---

## 3. Backend API Kontratı (Özet)

Base URL lokal: `http://localhost:8000/api/v1`

| Metot | Endpoint | Açıklama |
|---|---|---|
| GET | `/health/` | `{"status":"ok"}` (throttle yok, auth yok) |
| GET | `/categories/` | Aktif kategoriler: `id, name, slug, description, color_hex, icon, question_count` |
| POST | `/sessions/start/` | Body: `{category_slug}` → 201; `session_id, category, total_questions, time_limit_seconds, current_index, question{id,text,options}` |
| POST | `/sessions/<uuid>/answer/` | Body: `{question_id, selected_option: "A".."D" \| null}` |
| POST | `/sessions/<uuid>/submit-score/` | Body: `{player_name}` → 201 `{rank, score, player_name}`; 400 eksik/geçersiz, 409 mükerrer |
| GET | `/scoreboard/?category=slug` | Kategori yoksa Genel Top 10; dizi: `{rank, player_name, category, score, correct_count, created_at}` |

- Diğer URL'ler: `/admin/`, `/api/docs/` (Swagger), `/api/redoc/`, `/api/schema/`.
- Cevap yanıtı (tamamlanmadıysa): `is_correct, correct_option, timed_out, earned_points, total_score, is_completed:false, current_index, next_question`.
- Son soruda: aynı alanlar + `is_completed:true` + `summary{total_score, correct_count, wrong_count, timeout_count}`.
- Puanlama: doğru cevap `+100` taban + `int(kalan_ms / 5000 * 50)` hız bonusu (max +50/soru; toplam max 3000).
- Süre: 5 sn/soru, sunucu tarafında 0.8 sn ağ toleransı (`NETWORK_TOLERANCE_SECONDS = 0.8`).
- `QuestionPublicSerializer` doğru cevabı (`correct_option`) soru gönderiminde **gizler**.
- Rate limit: DRF `AnonRateThrottle`, varsayılan `120/min` (`DRF_ANON_THROTTLE_RATE` ile değiştirilebilir).
- Seed: `python manage.py seed_questions` (5 kategori × 20 = 100 Türkçe soru; `update_or_create` ile **idempotent**).

### Kritik Backend Ayarları (`config/settings.py`)
- `DJANGO_SECRET_KEY` (prod'da güçlü rastgele değer zorunlu)
- `DJANGO_DEBUG` (varsayılan `True`; prod'da `False`)
- `DJANGO_ALLOWED_HOSTS` (virgülle; varsayılan `localhost,127.0.0.1,testserver`)
- `DJANGO_CSRF_TRUSTED_ORIGINS` (virgülle; admin login için prod domain)
- `DATABASE_URL` (`dj-database-url`; DO Managed PG'de `?sslmode=require`)
- `CORS_ALLOWED_ORIGINS` (virgülle; varsayılan `http://localhost:5173,http://127.0.0.1:5173`)
- `CORS_ALLOW_ALL_ORIGINS` (varsayılan `False`)
- `DJANGO_SECURE_SSL_REDIRECT` (varsayılan `False`; DO TLS'ini kendisi yönetiyor, health check için False bırakılabilir)
- `SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")`
- `SESSION_COOKIE_SECURE` / `CSRF_COOKIE_SECURE`: `DEBUG=False` iken varsayılan `True`.
- `PORT` (entrypoint okur, varsayılan 8000)
- `DRF_ANON_THROTTLE_RATE` (varsayılan `120/min`; gerekirse `300/min`)

---

## 4. Frontend Yapısı & Akış (Özet)

- Rotalar: `/` (Home), `/quiz/:slug` (Quiz), `/result` (Result), `/scoreboard` (Scoreboard), catch-all → `/`.
- Dosyalar:
  - `src/api/quizApi.js` — Axios (`fetchCategories`, `startSession`, `submitAnswer`, `submitScore`, `fetchScoreboard`, `getErrorMessage`).
  - `src/stores/quizStore.js` — Pinia; oturum/skor durumu `sessionStorage` (`rapidquiz_state_v1`) ile yedeklenir.
  - `src/router/index.js`
  - `src/components/`: `CategoryIcon.vue`, `CategoryCard.vue`, `TimerBar.vue`, `OptionButton.vue`, `ScoreTable.vue`.
  - `src/views/`: `HomeView.vue`, `QuizView.vue`, `ResultView.vue`, `ScoreboardView.vue`.
  - `src/App.vue` — sticky header (logo + Ana Sayfa / Skor Tablosu), footer.
- Akış: Home kategori seçimi → Quiz'de `3-2-1-Başla!` geri sayımı (sunucu süresi `startSession` çağrısıyla başlar) → tek soru + `1/20` ilerleme + 5 sn canlı timer → ~0.6 sn görsel geri bildirim → otomatik sonraki soru → Result (istatistik + isim formu) → skor kaydet → Scoreboard (`?category=slug&saved=1` banner + sekmeler).
- Klavye kısayolları: A/B/C/D ve 1/2/3/4.
- Timeout'ta `submitAnswer(sessionId, { question_id, selected_option: null })` gönderilir.
- Timer: `requestAnimationFrame`; son 2 sn'de uyarı (`#F59E0B` → `#EF4444` pulse).
- XSS: tüm metinler Vue interpolation ile escape edilir.
- Not: `QuizView.vue` içindeki `watch(..., { immediate: true })` geri çağrısında eski değerlerin `undefined` olabilmesi düzeltildi (`oldValues || []`). Bu hata tarayıcı testinde yakalanıp düzeltildi; tekrar bozulmamasına dikkat.

---

## 5. Mevcut Doğrulama Durumu (tamamlandı)

- Backend: 20 test geçti (lokal SQLite + Docker içinde PostgreSQL).
- Backend Docker stack çalışır durumda: `rapidquizbackend-web-1` (port 8000), `rapidquizbackend-db-1` (port 5432, healthy). Postgres seeded: 5 kategori / 100 soru.
- Frontend: Docker `node:22-alpine` ile `npm install` + `npm run build` başarılı (`dist/` üretildi).
- Gerçek tarayıcıda uçtan uca test edildi: ana sayfa → geri sayım → 20 soru → sonuç → isim kaydetme → kategori/Genel Top 10 sekmeleri → deep link. Test verileri DB'den temizlendi.
- Frontend dev sunucusu `rapidquiz-frontend-dev` container'ı (port 5173) çalışıyor olabilir; gerekirse `docker rm -f rapidquiz-frontend-dev`.
- Kullanıcı kendi testlerini yaptı ve "deployment'a geçebiliriz" dedi.

### Hızlı Komutlar
```powershell
# Backend (lokal)
cd C:\Users\akino\Desktop\RapidQuizBackend
docker compose up -d --build
docker compose exec -T web python manage.py seed_questions
docker compose exec -T web python manage.py test
docker compose logs --tail 50 web
docker compose ps

# Frontend (lokal dev, Docker Node)
docker run -d --name rapidquiz-frontend-dev -p 5173:5173 `
  -v "C:\Users\akino\Desktop\RapidQuizFrontend:/app" `
  -v rapidquiz_frontend_node_modules:/app/node_modules -w /app `
  node:22-alpine npm run dev -- --host 0.0.0.0 --port 5173

# Frontend build
docker run --rm -v "C:\Users\akino\Desktop\RapidQuizFrontend:/app" `
  -v rapidquiz_frontend_node_modules:/app/node_modules -w /app `
  node:22-alpine sh -c "npm run build"
```
- Host'ta `node`/`npm` PATH'te yok; Docker `node:22-alpine` kullan.
- PowerShell'de native komut stderr çıktıları bazen `NativeCommandError` / exit code 1 gösterir ama komut başarılı olabilir; sonucu ayrıca doğrula.

---

## 6. Deployment Kararları & DigitalOcean Durumu

### Kararlaştırılan Plan
- Sağlayıcı: **DigitalOcean App Platform** (manuel, tarayıcı üzerinden).
- Bölge (region): **`fra1` (Frankfurt)**.
- **Backend:** App Platform **Web Service** — GitHub repo `gokturkakinozsoy/RapidQuizBackend`, branch `master`, **Dockerfile** build, HTTP port `8000`, instance size `apps-s-1vcpu-0.5gb` (1 shared vCPU / 512 MiB, **$5/ay**), 1 instance, health check `/api/v1/health/`.
- **Veritabanı:** DigitalOcean **Managed PostgreSQL 17**, size `db-s-1vcpu-1gb` (1 vCPU / 1 GiB RAM / 10 GiB disk, **~$15.15/ay**), 1 node, region `fra1`, isim `rapidquiz-db`. Backend app, DB'ye **Trusted Source** olarak eklenecek.
- **Frontend:** App Platform **Static Site** — GitHub repo `gokturkakinozsoy/RapidQuizFrontend`, branch `master`, build `npm run build`, output `dist`, catchall `index.html`, **ücretsiz static site tier ($0)**.
- **Tahmini toplam:** ~$20.15/ay + vergi.
- Kullanıcı bu planı ve ücretli kaynak oluşturmayı onayladı.

### Önemli Bilinen Engel (2026-12-17)
- DO API üzerinden Managed PostgreSQL oluşturma denemesi şu hatayla reddedildi:
  `403 You need to provide a payment method before trying to create resources under your account`
- Hesap durumu: bakiye `$0.00`, `status: "warning"` (`Your team has created the maximum allowed number of Droplets...`), kayıtlı ödeme yöntemi görünmüyor.
- Kullanıcı ödeme yöntemi ekleyeceğini söyledi / bir sonraki oturumda manuel tarayıcıdan devam edilecek.
- **Bir sonraki oturumun ilk kontrolü:** DigitalOcean Cloud → Billing → Payment methods kısmında ödeme yöntemi var mı? Yoksa kullanıcı eklemeli. (App Platform Static Site ücretsiz olsa da backend servisi + Managed DB ücretli olduğu için ödeme yöntemi gerekli.)

### Bizim Yapmayacağımız Şey
- DO CLI, `doctl`, DO MCP tool'ları veya API ile kaynak **oluşturmayacağız**.
- Kullanıcı her adımı tarayıcıdan kendisi tıklayacak; biz ekran ekran yönlendireceğiz ve her adımda girilecek değerleri vereceğiz. (Gerekirse sadece durum kontrolü/doğrulama için tarayıcıdan URL test edilebilir.)

---

## 7. Bir Sonraki Oturum İçin Manuel Deployment Rehberi Taslağı

> Kullanıcıya sıfırdan, adım adım anlatılacak. Sıra önemli: Backend URL'i belli olmadan frontend env'i, frontend URL'i belli olmadan backend CORS'u girilemez. Önce backend + DB, sonra frontend, sonra CORS güncellemesi.

### Adım 0 — Ön Kontroller
- DigitalOcean hesabında **ödeme yöntemi** ekli mi? (Billing → Payment methods)
- Doğru team/hesap açık mı?
- GitHub hesaplarında iki repo da `master` dalında güncel mi? (`RapidQuizBackend`, `RapidQuizFrontend`) — DO'nun GitHub erişimi yetkili mi?
- Local'de `rapidquiz-db` vb. isim çakışması yok (henüz kaynak yok, apps/dbs boş).

### Adım 1 — Managed PostgreSQL Oluştur
1. DigitalOcean paneli → **Databases** → **Create Database**.
2. Engine: **PostgreSQL**; Version: **17**; Region: **Frankfurt (`fra1`)**.
3. Plan: Basic/Shared; **1 vCPU / 1 GiB RAM / 10 GiB disk** (`db-s-1vcpu-1gb`, ~$15.15/ay); 1 node (Primary only; HA kapalı).
4. Cluster adı: `rapidquiz-db` → Create Database.
5. Cluster `online` olana kadar bekle.
6. **Connection Details** sekmesinden connection string'i kopyala (ör. `postgresql://doadmin:...@...:25060/defaultdb?sslmode=require`). Parola gizli kalır; kullanıcı not alsın.
   - Not: DO URI'sinde kullanıcı `doadmin`, DB adı `defaultdb` olabilir; `DATABASE_URL` olarak bu URI kullanılabilir. `dj-database-url` `postgres://` ve `postgresql://` ikisini de kabul eder; `sslmode=require` korunmalı.
7. **Trusted Sources** (DB → Settings/Trusted Sources) bölümüne backend app ileride eklenecek (app oluşturulduktan sonra).

### Adım 2 — Backend Web Service (Docker) Oluştur
1. DigitalOcean → **Apps** → **Create App** → **GitHub** → repo `gokturkakinozsoy/RapidQuizBackend` → branch `master` → (isteğe bağlı Autodeploy: on) → Next.
2. Kaynak türü: **Web Service** (Dockerfile var; App Platform Dockerfile'ı algılar).
3. Ayarlar:
   - Resource: 1 container; Size: **Basic / Shared Fixed, 1 vCPU / 512 MiB** (`apps-s-1vcpu-0.5gb`, $5/ay).
   - Region: **fra1**.
   - HTTP Port: **8000**.
   - Dockerfile Path: `Dockerfile` (repo kökü).
   - Health Check: HTTP GET `/api/v1/health/` (port 8000; initial delay ~10–30 sn, timeout 5 sn, failure threshold 9).
   - App/component adı: `rapidquiz-api` (web component adı `web` kalabilir).
4. **Environment Variables** (App-level veya component-level; en az RUN_AND_BUILD_TIME):
   | Key | Değer | Not |
   |---|---|---|
   | `DJANGO_SECRET_KEY` | güçlü rastgele string (ör. `python -c "import secrets; print(secrets.token_urlsafe(50))"`) | Type: SECRET |
   | `DJANGO_DEBUG` | `False` | |
   | `DJANGO_ALLOWED_HOSTS` | `<backend-app-domain>` (ör. `rapidquiz-api-xxxxx.ondigitalocean.app`) — URL ilk deploy'dan sonra belli olur; başlangıçta `.ondigitalocean.app` yazılıp sonra daraltılabilir | |
   | `DJANGO_CSRF_TRUSTED_ORIGINS` | `https://<backend-app-domain>` | admin login için |
   | `DATABASE_URL` | Adım 1'deki connection string (`...?...sslmode=require`) | Type: SECRET önerilir |
   | `CORS_ALLOWED_ORIGINS` | İlk aşamada placeholder (`https://placeholder.example`) veya frontend URL'i; Adım 4'te güncellenecek | |
   | `PORT` | `8000` | DO otomatik ekleyebilir; garanti için eklenebilir |
   | `DRF_ANON_THROTTLE_RATE` | (opsiyonel) `300/min` | varsayılan `120/min` |
5. App adı: `rapidquiz-api` → **Create App**.
6. İlk deploy başlar. Build (Docker + pip) birkaç dakika sürebilir.
7. **Eğer deploy DB bağlantısı yüzünden başarısız olursa:** DB → **Trusted Sources** → backend uygulamasını (app UUID'si ile) ekle → backend app'te **Redeploy / Force Rebuild** yap. (`DATABASE_URL` doğru ve `sslmode=require` olduğundan emin ol.)
8. Backend URL'i not et: `https://<backend-app-domain>`.
9. Doğrulama (tarayıcı):
   - `https://<backend-app-domain>/api/v1/health/` → `{"status":"ok"}`
   - `https://<backend-app-domain>/api/v1/categories/` → 5 kategori, her biri `question_count: 0` olabilir (seed öncesi)
   - `https://<backend-app-domain>/api/docs/` → Swagger açılıyor mu?
10. **Seed** (tek sefer, idempotent): App Platform → backend app → **Console** → `python manage.py seed_questions`
    - Ardından `/api/v1/categories/` → 5 kategori, her birinde `question_count: 20` (toplam 100 soru).
    - (Opsiyonel admin kullanıcısı: Console'da `python manage.py createsuperuser`; `/admin/`.)
11. **Önemli:** `DJANGO_ALLOWED_HOSTS` alanını gerçek backend domain'i ile güncelle (veya `.ondigitalocean.app` bırak; spec'te gerçek domain önerilir). Değişiklik kaydedilince app otomatik redeploy olur.

### Adım 3 — Frontend Static Site Oluştur
1. DigitalOcean → **Apps** → **Create App** → **GitHub** → repo `gokturkakinozsoy/RapidQuizFrontend` → branch `master` → Next.
2. Kaynak türü: **Static Site**.
3. Ayarlar:
   - App/site adı: `rapidquiz-web`.
   - Build Command: `npm run build`
   - Output Directory: `dist`
   - Catchall Document: `index.html` (SPA route yenilemeleri için; error document yerine bu seçilmeli).
   - Environment: Node.js (`node-js`), `package.json` içinde `engines.node >=22.12.0` var. (Build Node sürümüyle ilgili hata alınırsa DO ayarlarında Node 22'ye zorlamak gerekebilir; ör. `.nvmrc` veya build env `NODE_VERSION=22`.)
   - Region: `fra1` (static site CDN'li olsa da seçilebilir; backend ile aynı bölge önerilir).
4. **Environment Variables (BUILD_TIME):**
   | Key | Değer |
   |---|---|
   | `VITE_API_BASE_URL` | `https://<backend-app-domain>/api/v1` (sonda `/` olmadan; ör. `https://rapidquiz-api-xxxxx.ondigitalocean.app/api/v1`) |
   - **Kritik:** Vite env değişkenleri build sırasında JS'e gömülür. Backend URL'i değişirse veya env sonradan eklenirse Static Site'ın **yeniden deploy/rebuild** edilmesi gerekir.
5. Static Site ücretsiz tier'da ($0) oluşturulur → deploy tamamlanınca frontend URL'i not et: `https://<frontend-app-domain>` (ör. `https://rapidquiz-web-xxxxx.ondigitalocean.app`).

### Adım 4 — CORS'u Bağla (Backend Env Güncelle)
1. Backend app → Settings → Environment Variables → `CORS_ALLOWED_ORIGINS` değerini **gerçek frontend origin'i** ile değiştir:
   - `https://<frontend-app-domain>` (şema + host; sonda `/` yok; birden fazla origin virgülle ayrılır)
   - (Lokal test de isteniyorsa: `http://localhost:5173` eklenebilir ama production'da gerekmez.)
2. Aynı ekranda `DJANGO_CSRF_TRUSTED_ORIGINS` = `https://<backend-app-domain>` ve `DJANGO_ALLOWED_HOSTS` = `<backend-app-domain>` (veya `.ondigitalocean.app`) olduğunu doğrula.
3. Save → backend otomatik redeploy olur; deployment "Active" olana kadar bekle.

### Adım 5 — Canlı Doğrulama
Tarayıcıda frontend URL'ini aç ve kontrol et:
1. Ana sayfa: 5 kategori kartı yüklenir (API CORS çalışıyor).
2. Bir kategori seç → `3-2-1-Başla!` → 20 soru; her soruda 5 sn timer, ilerleme `1/20`, doğru/yanlış/süre doldu geri bildirimi, otomatik sonraki soru.
3. Bitince Result ekranı; isim gir → "Skoru Kaydet" → Scoreboard yönlendirme + banner + ilgili kategori tab'ı.
4. "Genel Top 10" tab'ı ve diğer kategori tab'ları çalışıyor mu?
5. **Deep link yenileme:** `/scoreboard` sayfasında F5 → 404 olmamalı (catchall `index.html`).
6. **Mobil görünüm:** kategori kartları, 56px seçenek butonları, tablolar.
7. **Tarayıcı konsolu:** CORS / mixed content / 404 hatası olmamalı.
8. Backend logları: App Platform → app → Logs; `gunicorn` erişim logları ve migrate/collectstatic çıktısı kontrol edilir.
9. Test skorunu canlı DB'den temizlemek gerekirse Console:
   `python manage.py shell -c "from quiz.models import Scoreboard, QuizSession; Scoreboard.objects.all().delete(); QuizSession.objects.all().delete(); print('temiz')"`

### Olası Sorunlar & Çözümler
- **Deploy fail / migrate hata:** DB Trusted Sources'a app eklenmemiş olabilir veya `DATABASE_URL` yanlış/`sslmode=require` eksik. Düzeltip redeploy.
- **502 / health check fail:** Container 8000 portunu dinlemiyor olabilir; `PORT` env = 8000 ve `http_port` 8000; health path `/api/v1/health/`. Entrypoint migrate+collectstatic sürerken ilk health check'ler için `initial_delay_seconds` artırılabilir.
- **CORS hatası:** Backend `CORS_ALLOWED_ORIGINS` birebir frontend origin'i olmalı (`https://...`, sonda `/` yok). Değişiklik sonrası backend redeploy.
- **Frontend boş / API istekleri localhost'a gidiyor:** `VITE_API_BASE_URL` build-time env eksik veya değişiklikten sonra rebuild yapılmamış. Static Site'ı yeniden deploy et.
- **`/scoreboard` yenilemesinde 404:** Static Site'ta Catchall Document `index.html` değil.
- **Node build hatası:** Node sürümü 22.12+ değil; `package.json` `engines` alanına rağmen sorun olursa build ortamını Node 22'ye sabitle.
- **`ALLOWED_HOSTS` 400 Bad Request:** Backend domain'i eklenmemiş; güncelle ve redeploy.
- **Admin login CSRF hatası:** `DJANGO_CSRF_TRUSTED_ORIGINS=https://<backend-domain>` ekle.
- **Rate limit (429):** `DRF_ANON_THROTTLE_RATE` düşükse artır (ör. `300/min`).
- **Maliyet:** Static Site ücretsiz; backend servis $5/ay; Managed PostgreSQL ~$15.15/ay. Kullanılmayan kaynaklar (DB/app) panelden destroy edilirse ücret durur.

### İsteğe Bağlı Sonraki Adımlar
- `master`'a push'ta otomatik deploy (Deploy on Push) kontrolü.
- Custom domain bağlama (frontend + backend) ve CORS/ALLOWED_HOSTS/CSRF güncelleme.
- Backend için `DJANGO_DEBUG=False` ile admin statik dosyaları WhiteNoise üzerinden geliyor mu kontrolü.
- Production seed'in bir kez çalıştırıldığını doğrulama (categories `question_count: 20`).

---

## 8. Bir Sonraki Oturumda İlk Mesaj İçin Hatırlatma

Kullanıcı "DigitalOcean'a sıfırdan nasıl app ve static site deploy ederim, anlat" diyecek. Yanıt:
- Önce ödeme yöntemi/hesap kontrolü.
- Yukarıdaki Adım 1–5 sırasıyla, her adımda DigitalOcean panelindeki tam menü yolları ve alanlara girilecek değerlerle (tıklama tıklama) ilerle.
- Biz kaynak oluşturmayacağız; kullanıcı manuel yapacak, biz sadece yönlendireceğiz ve her adım sonunda doğrulama isteyeceğiz.
- Gerçek URL'ler oluştukça placeholder'ları (backend domain, frontend domain) güncelle.
- Sorun olursa logs/health endpoint/CORS üzerinden teşhis öner.
