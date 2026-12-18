# Supplier Document Expiry

Tedarikçi belgelerinin merkezi kaydı ve geçerlilik takibi (Odoo 20).
Belge türü başına sarı/turuncu uyarı günü tanımlanır; günlük cron
durumu (yeşil/sarı/turuncu/kırmızı) günceller ve seviye değişiminde
sorumlulara aktivite üretir.

Her belgede birden fazla sorumlu tutulabilir; sorumlu girilmezse
uyarılar Yönetici grubuna düşer.

Üç yetki seviyesi: Okuma (dosya indiremez), Kullanıcı, Yönetici.

Bağımlılık: `purchase`, `mail`
