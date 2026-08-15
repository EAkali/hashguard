# HashGuard

HashGuard, dosyaların bütünlüğünü doğrulamak için kullanılan bir Python CLI aracıdır. Bir dosyanın hash'ini hesaplar, iki dosyayı karşılaştırır, beklenen bir hash ile eşleşip eşleşmediğini kontrol eder ve bir klasördeki tüm dosyalar için "manifest" (checksum listesi) oluşturup daha sonra doğrulayabilir.

## Çözdüğü Problem

İnternetten indirilen bir dosyanın (ör. bir ISO imajı, bir kurulum paketi) indirme sırasında bozulup bozulmadığını ya da sunucudaki orijinal dosyayla aynı olup olmadığını doğrulamak, gerçek dünyada sıkça karşılaşılan bir ihtiyaçtır. Aynı şekilde bir klasördeki yüzlerce dosyanın zaman içinde değişip değişmediğini (ör. bir yedeğin bütünlüğünü) takip etmek de benzer bir problemdir. HashGuard, bu doğrulamayı hem tekil dosyalar hem de tüm klasörler için otomatikleştirir.

## Kurulum

```bash
python -m venv venv
# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate

pip install -r requirements.txt
```

Üretim kodu için harici bir bağımlılık yoktur; `requirements.txt` yalnızca testler için `pytest` içerir.

## Kullanım

### Tek dosya hash hesaplama

```bash
python -m hashguard dosya.zip
python -m hashguard dosya.zip --algorithm sha512
```

### Beklenen hash ile doğrulama

```bash
python -m hashguard dosya.zip --check 2c26b46b68ffc68ff99b453c1d30413413422d706483bfa0f98a5e886266e7ae
```

Çıktı `✅ Eşleşiyor` veya `❌ Eşleşmiyor` şeklindedir. Karşılaştırma büyük/küçük harfe duyarsızdır ve baştaki/sondaki boşlukları göz ardı eder.

### İki dosyayı karşılaştırma

```bash
python -m hashguard dosya1.zip --compare dosya2.zip
```

### Manifest oluşturma

```bash
python -m hashguard --generate-manifest ./klasor -o checksums.txt
```

Klasördeki tüm dosyalar (alt klasörler dahil) için `algoritma  göreli/dosya/yolu  hash` formatında bir manifest dosyası oluşturur.

### Manifest doğrulama

```bash
python -m hashguard --verify-manifest checksums.txt
```

Manifest'teki her dosya için `TAMAM`, `BOZUK` veya `BULUNAMADI` durumunu raporlar ve sonunda bir özet gösterir.

### Çıkış Kodları

Otomasyon/script senaryolarında kullanılabilmesi için:

- `0`: her şey eşleşiyor / başarılı
- `1`: eşleşmiyor / doğrulama başarısız
- `2`: dosya bulunamadı veya geçersiz argüman gibi bir hata

## Testleri Çalıştırma

```bash
pytest
```

## Teknik Not: Neden Chunk'lı Okuma?

Büyük dosyalar (ör. birkaç GB'lık bir video ya da disk imajı) tek seferde belleğe okunursa bellek tüketimi dosya boyutuyla orantılı büyür ve büyük dosyalarda bellek yetersizliğine yol açabilir. HashGuard bunun yerine dosyayı 64KB'lık bloklar (chunk) halinde okuyup her bloğu hash nesnesine kademeli olarak besler (`hasher.update(chunk)`). Bu sayede bellek kullanımı dosya boyutundan bağımsız, sabit kalır.
