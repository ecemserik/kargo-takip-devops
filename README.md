# Kargo Gönderi Takip Sistemi

Kargo gönderilerinin oluşturulduğu, takip numarasıyla sorgulandığı ve durumlarının adım adım güncellendiği küçük ölçekli bir REST API uygulaması.

Bu proje, **YZM6443 Modern Yazılım Mühendisliği: Bulut ve DevOps** dersi dönem projesidir. Projenin asıl amacı, küçük bir uygulamanın yazılım yaşam döngüsünü Agile, DevOps ve Cloud yaklaşımlarıyla uçtan uca yönetmektir. Bu kapsamda Git, otomatik test, CI/CD, Docker, bulut dağıtımı ve izleme uygulanmaktadır.

| | |
|---|---|
| **Öğrenci** | Ece Melisa Şerik |
| **Ders** | YZM6443 – 2026-2027 Güz |
| **Sektör** | Lojistik |

## Temel Fonksiyonlar

| # | Fonksiyon | Endpoint |
|---|---|---|
| F1 | Gönderi oluşturma ve takip numarası üretimi | `POST /shipments` |
| F2 | Takip numarasıyla sorgulama ve hareket geçmişi | `GET /shipments/{takip_no}` |
| F3 | Durum güncelleme (kurallı geçişlerle) | `PATCH /shipments/{takip_no}/status` |
| F4 | Gönderi listeleme ve duruma göre filtreleme | `GET /shipments?status=...` |
| – | Sağlık kontrolü (izleme için) | `GET /health` |

## Fonksiyonel Gereksinimler

- **FR-1:** Sistem gönderici, alıcı, çıkış şehri ve varış şehri bilgileriyle yeni bir gönderi oluşturabilmelidir.
- **FR-2:** Her gönderiye UPU S10 standardına uygun, 13 karakterlik, kontrol haneli bir takip numarası atanmalıdır (örnek: `KG473124829TR`).
- **FR-3:** Yeni gönderinin ilk durumu otomatik olarak *Kabul edildi* olmalı ve hareket geçmişine kaydedilmelidir.
- **FR-4:** Takip numarasıyla sorgulandığında gönderinin güncel durumu ve tüm hareket geçmişi (zaman ve konum) dönmelidir.
- **FR-5:** Kontrol hanesi hatalı bir takip numarası veritabanına sorgu yapılmadan reddedilmelidir (`422`). Sistemde olmayan bir numara için `404` dönmelidir.
- **FR-6:** Gönderi durumu yalnızca izin verilen geçişlerle güncellenebilmelidir. Geçersiz bir geçiş `409` hatasıyla reddedilmelidir.
- **FR-7:** Her durum değişikliği, zaman ve konum bilgisiyle hareket geçmişine yeni bir kayıt olarak eklenmelidir. Önceki kayıtların üzerine yazılmamalıdır.
- **FR-8:** Gönderiler listelenebilmeli ve duruma göre filtrelenebilmelidir.
- **FR-9:** Sistem, uygulamanın ve veritabanının çalışıp çalışmadığını gösteren bir sağlık kontrolü endpoint'i sunmalıdır.

### Gönderi Durum Akışı

```
Kabul edildi → Transfer merkezinde → Dağıtıma çıktı → Teslim edildi
                                          ↓
                                   Teslim edilemedi → Dağıtıma çıktı (tekrar)
                                          ↓
                                       İade edildi
```

Ayrıntılı geçiş kuralları için: [docs/architecture.md](docs/architecture.md)

### Kapsam Dışı

Ders yönergesine uygun olarak aşağıdakiler kapsam dışıdır:

- Kullanıcı girişi ve yetkilendirme
- Ödeme ve ücret hesaplama
- Gelişmiş web arayüzü (API, FastAPI'nin otomatik Swagger arayüzü üzerinden kullanılır)
- Gerçek kargo firması entegrasyonu

## Kullanılan Teknolojiler

| Alan | Teknoloji |
|---|---|
| Uygulama | Python 3.12, FastAPI |
| Veritabanı | SQLite |
| Test | pytest |
| Kod kalitesi | Ruff |
| CI/CD | GitHub Actions |
| Konteyner | Docker |
| Bulut (PaaS) | Render |
| Proje yönetimi | GitHub Projects (Kanban) |

## Proje Yapısı

```
kargo-takip-devops/
├── src/                  # Uygulama kaynak kodları
├── tests/                # Otomatik testler
├── scripts/              # Canlı fonksiyonel test
├── docs/                 # Mimari doküman
│   └── architecture.md
├── .github/workflows/    # GitHub Actions CI/CD
├── Dockerfile            # Container imajı (python:3.12-slim, non-root)
├── requirements.txt      # Python bağımlılıkları
├── .env.example          # Ortam değişkenleri örneği
├── SECURITY.md           # Güvenlik önlemleri
├── .gitignore
└── README.md
```

## Kurulum ve Çalıştırma

### Yerel (Python)

```bash
git clone https://github.com/ecemserik/kargo-takip-devops.git
cd kargo-takip-devops
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --app-dir src --reload
# http://127.0.0.1:8000/docs
```

### Testler

```bash
ruff check .
pytest -v --cov=app
```

### Docker

```bash
docker build -t kargo-takip:1.0 .
docker run -d --name kargo -p 8000:8000 kargo-takip:1.0
docker ps   # STATUS: (healthy)
```

### Bulut (Render)

Uygulama Render üzerinde Docker runtime ile, Frankfurt bölgesinde ücretsiz planda çalışır. Render `PORT` ortam değişkenini kendisi verir; Dockerfile bunu okur. Deploy'u Render kendi başına değil, aşağıdaki CI/CD hattı tetikler.

> Not: Ücretsiz planda servis 15 dakika boşta kalınca uyur; UptimeRobot yoklaması bunu büyük ölçüde önler (bkz. İzleme).

Canlı adres: **https://kargo-takip-devops.onrender.com** · API dokümantasyonu: https://kargo-takip-devops.onrender.com/docs

## Fonksiyonel Test (canlı ortam)

Birim ve API testleri (`pytest`, 71 test) uygulamayı içeriden dener. Buna ek olarak [`scripts/canli_fonksiyonel_test.py`](scripts/canli_fonksiyonel_test.py) çalışan sistemi **dışarıdan, gerçek bir kullanıcı gibi** HTTPS üzerinden dener: gönderi oluşturur (F1), sorgular (F2), durumunu teslim edilene kadar adım adım ilerletir ve geçersiz geçişlerin reddedildiğini kontrol eder (F3), listeleme ve filtreyi doğrular (F4), ardından hata senaryolarını (422, 404, 409) dener. Yalnızca Python standart kütüphanesini kullanır.

```bash
python3 scripts/canli_fonksiyonel_test.py                                   # canlı Render adresi
python3 scripts/canli_fonksiyonel_test.py --url http://127.0.0.1:8000       # yerel / Docker
python3 scripts/canli_fonksiyonel_test.py --rapor fonksiyonel-test-raporu.md # Markdown rapor
```

Her istek `X-Request-ID: fonk-NN` başlığıyla gönderilir; aynı istekler Render loglarında aranarak bulunabilir. Script her deploy'dan sonra CD hattında otomatik çalışır.

## CI/CD Hattı

Tek bir GitHub Actions iş akışı ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) üç aşamadan oluşur:

```mermaid
flowchart LR
    A[Push / PR] --> B[test<br/>Ruff + pip-audit + pytest]
    B --> C[docker<br/>build + Trivy + healthy + duman testi]
    C -->|yalnızca main| D[deploy<br/>Render deploy hook]
    D --> E[doğrulama<br/>/health commit = GITHUB_SHA]
    E --> F[canlı fonksiyonel test<br/>17 senaryo]
```

| Aşama | Ne zaman | Ne yapar |
|---|---|---|
| `test` | Her push ve PR | Ruff lint, `pip-audit` bağımlılık taraması, 71 test, kapsam raporu, JUnit çıktısı |
| `docker` | `test` geçerse | İmajı build eder, Trivy ile imaj + Dockerfile/gizli bilgi taraması yapar, container `healthy` olana kadar bekler, duman testlerini çalıştırır |
| `deploy` | Yalnızca `main`'e merge, önceki iki aşama geçerse | Render deploy hook'unu **o commit'e sabitlenmiş** şekilde (`ref=<sha>`) tetikler, ardından canlı `/health` cevabındaki `commit` alanı beklenen commit'e eşit ve `durum` `ok` olana kadar bekler (en çok 10 dk) |
| `deploy` → fonksiyonel test | Deploy doğrulandıktan sonra | `scripts/canli_fonksiyonel_test.py` canlı adrese karşı 17 senaryo çalıştırır (F1–F4 uçtan uca + 404/409/422 hata durumları); rapor iş özetine ve artifact olarak eklenir |

- Render'ın kendi **Auto-Deploy** özelliği kapalıdır; testleri geçmeyen kod canlıya çıkamaz.
- Deploy hook adresi gizli bilgidir; depoda değil, GitHub **Secrets** altında (`RENDER_DEPLOY_HOOK_URL`) tutulur.
- `production` GitHub Environment'ı kullanılır; her deploy deponun *Deployments* bölümünde görünür. Aynı anda iki deploy çalışmaz (`concurrency`).
- Canlı sürümün hangi commit'ten geldiği `GET /health` cevabındaki `commit` alanında görünür (Render'ın `RENDER_GIT_COMMIT` değişkeni).

## Sağlık Kontrolü ve Loglama

`GET /health` uygulamanın ve veritabanının durumunu döner. Docker `HEALTHCHECK`, CI duman testi, Render health check ve harici izleme bu adresi kullanır.

```json
{"durum":"ok","veritabani":"ok","surum":"1.0.0","ortam":"production","commit":"cbe209c","calisma_suresi_sn":312.4,"zaman":"2026-12-20T15:54:49+00:00"}
```

- Veritabanına erişilemezse **503** döner ("süreç ayakta ama iş görmüyor" durumu da yakalanır).
- Gövdesiz yoklama yapan araçlar için `HEAD /health` desteklenir.

Her istek tek satırda, UTC zaman damgasıyla loglanır; her cevapta `X-Request-ID` başlığı bulunur (istemci gönderirse aynısı kullanılır):

```
2026-12-20T15:54:49Z INFO [kargo.istek] id=5c70ce84dc6f yontem=GET yol=/shipments/KG100000175TR durum=200 sure_ms=6.6
2026-12-20T15:54:49Z WARNING [kargo.istek] id=5ad693ade6d5 yontem=GET yol=/shipments/KG100000176TR durum=422 sure_ms=2.4
```

Log seviyesi duruma göre seçilir: 2xx/3xx → `INFO`, 4xx → `WARNING`, 5xx ve beklenmeyen hatalar → `ERROR`. Sık yoklanan `/health` istekleri gürültü yapmasın diye `DEBUG` seviyesinde yazılır. Uvicorn'un kendi erişim logu kapatılmıştır (`--no-access-log`), böylece her istek tek ve yapılandırılmış bir satırla görünür.

## İzleme

Uygulama birden fazla katmanda izlenir (ayrıntı: [docs/architecture.md](docs/architecture.md#7-dağıtım-ve-izleme-mimarisi)):

- **UptimeRobot:** `/health` adresini dışarıdan 5 dakikada bir kontrol eder; 2xx/3xx dışında bir cevapta (ör. veritabanı erişilemezken dönen `503`) e-posta ile uyarır. Herkese açık durum sayfası: **https://stats.uptimerobot.com/frMnHTgDhJ**
- **Render health check:** Render, container'ın `/health` adresini sürekli yoklar; sağlıksız sürümü trafiğe almaz.
- **Render Logs ve Metrics:** İstek logları (`kargo.istek`) Render panelinde aranabilir; CPU, bellek ve istek grafikleri Metrics sekmesindedir.
- **CI/CD:** Duman testleri ve deploy sonrası `/health` doğrulaması (bkz. CI/CD Hattı).

> Ücretsiz planda Render 15 dakika istek almayınca servisi uyutur. UptimeRobot'un 5 dakikalık yoklaması servisi uyanık tutar; böylece ilk istekteki ~50 sn gecikme de ortadan kalkar.

## Güvenlik

Ayrıntılar: [SECURITY.md](SECURITY.md). Özet:

- **Bağımlılıklar:** sürümler sabitlenmiş; CI'da `pip-audit` ile açık taraması; Dependabot haftalık güncelleme PR'ları açar.
- **Container:** `python:3.12-slim`, root olmayan kullanıcı, CI'da **Trivy** imaj taraması (yaması olan HIGH/CRITICAL açık varsa deploy yapılmaz) ve Dockerfile/gizli bilgi taraması.
- **CI/CD:** tüm GitHub Actions commit SHA'sına sabitlenmiş, iş akışı en az yetkiyle (`contents: read`) çalışır, deploy hook adresi GitHub Secrets'ta tutulur ve biçimi loglara yazılmadan doğrulanır.

## Ortam Değişkenleri

Yapılandırma koddan ayrıdır ve ortam değişkenleriyle verilir (12-Factor App). Aynı Docker imajı yerelde, CI'da ve Render'da yalnızca bu değerler değiştirilerek çalışır. Geçersiz bir değer verilirse uygulama açılışta hata verip durur. Örnek dosya: [`.env.example`](.env.example).

| Değişken | Varsayılan | Render (production) | Açıklama |
|---|---|---|---|
| `APP_ENV` | `development` | `production` | Çalışma ortamı (`development` / `test` / `production`); `GET /` cevabında görünür |
| `LOG_LEVEL` | `INFO` | `INFO` | Log seviyesi (`DEBUG` … `CRITICAL`) |
| `SEED_DATA` | `true` | `true` | Veritabanı boşsa örnek gönderiler yüklensin mi |
| `DB_PATH` | `kargo.db` (Docker: `/app/data/kargo.db`) | `/app/data/kargo.db` | SQLite dosya yolu |
| `PORT` | `8000` | Render tarafından verilir | Sunucu portu |

```bash
cp .env.example .env
uvicorn app.main:app --app-dir src --reload --env-file .env
docker run --env-file .env -p 8000:8000 kargo-takip:1.0
```

Gizli bilgiler (ör. deploy hook adresi) depoya yazılmaz: Render'da *Environment* sekmesinde, GitHub'da *Secrets* altında tutulur. `.env` dosyası `.gitignore` ve `.dockerignore` içindedir.

## DevOps Yol Haritası

| Hafta | Çalışma | Durum |
|---|---|---|
| 1 | Gereksinimler, mimari, Git deposu, README, Kanban | ✅ |
| 2 | Temel fonksiyonların ilk sürümü | ✅ |
| 3 | Feature branch, Pull Request, merge | ✅ |
| 4 | Otomatik testler (pytest), GitHub Actions CI | ✅ |
| 5 | Dockerfile, Docker image, container | ✅ |
| 6 | Render'a bulut dağıtımı | ✅ |
| 7 | CD, health check, loglama, izleme, güvenlik taraması | ✅ |
| 8 | Canlı fonksiyonel testler, dokümantasyon, final raporu ve demo videosu | ✅ |

## Sürüm Geçmişi

| Sürüm | İçerik |
|---|---|
| 0.5.0 | F1–F4 temel fonksiyonlar, 42 test, CI |
| 0.6.0 | Ortam değişkenleriyle yapılandırma (12-Factor) |
| 0.7.0 | `/health` uç noktası ve yapılandırılmış istek loglama |
| 0.8.0 | CD hattı: Render deploy hook + canlı sürüm doğrulaması |
| 0.8.1 | Güvenlik taramaları, `HEAD /` düzeltmesi, bağımlılık güncellemeleri |
| **1.0.0** | Canlı fonksiyonel testler, tamamlanan dokümantasyon, final teslimi |

## Bağlantılar

- **Kanban Panosu:** https://github.com/users/ecemserik/projects/1
- **Git Deposu:** https://github.com/ecemserik/kargo-takip-devops
- **Bulut Uygulaması:** https://kargo-takip-devops.onrender.com
- **API Dokümantasyonu (Swagger):** https://kargo-takip-devops.onrender.com/docs
- **Durum Sayfası (UptimeRobot):** https://stats.uptimerobot.com/frMnHTgDhJ
