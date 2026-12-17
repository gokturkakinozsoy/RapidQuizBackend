# Rapid Quiz — Proje Dökümanı

Bu döküman, **OpenCode** ile geliştirilecek **Rapid Quiz** uygulamasının ürün gereksinimlerini, teknik mimarisini, veritabanı şemasını, API kontratını, arayüz tasarım ilkelerini ve **DigitalOcean** deployment stratejisini tanımlar. Hem web (Vue.js) hem de ileride geliştirilecek mobil uygulama için tek bir merkezden hizmet verecek şekilde **API-first** (RESTful) yaklaşımla planlanmıştır.

## 1. Proje Özeti

**Rapid Quiz**, kullanıcıların 5 farklı kategoride bilgilerini zamana karşı yarıştırdığı hızlı tempolu bir quiz uygulamasıdır.

* **Soru Sayısı:** Her kategoride 20 soru (toplam 100 soru)

* **Süre Kuralı:** Her soru için yalnızca **5 saniye**

* **Kayıt/Giriş:** Yok (tamamen anonim, hızlı erişim)

* **Skor Tablosu:** Quiz sonunda isim girilir ve **Top 10** sıralaması gösterilir

* **Hedef Kitle:** Genç kullanıcılar, öğrenciler ve teknoloji meraklıları

## 2. Kategoriler

| \# | Kategori Adı | Slug | Kısa Açıklama | 
| ----- | ----- | ----- | ----- | 
| 1 | **Yazılım** | `yazilim` | Programlama dilleri, algoritmalar, web ve geliştirme süreçleri | 
| 2 | **Yapay Zeka** | `yapay-zeka` | Makine öğrenmesi, derin öğrenme, LLM ve güncel YZ kavramları | 
| 3 | **Bilgisayar Mühendisliği** | `bilgisayar-muhendisligi` | Veri yapıları, işletim sistemleri, ağlar, donanım ve mimari | 
| 4 | **Ülkeler** | `ulkeler` | Başkentler, bayraklar, coğrafya ve genel kültür | 
| 5 | **Fizik** | `fizik` | Mekanik, elektrik, optik, termodinamik ve modern fizik | 

## 3. Uygulama Akışı ve İş Kuralları

### 3.1. Ekran Akışı

1. **Ana Sayfa (Kategori Seçimi):**

   * 5 kategori canlı kartlar halinde listelenir.

   * Her kartta kategori ikonu, adı, soru sayısı (`20 Soru`), süre bilgisi (`5 sn / soru`) ve isteğe bağlı "Top 10'u Gör" butonu bulunur.

2. **Hazırlık / Geri Sayım Ekranı (Opsiyonel):**

   * Kategori seçildiğinde `3 - 2 - 1 - Başla!` şeklinde kısa bir geçiş gösterilerek kullanıcının 5 saniyelik tempoya odaklanması sağlanır.

3. **Soru Ekranı (Tek Soru / Tek Ekran):**

   * Kullanıcı aynı anda **yalnızca 1 soru** görür.

   * Bir soruyu cevaplamadan veya 5 saniyelik süre dolmadan bir sonraki soruya geçilemez ve önceki soruya geri dönülemez.

   * Ekranın üst kısmında soru ilerleme çubuğu (`1 / 20`, `2 / 20`...) ve canlı azalan **5 saniyelik geri sayım barı** yer alır.

   * Seçeneklerden biri tıklandığında (veya 5 saniye dolduğunda) kısa bir görsel geri bildirim (ör. doğru: yeşil, yanlış/süre doldu: kırmızı, \~0.4–0.6 sn) verilir ve otomatik olarak sonraki soruya geçilir.

4. **Sonuç ve İsim Giriş Ekranı:**

   * 20 soru tamamlandığında doğru, yanlış, boş (süre dolan) sayısı ve **toplam puan** gösterilir.

   * Kullanıcıdan tek bir metin alanında **takma ad / isim** girmesi istenir (kayıt/şifre yok).

   * "Skoru Kaydet" butonuna basıldığında puan veritabanına kaydedilir.

5. **Skor Tablosu (Top 10):**

   * Seçilen kategoriye göre (ve istenirse "Genel Top 10" sekmesiyle) en yüksek 10 skor listelenir.

   * Liste: Sıra, İsim, Puan, Doğru Sayısı ve Tarih bilgilerini içerir.

   * "Tekrar Oyna" ve "Kategori Değiştir" aksiyonları bulunur.

### 3.2. Puanlama Sistemi

Her soru **5 saniye** içinde cevaplanacağı için puanlama şu şekilde yapılabilir:

* **Temel Doğru Puanı:** `+100` puan (her doğru cevap için)

* **Hız Bonusu (Önerilen):** Kalan süreye göre ek puan. Örneğin: `kalan_milisaniye / 5000 * 50` (maksimum `+50` bonus; yani bir sorudan en fazla 150 puan).

  * *Daha sade bir sistem istenirse doğrudan `Doğru Sayısı × 5 = 100 üzerinden puan` da kullanılabilir.*

* **Yanlış / Süre Dolumu:** `0` puan (negatif puan uygulanmaz).

## 4. Sistem Mimarisi ve Repo Yapısı

Backend ve frontend **iki ayrı Git repository** olarak yönetilecektir. İleride geliştirilecek mobil uygulama da (ör. Flutter / React Native) aynı backend API'sine bağlanacaktır.

```
rapid-quiz-backend/       # Python + Django + DRF + PostgreSQL (Dockerized)
rapid-quiz-frontend/      # Vue 3 + Vite + Pinia + Vue Router (Static Site)
```

### 4.1. Mobil Uyumluluk Prensipleri (Backend)

* **Saf JSON API:** Tüm endpoint'ler yalnızca JSON döndürür; Django template/HTML render edilmez.

* **Session Bağımsızlığı:** Web cookie/session yerine her oyun oturumu benzersiz bir `session_id` (UUID) ile takip edilir. Böylece web ve mobil istemciler birebir aynı akışı kullanır.

* **API Versiyonlama:** Tüm endpoint'ler `/api/v1/` ön ekiyle başlar. İleride mobil uygulama için kırıcı bir değişiklik gerekirse `/api/v2/` açılabilir.

* **CORS Yapılandırması:** `django-cors-headers` ile web frontend domain/portlarına izin verilir.

* **Doğru Cevabın Gizlenmesi:** Soru listesi döndürülürken doğru seçenek bilgisi (`correct_option`) istemciye gönderilmez; doğrulama ve puan hesabı **sunucu tarafında** yapılır.

## 5. Teknoloji Yığını

| Katman | Teknoloji / Kütüphane | Kullanım Amacı | 
| ----- | ----- | ----- | 
| **Backend** | Python 3.12+, Django 5.x | Çekirdek web çatısı ve ORM | 
| **API** | Django REST Framework (DRF) | RESTful API uç noktaları ve serializer'lar | 
| **API Dokümantasyon** | `drf-spectacular` (Swagger/OpenAPI) | Mobil ve frontend geliştirme için otomatik API şeması | 
| **Production Sunucu** | Gunicorn + WhiteNoise | WSGI uygulama sunucusu ve admin/static dosya servisi | 
| **Container** | Docker & Docker Compose | Backend paketleme ve DigitalOcean App Platform deployu | 
| **CORS & Env** | `django-cors-headers`, `python-dotenv`, `dj-database-url` | Çapraz kaynak izinleri, ortam değişkenleri ve DB bağlantısı | 
| **Veritabanı** | PostgreSQL 15+ (`psycopg`) | İlişkisel veri saklama (DigitalOcean Managed PostgreSQL) | 
| **Frontend** | Vue 3 (Composition API) + Vite | Hızlı SPA geliştirme ve statik derleme | 
| **State & Routing** | Pinia, Vue Router | Oyun durumu, zamanlayıcı ve ekran geçişleri | 
| **HTTP İstemcisi** | Axios (veya native Fetch) | Backend API iletişimi | 
| **Stil** | Tailwind CSS | Modern, canlı ve responsive arayüz | 

## 6. Klasör Yapıları

### 6.1. Backend (`rapid-quiz-backend/`)

```
rapid-quiz-backend/
├── config/
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── quiz/
│   ├── models.py             # Category, Question, QuizSession, Scoreboard
│   ├── serializers.py        # DRF serializers
│   ├── views.py              # API endpoints
│   ├── urls.py               # /api/v1/...
│   ├── admin.py              # Django Admin üzerinden soru yönetimi
│   └── management/commands/
│       └── seed_questions.py # 5 kategori x 20 soru yükleme komutu
├── Dockerfile                # Production Docker imajı
├── docker-compose.yml        # Lokal geliştirme (Django + PostgreSQL)
├── entrypoint.sh             # Migrate, collectstatic ve Gunicorn başlatma betiği
├── .dockerignore
├── .env.example
├── requirements.txt
└── manage.py
```

### 6.2. Frontend (`rapid-quiz-frontend/`)

```
rapid-quiz-frontend/
├── src/
│   ├── api/
│   │   └── quizApi.js        # Backend API çağrıları
│   ├── stores/
│   │   └── quizStore.js      # Aktif oturum, soru indeksi, skor, timer state
│   ├── router/
│   │   └── index.js          # /, /quiz/:slug, /result, /scoreboard
│   ├── views/
│   │   ├── HomeView.vue      # Kategori seçim ekranı
│   │   ├── QuizView.vue      # Tek soru + 5 saniye geri sayım ekranı
│   │   ├── ResultView.vue    # Puan özeti ve isim girişi
│   │   └── ScoreboardView.vue# Top 10 liderlik tablosu
│   ├── components/
│   │   ├── CategoryCard.vue
│   │   ├── TimerBar.vue
│   │   ├── OptionButton.vue
│   │   └── ScoreTable.vue
│   ├── App.vue
│   └── main.js
├── .env.example              # VITE_API_BASE_URL=https://api.example.com/api/v1
└── package.json
```

## 7. Veritabanı Şeması (PostgreSQL)

### `categories`

* `id` (BIGSERIAL, PK)

* `name` (VARCHAR(100), UNIQUE, NOT NULL) — Örn: `"Yapay Zeka"`

* `slug` (VARCHAR(100), UNIQUE, NOT NULL) — Örn: `"yapay-zeka"`

* `description` (TEXT)

* `color_hex` (VARCHAR(7)) — Kategori kartı vurgu rengi

* `icon` (VARCHAR(50)) — İkon adı/kodu

* `is_active` (BOOLEAN, DEFAULT true)

### `questions`

* `id` (BIGSERIAL, PK)

* `category_id` (FK -> `categories.id`, ON DELETE CASCADE)

* `text` (TEXT, NOT NULL) — Soru metni

* `option_a` (VARCHAR(255), NOT NULL)

* `option_b` (VARCHAR(255), NOT NULL)

* `option_c` (VARCHAR(255), NOT NULL)

* `option_d` (VARCHAR(255), NOT NULL)

* `correct_option` (CHAR(1), NOT NULL) — `'A' | 'B' | 'C' | 'D'`

* `created_at` (TIMESTAMP)

### `quiz_sessions` *(Sunucu taraflı puan ve sıra doğrulaması için)*

* `id` (UUID, PK)

* `category_id` (FK -> `categories.id`)

* `question_ids` (JSONB, NOT NULL) — Oturumdaki 20 sorunun sıralı ID listesi

* `current_index` (INTEGER, DEFAULT 0)

* `correct_count` (INTEGER, DEFAULT 0)

* `wrong_count` (INTEGER, DEFAULT 0)

* `timeout_count` (INTEGER, DEFAULT 0)

* `total_score` (INTEGER, DEFAULT 0)

* `question_started_at` (TIMESTAMP) — Aktif sorunun başladığı an

* `is_completed` (BOOLEAN, DEFAULT false)

* `created_at` (TIMESTAMP)

* `completed_at` (TIMESTAMP, NULL)

### `scoreboard`

* `id` (BIGSERIAL, PK)

* `session_id` (UUID, UNIQUE, FK -> `quiz_sessions.id`)

* `category_id` (FK -> `categories.id`)

* `player_name` (VARCHAR(40), NOT NULL)

* `score` (INTEGER, NOT NULL)

* `correct_count` (INTEGER, NOT NULL)

* `created_at` (TIMESTAMP)

**Önerilen İndeks:** `scoreboard(category_id, score DESC, created_at ASC)` — Top 10 sorgusunun hızlı çalışması için.

## 8. REST API Tasarımı (`/api/v1/`)

### 8.1. Kategorileri Listele

`GET /api/v1/categories/`

```json
[
  {
    "id": 1,
    "name": "Yazılım",
    "slug": "yazilim",
    "description": "Programlama dilleri, algoritmalar ve web geliştirme",
    "color_hex": "#3B82F6",
    "question_count": 20
  }
]
```

### 8.2. Yeni Quiz Başlat

`POST /api/v1/sessions/start/`

* **Request:**

```json
{ "category_slug": "yazilim" }
```

* **Response:**

```json
{
  "session_id": "9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d",
  "category": "Yazılım",
  "total_questions": 20,
  "time_limit_seconds": 5,
  "current_index": 1,
  "question": {
    "id": 14,
    "text": "HTTP 404 durum kodu neyi ifade eder?",
    "options": {
      "A": "Sunucu hatası",
      "B": "Yetkisiz erişim",
      "C": "Kaynak bulunamadı",
      "D": "Yönlendirme"
    }
  }
}
```

### 8.3. Cevap Gönder (ve Sonraki Soruyu Al)

`POST /api/v1/sessions/{session_id}/answer/`

* **Request:**

```json
{
  "question_id": 14,
  "selected_option": "C"
}
```

*(Süre dolduğunda `selected_option: null` gönderilir.)*

* **Response (Quiz devam ediyorsa):**

```json
{
  "is_correct": true,
  "correct_option": "C",
  "timed_out": false,
  "earned_points": 135,
  "total_score": 135,
  "is_completed": false,
  "current_index": 2,
  "next_question": {
    "id": 7,
    "text": "...",
    "options": { "A": "...", "B": "...", "C": "...", "D": "..." }
  }
}
```

* **Response (20. soru bittiyse):**

```json
{
  "is_correct": true,
  "correct_option": "A",
  "is_completed": true,
  "summary": {
    "total_score": 2140,
    "correct_count": 16,
    "wrong_count": 3,
    "timeout_count": 1
  }
}
```

### 8.4. Skoru Kaydet

`POST /api/v1/sessions/{session_id}/submit-score/`

* **Request:**

```json
{ "player_name": "Akın" }
```

* **Response:**

```json
{
  "rank": 3,
  "score": 2140,
  "player_name": "Akın"
}
```

### 8.5. Skor Tablosu (Top 10)

`GET /api/v1/scoreboard/?category=yazilim` *(category parametresi boş bırakılırsa genel Top 10 döner)*

```json
[
  {
    "rank": 1,
    "player_name": "Elif",
    "category": "Yazılım",
    "score": 2580,
    "correct_count": 19,
    "created_at": "2026-12-17T14:20:00Z"
  }
]
```

## 9. UI/UX ve Tasarım Sistemi

Gençlere yönelik, enerjik, modern ve **koyu olmayan** canlı bir tema kullanılacaktır.

* **Arka Plan:** Ferah, çok açık nötr tonlar (`#F8FAFC` / `#FFFFFF` kart yüzeyleri) ve yumuşak pastel arka plan geçişleri.

* **Ana Vurgu Renkleri (Kategori Bazlı):**

  * **Yazılım:** Canlı Elektrik Mavisi (`#3B82F6`)

  * **Yapay Zeka:** Canlı Mor / İndigo (`#8B5CF6`)

  * **Bilgisayar Mühendisliği:** Turkuaz / Cyan (`#06B6D4`)

  * **Ülkeler:** Enerjik Zümrüt Yeşili (`#10B981`)

  * **Fizik:** Canlı Turuncu (`#F97316`)

* **Geri Bildirim Renkleri:** Doğru `#22C55E`, Yanlış `#EF4444`, Süre Kritik (son 2 saniye) `#F59E0B` → `#EF4444`.

* **Tipografi:** Modern sans-serif (ör. `Plus Jakarta Sans` veya `Inter`), büyük ve net soru başlıkları, yüksek kontrastlı okunabilir seçenek butonları.

* **Mikro Etkileşimler:**

  * 5 saniyelik zamanlayıcı barı son 2 saniyede hafif nabız (pulse) animasyonu yapar.

  * Cevap verildiğinde seçilen buton ve doğru şık anında renk değiştirir.

  * Mobil ekranlarda tek elle kolay dokunma için seçenek butonları en az `52px` yüksekliğinde tasarlanır.

## 10. Güvenlik ve Süre Doğrulaması

* **Ağ Gecikmesi Toleransı:** Sunucu `question_started_at` ile cevabın geliş zamanı arasını kontrol ederken ağ gecikmesi için küçük bir tolerans (ör. `+0.8 saniye`, toplam `5.8 sn`) tanır. Bu süreden sonra gelen cevaplar `timed_out: true` sayılır.

* **İsim Doğrulaması (XSS & Uzunluk):** `player_name` alanı boş olamaz, 2–30 karakter arasında olmalıdır ve frontend'de HTML escape edilerek gösterilir.

* **Tekil Kayıt:** Bir `session_id` yalnızca bir kez `scoreboard` tablosuna yazılabilir (`OneToOne / UNIQUE` kısıtı).

* **Rate Limiting:** DRF `AnonRateThrottle` ile anonim isteklerin kötüye kullanımı (spam skor ekleme) sınırlandırılır.

## 11. Deployment ve DevOps (DigitalOcean)

Uygulama **DigitalOcean** üzerinde iki ayrı servis olarak yayınlanacaktır.

### 11.1. Backend Deployment — DigitalOcean App Platform (Docker)

Backend repo'su doğrudan **Dockerfile** kullanılarak DigitalOcean App Platform'da bir **Web Service (App)** olarak çalıştırılacaktır. Veritabanı için aynı bölgede (region) bir **Managed PostgreSQL** veritabanı bağlanacaktır.

* **HTTP Port:** `8000` (veya DigitalOcean'ın sağladığı `$PORT` değişkeni)
* **Health Check Endpoint:** `GET /api/v1/health/` -> `{"status": "ok"}` (App Platform sağlık kontrolü için)
* **Statik Dosyalar (Django Admin & Swagger):** `WhiteNoise` ile doğrudan Gunicorn üzerinden sunulur.

**Örnek `Dockerfile` (`rapid-quiz-backend/Dockerfile`):**
```dockerfile
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# psycopg ve derleme bağımlılıkları
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev gcc && \
    rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN chmod +x /app/entrypoint.sh

EXPOSE 8000

ENTRYPOINT ["/app/entrypoint.sh"]
```

**Örnek `entrypoint.sh` (`rapid-quiz-backend/entrypoint.sh`):**
```sh
#!/bin/sh
set -e

python manage.py migrate --noinput
python manage.py collectstatic --noinput

# DigitalOcean App Platform PORT ortam değişkenini destekle
PORT="${PORT:-8000}"

exec gunicorn config.wsgi:application \
    --bind "0.0.0.0:${PORT}" \
    --workers 3 \
    --timeout 60 \
    --access-logfile - \
    --error-logfile -
```

**Backend Ortam Değişkenleri (DigitalOcean App Settings):**
* `DJANGO_SECRET_KEY`: Güvenli rastgele anahtar
* `DJANGO_DEBUG`: `False`
* `DJANGO_ALLOWED_HOSTS`: Backend App domain'i (ör. `rapid-quiz-api.ondigitalocean.app`)
* `DATABASE_URL`: DigitalOcean Managed PostgreSQL bağlantı URL'si (`dj-database-url` ile okunur)
* `CORS_ALLOWED_ORIGINS`: Frontend Static Site URL'si (ör. `https://rapid-quiz.ondigitalocean.app`)
* `PORT`: `8000`

### 11.2. Frontend Deployment — DigitalOcean Static Site

Frontend repo'su DigitalOcean App Platform'da bir **Static Site** bileşeni olarak yayınlanacaktır.

* **Build Command:** `npm run build`
* **Output Directory:** `dist`
* **SPA Routing (Catch-all):** Vue Router (`createWebHistory`) kullanıldığı için sayfa yenilemelerinde 404 hatası almamak adına App Platform'da **Catchall Document** değeri `index.html` olarak ayarlanmalıdır.
* **Environment Variables (Build-time):**
  * `VITE_API_BASE_URL`: Backend App canlı URL'si (ör. `https://rapid-quiz-api.ondigitalocean.app/api/v1`)

### 11.3. Lokal Geliştirme (`docker-compose.yml`)

Backend tarafında geliştirme ortamını tek komutla ayağa kaldırmak için `docker-compose.yml` dosyası kullanılır (`db` servisi `postgres:15-alpine` ve `web` servisi Django).

## 12. Geliştirme Yol Haritası

1. **Aşama 1 — Backend Kurulumu (`rapid-quiz-backend`):**

   * Django + DRF + PostgreSQL kurulumu, `Dockerfile`, `entrypoint.sh`, `docker-compose.yml` ve `.env` yapılandırması.

   * Modellerin oluşturulması, migration ve Django Admin kaydı.

   * `seed_questions` komutu ile 5 kategoriye 20'şer soru eklenmesi.

2. **Aşama 2 — API Geliştirme ve Test:**

   * Yukarıdaki 5 endpoint'in ve `/api/v1/health/` kontrol ucunun yazılması, OpenAPI (`/api/docs/`) kontrolü ve süre/skor hesaplama testleri.

3. **Aşama 3 — Frontend Kurulumu (`rapid-quiz-frontend`):**

   * Vue 3 + Vite + Tailwind CSS + Pinia kurulumu.

   * Ana sayfa, tek soru/5 saniye zamanlayıcılı quiz ekranı, sonuç ekranı ve Top 10 tablosunun kodlanması.

4. **Aşama 4 — DigitalOcean Deployment ve Entegrasyon:**

   * Backend'in Managed PostgreSQL ile DigitalOcean App Platform'da Docker olarak yayınlanması.

   * Frontend'in `VITE_API_BASE_URL` ile DigitalOcean Static Site olarak yayınlanması ve CORS / SPA routing testleri.

5. **Aşama 5 — Mobil Uygulama (Sonraki Faz):**

   * Mevcut `/api/v1/` endpoint'lerini tüketecek mobil uygulamanın geliştirilmesi.

## 13. OpenCode ile Başlangıç Notu

Bu dökümanı projede `PROJECT.md` olarak kaydedip her iki repo'yu geliştirirken referans verebilirsin:

* Backend repo'sunda: *"PROJECT.md dökümanındaki 5, 6.1, 7, 8, 10 ve 11.1 bölümlere göre Django + DRF + PostgreSQL + Docker projesini kur."*

* Frontend repo'sunda: *"PROJECT.md dökümanındaki 3, 5, 6.2, 8, 9 ve 11.2 bölümlere göre Vue 3 + Vite + Pinia + Tailwind CSS arayüzünü oluştur."*