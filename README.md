# Dentessa Dental Klinik web sitesi

Girne'deki Dentessa Dental Klinik için hazırlanan, yalnız Türkçe, statik ve SEO uyumlu site. Tasarım ve geliştirme: [App Skies](https://appskies.com/) (Dentessa ile iş birliği).

- Hedef alan adı: `dentessaclinic.com` (canonical, sitemap ve OG adresleri buna göre)
- Barındırma: GitHub Pages, derleme adımı yok (HTML/CSS/JS)
- Fontlar yerelde (`assets/fonts`), Google Fonts'a istek gitmez
- Harita yalnız "Haritayı göster" ile yüklenir (çerezsiz açılış)

## Yerelde çalıştırma

```sh
python3 -m http.server 8742
```

## Kontroller

```sh
python3 -I tests/check_site.py
```

Her sayfada tek H1, benzersiz title ve description, canonical, OG etiketleri, geçerli JSON-LD, kırık iç bağlantı olmaması, görsellerde alt/width/height, NAP (telefon), App Skies kredisi ve sitemap ile birebir eşleşme kontrol edilir. Sağlık tanıtımı kuralları gereği "en iyi", "garanti", indirim, kampanya, fiyat ve marka adı (ör. Invisalign) içeren metin test tarafından reddedilir.

## İçerik kaynağı

Adres, telefon, çalışma saatleri ve hekim adları kliniğin Instagram hesabından (@dentessaclinic) ve Google Haritalar kaydından alındı (2026-12-21). Görseller Instagram önizlemeleridir (640 px); klinikten yüksek çözünürlüklü fotoğraf ve vektör logo alındığında değiştirilmelidir. Tıbbi metinler yayından önce kliniğin hekimlerince onaylanmalıdır.
