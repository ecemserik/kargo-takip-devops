# Güvenlik

Bu belge, Kargo Gönderi Takip Sistemi'nde uygulanan güvenlik önlemlerini ve bir güvenlik açığının nasıl bildirileceğini açıklar.

## Güvenlik açığı bildirme

Bir güvenlik açığı fark ederseniz lütfen herkese açık issue açmayın. GitHub'daki **Security → Report a vulnerability** (özel bildirim) bölümünü kullanın.

## Uygulanan önlemler

### Kod ve bağımlılıklar

| Önlem | Nerede | Açıklama |
|---|---|---|
| Sabitlenmiş sürümler | `requirements*.txt` | Her build aynı bağımlılık sürümleriyle yapılır; tarama sonuçları tekrarlanabilir. |
| `pip-audit` | CI `test` aşaması | Python bağımlılıklarını bilinen açık veritabanlarına (PyPI / OSV) karşı tarar; açık varsa pipeline durur. |
| Dependabot | `.github/dependabot.yml` | pip, GitHub Actions ve Docker temel imajı için haftalık güncelleme PR'ları açar. |
| Girdi doğrulama | `schemas.py`, `routes.py` | Pydantic ile alan doğrulama; takip numarası kontrol hanesi veritabanına gitmeden önce doğrulanır (`422`). |
| SQL enjeksiyonu | `repository.py` | Tüm sorgular parametreli (`?`), kullanıcı girdisi SQL metnine eklenmez. |

### Container

| Önlem | Açıklama |
|---|---|
| Küçük temel imaj | `python:3.12-slim`; derleme araçları ve gereksiz paketler yok. |
| Root olmayan kullanıcı | Uygulama `appuser` (UID 1000) ile çalışır. |
| `.dockerignore` | `.git`, `.env`, testler ve dokümanlar imaja girmez. |
| Trivy imaj taraması | CI'da yaması mevcut HIGH/CRITICAL açık bulunursa pipeline durur, deploy yapılmaz. |
| Trivy yapılandırma taraması | Dockerfile hatalı yapılandırmaları ve depoya yanlışlıkla girmiş gizli bilgiler (anahtar, token) taranır. |

### CI/CD tedarik zinciri

| Önlem | Açıklama |
|---|---|
| Commit SHA ile sabitlenmiş Actions | Tüm `uses:` satırları etiket yerine 40 karakterlik commit SHA'sına sabitlenmiştir. Bir etiket sonradan başka bir koda taşınsa bile hat etkilenmez. (Mart 2026'da `aquasecurity/trivy-action` etiketlerinin ele geçirilmesi olayı bu riskin gerçek bir örneğidir; projede bu olaydan sonraki ve bu olaydan etkilenmeyen v0.36.0 sürümü kullanılır.) |
| En az yetki | İş akışı `permissions: contents: read` ile çalışır. |
| Gizli bilgiler | Render deploy hook adresi yalnızca GitHub Secrets'ta (`RENDER_DEPLOY_HOOK_URL`) tutulur; loglarda maskelenir. İş akışı secret'ın biçimini doğrular, ama değerini loglara yazmaz. |
| Korumalı deploy | Deploy yalnızca `main`'e merge sonrası, test + Docker + güvenlik taramaları geçtiğinde ve `production` environment üzerinden yapılır. |

### Çalışma ortamı

| Önlem | Açıklama |
|---|---|
| Yapılandırma ortam değişkenlerinde | Gizli veya ortama özel bilgi kodda tutulmaz; `.env` dosyası `.gitignore` ve `.dockerignore` içindedir. |
| HTTPS | Render tüm trafiği TLS ile sunar. |
| Secret rotasyonu | Deploy hook adresi açığa çıktığından şüphelenildiğinde Render'da yeniden üretilir ve GitHub Secret güncellenir (projede bir kez uygulandı). |

## Bilinen sınırlamalar

- API'de kimlik doğrulama yoktur; proje kapsamı gereği tüm uç noktalar herkese açıktır. Gerçek kullanımda durum güncelleme (`PATCH`) ve oluşturma (`POST`) uç noktaları yetkilendirme arkasına alınmalıdır.
- İstek hızı sınırlaması (rate limiting) uygulanmamıştır.
- Render ücretsiz planında veritabanı kalıcı değildir; her deploy'da örnek verilerle yeniden oluşturulur.
