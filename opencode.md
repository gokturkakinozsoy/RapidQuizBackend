# Rapid Quiz — Proje & Deployment Notları (opencode.md)

> Son güncelleme: 2026-12-20
> Bu dosya, yeni bir OpenCode oturumunda projeye ve deployment'a hızlıca devam edebilmek için tutulan notlardır.
> **Deployment hedefi:** Veritabanı **Supabase (PostgreSQL)**, deploy **Vercel**. Ayrıntılı rehber: `docs/deployment-supabase-vercel.md`.
> **Durum (2026-12-20):** Canlıya alındı. **Tek public URL:** `https://rapidquiz-frontend.vercel.app` (proje `rapidquiz-frontend`, `prj_jUC7WP96JKNqnphKAdg2qeIki2S3`) — `/api`, `/admin`, `/static` yolları frontend `vercel.json` rewrite'larıyla `https://rapidquiz-backend.vercel.app` (proje `rapidquiz-backend`, `prj_70RFjNedubPGSTdHcxlEEoBzC05f`) adresine proxy'lenir; SPA `/index.html`'e düşer. Supabase projesi: `zytlsmusmscmvheqdevg` (`eu-central-1`). Backend env: `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=False`, `DATABASE_URL` (transaction pooler 6543, secret), `DJANGO_ALLOWED_HOSTS=rapidquiz-frontend.vercel.app`, `DJANGO_CSRF_TRUSTED_ORIGINS=https://rapidquiz-frontend.vercel.app`, `CORS_ALLOWED_ORIGINS=https://rapidquiz-frontend.vercel.app`, `DRF_ANON_THROTTLE_RATE=300/min`. Frontend env: `VITE_API_BASE_URL=/api/v1`. GitHub push'ları otomatik deploy tetikler (backend `master`, frontend `master`). Lokal `.env` mevcut (gitignore'da).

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

## 6. Deployment Kararları — Supabase + Vercel

### Kararlaştırılan Plan
- **Veritabanı:** Supabase PostgreSQL (ücretsiz plan), bölge `eu-central-1` (Frankfurt).
- **Backend:** Vercel (Hobby), Django ASGI Function (`config/asgi.py`), bölge `fra1`, `maxDuration: 30`, Python 3.12.
  - Vercel, Django'yu `manage.py` üzerinden otomatik algılar; `collectstatic`'i otomatik çalıştırır ve statikleri CDN'den sunar. `api/index.py` / `builds` gerekmez.
  - Bağlantı: Supabase **Transaction Pooler** (port 6543, `...pooler.supabase.com`, `?sslmode=require`). `settings.py` pooler için `prepare_threshold=None` + `DISABLE_SERVER_SIDE_CURSORS` uygular; `VERCEL` ortamında `CONN_MAX_AGE=0`.
  - Migration'lar Vercel deploy'da çalışmaz; lokalden Supabase Session Pooler (5432) ile `migrate`, `seed_questions`, `harden_supabase` çalıştırılır.
- **Frontend:** Vercel Static/Vite projesi (`RapidQuizFrontend`), tek public URL. `VITE_API_BASE_URL=/api/v1` (same-origin); `vercel.json` rewrite'ları `/api`, `/admin`, `/static` yollarını backend'e proxy'ler, kalan yolları `/index.html`'e yönlendirir. `/api/:path*` yerine `/api/(.*)` + `$1` kullanılır (sonda `/` olan yollar aksi halde eşleşmez).
- **Detaylı rehber:** `docs/deployment-supabase-vercel.md`

### Hesap Durumu (2026-12-20)
- **RapidQuiz Supabase projesi oluşturuldu:** ref `zytlsmusmscmvheqdevg`, isim `rapidquiz`, region `eu-central-1`, pooler `aws-0-eu-central-1.pooler.supabase.com` (5432 session / 6543 transaction). Uygulama rolü: `rapidquiz_app.zytlsmusmscmvheqdevg` (parola Vercel secret + lokal `.env`; repoda yok). `migrate` + `seed_questions` + `harden_supabase` tamamlandı: 14 tablo, 5 kategori, 100 soru, tüm public tablolarda RLS açık, anon erişimi yok.
- Diğer Supabase projeleri: `kararsizim` (eu-central-1, ACTIVE_HEALTHY — başka bir Django uygulamasına ait, `polls_*` tabloları var), `Pizza` ve `gokturkakinozsoy's Project` (INACTIVE, ap-northeast-2). Bunlarla veri karıştırılmamalı.
- Bağlı Vercel hesabında önceden 2 proje vardı: `kararsizim` (Django, canlı değil) ve `akin-fitness-salonu`. RapidQuiz için oluşturulanlar: `rapidquiz-backend` (`prj_70RFjNedubPGSTdHcxlEEoBzC05f`, GitHub `gokturkakinozsoy/RapidQuizBackend`, branch `master`, framework `django`, region `fra1`) ve `rapidquiz-frontend` (`prj_jUC7WP96JKNqnphKAdg2qeIki2S3`, GitHub `gokturkakinozsoy/RapidQuizFrontend`, branch `master`, framework `vite`, `dist`). Frontend reposuna `vercel.json` eklendi: SPA deep-link rewrite + `/api` `/admin` `/static` backend proxy'leri (commit `2cfac98`).

### Kaynak Oluşturma Yetkisi
- Kullanıcı, 2026-12-20 oturumunda "MCP ile sen oluştur" diyerek Supabase + Vercel projelerinin MCP araçlarıyla oluşturulmasına ve yapılandırılmasına onay verdi.

---

## 7. Deployment Rehberi (Özet — tamamlandı)

Tam adımlar: `docs/deployment-supabase-vercel.md`.

1. **Supabase projesi:** `rapidquiz` (`zytlsmusmscmvheqdevg`, `eu-central-1`) oluşturuldu; uygulama rolü `rapidquiz_app.<ref>` (parola Vercel `DATABASE_URL` secret + lokal `.env`). Pooler host `aws-0-eu-central-1.pooler.supabase.com` (5432 session, 6543 transaction).
2. **Şema + seed + güvenlik:** Lokalden çalıştırıldı ve doğrulandı: 14 tablo, 5 kategori, 100 soru, tüm `public` tablolarında RLS açık, `anon` select yetkisi yok. Yeni migration sonrası lokalden `python manage.py migrate` (`.env` session pooler 5432) çalıştırılmalı; `harden_supabase` yeniden çalıştırılabilir (idempotent).
3. **GitHub:** Backend commit `b6d7d41` (`chore: configure Supabase and Vercel deployment`) + `0d2b79f` (kök `/` API index), Frontend commit `759a735` (SPA rewrite), `d7e04d1` + `2cfac98` (tek URL proxy) → `master` dalına push edildi. Push'lar Vercel otomatik deploy'unu tetikler.
4. **Backend Vercel:** `rapidquiz-backend` → `https://rapidquiz-backend.vercel.app`. Env: `DJANGO_SECRET_KEY` (sensitive), `DJANGO_DEBUG=False`, `DATABASE_URL` (6543 pooler, sensitive), `DJANGO_ALLOWED_HOSTS=rapidquiz-frontend.vercel.app`, `DJANGO_CSRF_TRUSTED_ORIGINS=https://rapidquiz-frontend.vercel.app`, `CORS_ALLOWED_ORIGINS=https://rapidquiz-frontend.vercel.app`, `DRF_ANON_THROTTLE_RATE=300/min`. Host/CSRF Vercel domainlerinden otomatik gelir.
5. **Frontend Vercel:** `rapidquiz-frontend` → `https://rapidquiz-frontend.vercel.app` (tek public URL). Env: `VITE_API_BASE_URL=/api/v1`; `vercel.json` `/api`, `/admin`, `/static` → backend proxy, kalan yollar → `/index.html`.
6. **Doğrulama (tek URL):** `/` → 200 HTML; `/scoreboard` → 200 HTML (SPA); `/api` + `/api/` → 200 JSON; `/api/v1/health/` → `{"status":"ok"}`; `/api/v1/categories/` → 5 kategori × 20; `/api/docs/` → 200; `/admin/login/` → 200 ve CSRF'li POST kabul ediliyor; `/static/admin/css/base.css` → 200 CSS; `POST /api/v1/sessions/start/` → 201, `/answer/` → 200; test oturumları DB'den temizlendi.

### Vercel'e Özel Notlar
- Env değişikliği sonrası **Redeploy** gerekir (özellikle `VITE_API_BASE_URL` build-time gömülür). Env değişince MCP `create_deployment` ile `forceNew: "1"` kullanılabilir.
- Vercel `rewrites` için `:path*` kalıbı sonda `/` olan yolları eşleştirmez; proxy kalıplarında `/(.*)` + `$1` regex kullanın.
- Supabase doğrudan bağlantı (`db.<ref>.supabase.co`) IPv6 olduğu için Vercel'den kullanılmaz; pooler zorunlu.
- `DJANGO_DEBUG` Vercel'de tanımlı değilse otomatik `False`; `SESSION_COOKIE_SECURE`/`CSRF_COOKIE_SECURE` `not DEBUG` ile `True` olur.
- Vercel `regions` `fra1` = Supabase `eu-central-1` (Frankfurt).
- `.env` ve `.vercel` gitignore'da; secret'lar repoya girmez.
- Vercel Hobby planı ücretsizdir; Supabase ücretsiz plan kullanılmayan projeyi duraklatabilir (Restore gerekir).

---

## 8. Bir Sonraki Oturum İçin Notlar

- **Tek public URL:** `https://rapidquiz-frontend.vercel.app` — uygulama `/`, API `/api/v1/...`, Swagger `/api/docs/`, admin `/admin/`, SPA deep-link `/scoreboard`. Backend doğrudan adres: `https://rapidquiz-backend.vercel.app`.
- Supabase MCP proje ref: `zytlsmusmscmvheqdevg`; Vercel MCP team ID: `team_MtUu8VJGn4n973jEHDIfavmy`.
- Yeni migration eklenirse: lokal `.env` (session pooler 5432) ile `python manage.py migrate` + gerekirse `harden_supabase`; ardından GitHub push (Vercel otomatik deploy).
- Admin kullanıcısı henüz oluşturulmadı (gerekirse `python manage.py createsuperuser` lokalden Supabase'e karşı çalıştırılır).
- Sorun olursa `docs/deployment-supabase-vercel.md` §7 sorun giderme tablosuna bak.
