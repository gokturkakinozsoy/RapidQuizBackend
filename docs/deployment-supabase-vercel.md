# Rapid Quiz — Supabase + Vercel Deployment Rehberi

> Son güncelleme: 2026-12-20
> Mimari: **Vue frontend (Vercel)** → **Django REST backend (Vercel Function, `fra1`)** → **Supabase PostgreSQL (`eu-central-1`, Transaction Pooler 6543)**

Bu rehber, backend'in DigitalOcean yerine **Supabase** veritabanı ve **Vercel** üzerinde çalışması için yapılan kod ayarlarını ve adım adım kurulumu anlatır.

> **Mevcut kurulum (2026-12-20):** Supabase projesi oluşturuldu: isim `rapidquiz`, ref `zytlsmusmscmvheqdevg`, bölge `eu-central-1`, pooler host `aws-0-eu-central-1.pooler.supabase.com`. Uygulama, `postgres` yerine bu proje için oluşturulan `rapidquiz_app` rolüyle (`rapidquiz_app.zytlsmusmscmvheqdevg`) bağlanır; parola Vercel `DATABASE_URL` (secret) ve lokal `.env` içindedir, repoya yazılmaz. Şema (`migrate`), seed (`seed_questions`) ve RLS sıkılaştırması (`harden_supabase`) çalıştırıldı: `public` şemasında 14 tablo, 5 kategori / 100 soru, tüm tablolarda RLS açık, `anon`/`authenticated` erişimi yok.
> **Canlı URL (tek adres):** `https://rapidquiz-frontend.vercel.app` (Vercel projesi `rapidquiz-frontend`). Frontend `vercel.json` üzerinden `/api`, `/admin`, `/static` yollarını `https://rapidquiz-backend.vercel.app` (Vercel projesi `rapidquiz-backend`) adresine proxy'ler; tarayıcıda tek origin kullanılır, CORS gerekmez. Frontend env: `VITE_API_BASE_URL=/api/v1`. Backend env: `DATABASE_URL` (transaction pooler 6543), `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=False`, `DJANGO_ALLOWED_HOSTS=rapidquiz-frontend.vercel.app`, `DJANGO_CSRF_TRUSTED_ORIGINS=https://rapidquiz-frontend.vercel.app`, `CORS_ALLOWED_ORIGINS=https://rapidquiz-frontend.vercel.app` (opsiyonel), `DRF_ANON_THROTTLE_RATE=300/min`. Backend'e doğrudan da erişilebilir: `https://rapidquiz-backend.vercel.app`.

---

## 1. Yapılan Kod Değişiklikleri (hazır)

| Dosya | Amaç |
|---|---|
| `vercel.json` | Django ASGI entrypoint (`config/asgi.py`) için Vercel Functions ayarı: bölge `fra1`, `maxDuration: 30`. Vercel Django'yu `manage.py` üzerinden otomatik algılar; `collectstatic`'i build sırasında kendisi çalıştırır ve statik dosyaları CDN'den sunar. |
| `.python-version` | Vercel Python sürümü `3.12`. |
| `config/settings.py` | Vercel algılama (`IS_VERCEL`), otomatik `ALLOWED_HOSTS`/`CSRF_TRUSTED_ORIGINS` (Vercel domainleri), `DEBUG` güvenli varsayılanı, Supabase pooler uyumu (`prepare_threshold=None`, `DISABLE_SERVER_SIDE_CURSORS`, `sslmode=require`, sunucusuzda `CONN_MAX_AGE=0`). |
| `quiz/management/commands/harden_supabase.py` | Supabase `public` şemasındaki tüm tablolarda RLS'yi açar, `anon`/`authenticated` erişimini kaldırır. |
| `.env.example` | Supabase bağlantı örnekleri ve Vercel notlarıyla güncellendi. |
| `.gitignore` | `.vercel` ve `.env*.local` eklendi. |

Vercel'in Django desteği (`manage.py` + `ASGI_APPLICATION`) sayesinde `api/index.py`, `builds`, `routes` gibi ek yapılandırmalara gerek yoktur. Proje ayarlarında `ASGI_APPLICATION = "config.asgi.application"` tanımlı olduğu için Vercel `config/asgi.py` entrypoint'ini kullanır.

---

## 2. Supabase Projesi Oluşturma

1. [supabase.com/dashboard](https://supabase.com/dashboard) → **New project**.
2. Ayarlar:
   - **Name:** `rapidquiz` (veya benzeri)
   - **Database Password:** güçlü bir parola (kaydedin; bağlantı adresinde gerekir)
   - **Region:** `eu-central-1` (Frankfurt) — Vercel `fra1` ile aynı bölge, düşük gecikme.
3. Proje `ACTIVE_HEALTHY` olana kadar bekleyin.
4. **Connect** (üst bar) → **Connection string** → **Transaction pooler** (port `6543`) seçin. Adres şu formattadır:
   ```text
   postgresql://postgres.<PROJECT_REF>:<URL_ENCODED_PASSWORD>@aws-0-eu-central-1.pooler.supabase.com:6543/postgres?sslmode=require
   ```
   Bu adresi Vercel'de `DATABASE_URL` olarak kullanacaksınız.

> **Neden pooler?** Supabase'in doğrudan bağlantısı (`db.<ref>.supabase.co:5432`) yalnızca IPv6 sunar; Vercel Functions IPv4 üzerinden bağlanır. Bu yüzden pooler adresi (`...pooler.supabase.com`) zorunludur.
>
> **Transaction pooler (6543):** Sunucusuz ortamda çok sayıda kısa ömürlü bağlantı için en uygun seçenektir. PgBouncer prepared statement desteklemediği için `settings.py` otomatik olarak `prepare_threshold=None` ve `DISABLE_SERVER_SIDE_CURSORS=True` uygular.
>
> **Session pooler (5432):** Aynı host üzerinde `5432` portu. Lokal makineden `migrate`, `seed_questions`, `harden_supabase` gibi uzun süren komutlar için bunu kullanın (veya 6543 de çalışır; 5432 daha güvenli).
>
> **Özel rol ile bağlantı (bu projedeki kurulum):** `postgres` rolünün parolası yönetim paneline bırakılmadan, SQL ile ayrı bir uygulama rolü oluşturuldu:
> ```sql
> CREATE ROLE rapidquiz_app WITH LOGIN PASSWORD '<GUCLU_PAROLA>' NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT;
> GRANT USAGE, CREATE ON SCHEMA public TO rapidquiz_app;
> ```
> Bu rolle pooler bağlantı kullanıcı adı `rapidquiz_app.<PROJECT_REF>` olur (ör. `rapidquiz_app.zytlsmusmscmvheqdevg`). Tabloları bu rol oluşturur, dolayısıyla sahibidir; `harden_supabase` RLS'yi açtığında Django etkilenmez.

---

## 3. Veritabanı Şeması, Seed ve Güvenlik (lokal makineden)

Aşağıdaki komutları **kendi bilgisayarınızda**, proje kökünde çalıştırın. `.env` dosyanızdaki `DATABASE_URL`, Supabase **Session pooler (5432)** adresi olmalı:

```env
DATABASE_URL=postgresql://postgres.<PROJECT_REF>:<PASSWORD>@aws-0-eu-central-1.pooler.supabase.com:5432/postgres?sslmode=require
```

```powershell
# Bağımlılıklar (bir kez)
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt

# Tabloları oluştur
.\.venv\Scripts\python manage.py migrate

# 5 kategori × 20 = 100 soru (idempotent)
.\.venv\Scripts\python manage.py seed_questions

# Supabase güvenliği: public tablolarda RLS aç + anon/authenticated erişimini kaldır
.\.venv\Scripts\python manage.py harden_supabase

# (Opsiyonel) Admin kullanıcısı
.\.venv\Scripts\python manage.py createsuperuser
```

> **Önemli:** Vercel deploy sırasında `migrate` çalıştırmaz. Şema değişikliği olan her yeni migration'dan sonra yukarıdaki `migrate` komutunu Supabase'e karşı **lokalden** çalıştırın.
>
> **`harden_supabase` neden gerekli?** Supabase, `public` şemasındaki tablolara `anon` ve `authenticated` rolleri için varsayılan yetki verir ve PostgREST (Data API) bu şemayı dışarı açar. RLS olmadan anon key ile quiz tabloları okunup yazılabilir. Komut tüm `public` tablolarında RLS'yi açar ve bu rollerin yetkilerini alır; Django `postgres` (tablo sahibi) olarak bağlandığı için etkilenmez. Bu yüzden RapidQuiz için **ayrı bir Supabase projesi** kullanın. Ek olarak Supabase panelinde **Project Settings → Data API → Enable Data API** seçeneğini kapatabilirsiniz (backend PostgREST kullanmıyor).

---

## 4. Backend'i Vercel'e Deploy Etme

### 4.1 GitHub'a gönderin

Vercel Git entegrasyonu GitHub reposunu ister. Bu klasörde `.git` yoksa:

```powershell
git init
git add .
git commit -m "chore: configure Supabase and Vercel deployment"
git branch -M master
git remote add origin https://github.com/gokturkakinozsoy/RapidQuizBackend.git
git push -u origin master
```

> `.env` dosyası `.gitignore`'da; kesinlikle commit edilmemeli.

### 4.2 Vercel projesi

1. [vercel.com/new](https://vercel.com/new) → GitHub reposundan `RapidQuizBackend` → **Import**.
2. Ayarlar (Vercel Django'yu otomatik algılar):
   - **Framework Preset:** Django
   - **Root Directory:** `./`
   - **Build Command:** boş/varsayılan (Vercel `collectstatic`'i otomatik çalıştırır)
   - **Output Directory:** boş/varsayılan
   - **Function Region:** Frankfurt (`fra1`) — `vercel.json` içinde de sabit.
   - **Python Version:** 3.12 (`.python-version` ile sabit).
3. **Environment Variables** (Production + Preview ortamlarına ekleyin):

   | Değişken | Değer | Not |
   |---|---|---|
   | `DJANGO_SECRET_KEY` | `python -c "import secrets; print(secrets.token_urlsafe(50))"` çıktısı | Secret; Vercel'de `python` yoksa lokalden üretin |
   | `DJANGO_DEBUG` | `False` | Vercel'de tanımlanmazsa da otomatik `False` |
   | `DATABASE_URL` | Supabase **Transaction pooler (6543)** adresi (`...?sslmode=require`) | Secret |
   | `CORS_ALLOWED_ORIGINS` | `https://<frontend-domain>` | Tek URL proxy kullanılıyorsa opsiyonel; frontend farklı origin'den doğrudan backend'e istek atıyorsa gerekli |
   | `DRF_ANON_THROTTLE_RATE` | `300/min` (opsiyonel) | Varsayılan `120/min` |
   | `DJANGO_ALLOWED_HOSTS` | `rapidquiz-frontend.vercel.app` (tek URL proxy için) | Boş bırakılırsa `VERCEL_URL` / `VERCEL_PROJECT_PRODUCTION_URL` ve `.vercel.app` otomatik eklenir |
   | `DJANGO_CSRF_TRUSTED_ORIGINS` | `https://rapidquiz-frontend.vercel.app` (proxy üzerinden `/admin/` için) | Vercel domainleri otomatik eklenir |

4. **Deploy** → build (pip install + collectstatic) birkaç dakika sürer.
5. Deploy tamamlanınca backend adresinizi not edin: `https://<proje>.vercel.app`.

> Not: Vercel'de ortam değişkeni değiştirdiğinizde yeni değerin devreye girmesi için **Redeploy** gerekir.

---

## 5. Doğrulama

Tarayıcıdan veya `curl` ile:

| Adres | Beklenen |
|---|---|
| `https://<frontend>.vercel.app/` | Quiz ana sayfası açılır |
| `https://<frontend>.vercel.app/api/v1/health/` | `{"status":"ok"}` (proxy üzerinden) |
| `https://<frontend>.vercel.app/api/v1/categories/` | 5 kategori; seed sonrası her birinde `question_count: 20` |
| `https://<frontend>.vercel.app/api/docs/` | Swagger UI açılır |
| `https://<frontend>.vercel.app/admin/` | Admin login sayfası açılır |
| `https://<frontend>.vercel.app/scoreboard` | SPA deep-link yenilemede 200 döner |
| `https://<backend>.vercel.app/api/v1/health/` | Doğrudan backend erişimi de `{"status":"ok"}` döner |

---

## 6. Frontend'i Vercel'e Deploy Etme ve CORS

1. Vercel'de **Add New → Project** → `RapidQuizFrontend` reposunu içe aktarın.
2. **Framework Preset:** Vite; **Build Command:** `npm run build`; **Output Directory:** `dist`; Node 22.
3. **Environment Variables** (Production + Preview):
   - `VITE_API_BASE_URL` = `/api/v1` (same-origin; `/api/*` istekleri `vercel.json` ile backend'e proxy'lenir). Frontend farklı origin'den doğrudan backend'e bağlanacaksa `https://<backend>.vercel.app/api/v1` yazılabilir; bu durumda backend'de `CORS_ALLOWED_ORIGINS` ayarlanmalıdır.
   - Vite env değişkenleri build sırasında gömülür; değiştirince **Redeploy** şart.
4. Tek URL (frontend origin'i) için frontend kökündeki `vercel.json`: `/api`, `/admin`, `/static` yollarını backend'e proxy'ler, kalan yolları SPA'ya (`/index.html`) yönlendirir:
   ```json
   {
     "rewrites": [
       { "source": "/api", "destination": "https://<backend>.vercel.app/api/" },
       { "source": "/api/(.*)", "destination": "https://<backend>.vercel.app/api/$1" },
       { "source": "/admin", "destination": "https://<backend>.vercel.app/admin/" },
       { "source": "/admin/(.*)", "destination": "https://<backend>.vercel.app/admin/$1" },
       { "source": "/static/(.*)", "destination": "https://<backend>.vercel.app/static/$1" },
       { "source": "/(.*)", "destination": "/index.html" }
     ]
   }
   ```
   > `/api/:path*` gibi `:path*` kalıpları **sonda `/` olan** yolları eşleştirmez (ör. `/api/v1/health/` SPA'ya düşer); bu yüzden `/(.*)` + `$1` regex kalıbı kullanılır.
5. Backend'de proxy host'larına izin verin (Production + Preview) ve **Redeploy** edin:
   ```text
   DJANGO_ALLOWED_HOSTS=rapidquiz-frontend.vercel.app
   DJANGO_CSRF_TRUSTED_ORIGINS=https://rapidquiz-frontend.vercel.app
   CORS_ALLOWED_ORIGINS=https://rapidquiz-frontend.vercel.app   # opsiyonel, same-origin proxy'de gerekmez
   ```
   (Lokal geliştirme için `CORS_ALLOWED_ORIGINS`'a `http://localhost:5173` eklenebilir.)

---

## 7. Sık Karşılaşılan Sorunlar

| Belirti | Neden / Çözüm |
|---|---|
| `prepared statement "s1" already exists` | Transaction pooler'da prepared statement açık kalmış. `DATABASE_URL` portu `6543` (pooler) olmalı ve `settings.py` içindeki `prepare_threshold=None` ayarı korunmalı. |
| `Tenant or user not found` | Pooler kullanıcı adı `postgres.<PROJECT_REF>` formatında değil; Supabase panelindeki pooler adresini birebir kopyalayın. |
| Bağlantı zaman aşımı / `connection refused` | Doğrudan `db.<ref>.supabase.co` (IPv6) kullanılıyor; Vercel'den erişilemez. Pooler adresi kullanın. |
| `relation "quiz_category" does not exist` | Supabase'e `migrate` çalıştırılmamış. Bölüm 3'teki komutu uygulayın. |
| `DisallowedHost` / 400 | `DJANGO_ALLOWED_HOSTS` değerini kontrol edin; özel domain kullanıyorsanız ekleyin. |
| Admin login CSRF hatası | `DJANGO_CSRF_TRUSTED_ORIGINS` değerine `https://<backend-domain>` ekleyin (özel domain için gerekli; Vercel domainleri otomatik). Tek URL proxy kullanılıyorsa frontend origin'i de (`https://<frontend>.vercel.app`) eklenmelidir. |
| Proxy'de `/api/v1/.../` istekleri JSON yerine `index.html` dönüyor | `vercel.json` içinde `/api/:path*` kullanılmış olabilir; `:path*` sonda `/` ile eşleşmez. `/api/(.*)` → `.../api/$1` regex kalıbına geçin. |
| `DisallowedHost` proxy üzerinden `/api/` çağrılarında | Backend `DJANGO_ALLOWED_HOSTS` değerine frontend domain'ini (`rapidquiz-frontend.vercel.app`) ekleyin ve backend'i redeploy edin. |
| Tarayıcıda CORS hatası | `CORS_ALLOWED_ORIGINS` frontend origin'iyle birebir aynı olmalı (şema + host, sonda `/` yok); değişiklik sonrası backend redeploy. |
| Frontend istekleri `localhost:8000`'e gidiyor | Frontend'de `VITE_API_BASE_URL` eksik veya redeploy edilmemiş. |
| Supabase projesi bir süre sonra yavaş/hatalı | Ücretsiz planda kullanılmayan proje duraklatılır (pause); panelden **Restore** edin. |
| Fonksiyon bölgesi uyuşmazlığı | Supabase bölgesi `eu-central-1` ise Vercel `regions` `fra1` olmalı. Farklı bölge seçtiyseniz `vercel.json` içindeki `regions` değerini güncelleyin (ör. `eu-west-1` → `dub1`, `us-east-1` → `iad1`). |

---

## 8. Lokal Geliştirme (değişmedi)

- Docker yoksa `DATABASE_URL` boş bırakılarak SQLite ile çalışılabilir; veya `docker compose up -d --build`.
- Lokal Docker akışı `Dockerfile` + `entrypoint.sh` (migrate + collectstatic + gunicorn) ile aynen devam eder; bu dosyalar Vercel tarafından kullanılmaz.
