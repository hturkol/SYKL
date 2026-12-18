# -*- coding: utf-8 -*-
"""v19'daki tekil `responsible_user_id` (m2o) alanını
`responsible_user_ids` (m2m) ilişki tablosuna taşır.

pre- aşamasında çalışır: alan tanımı henüz yüklenmediği için eski
kolon tabloda durur; ilişki tablosunu burada oluşturup veriyi kopyalarız.
Odoo alanı init ederken tablo zaten var olduğundan CREATE TABLE'ı atlar,
yabancı anahtarları post-init'te ekler. Eski kolon burada düşürülür
çünkü artık hiçbir alan tarafından kullanılmıyor.
"""

REL_TABLE = 'supplier_document_responsible_rel'


def migrate(cr, version):
    cr.execute("SELECT to_regclass('supplier_document')")
    if cr.fetchone()[0] is None:
        return
    cr.execute(
        "SELECT 1 FROM information_schema.columns"
        " WHERE table_name = 'supplier_document'"
        " AND column_name = 'responsible_user_id'")
    if not cr.fetchone():
        return

    # yetimi kullanıcı referanslarını temizle
    cr.execute(
        "UPDATE supplier_document SET responsible_user_id = NULL"
        " WHERE responsible_user_id IS NOT NULL"
        " AND NOT EXISTS ("
        "   SELECT 1 FROM res_users u"
        "   WHERE u.id = supplier_document.responsible_user_id)")

    cr.execute(
        'CREATE TABLE IF NOT EXISTS "%s" ('
        ' document_id INTEGER NOT NULL,'
        ' user_id INTEGER NOT NULL,'
        ' PRIMARY KEY (document_id, user_id))' % REL_TABLE)
    cr.execute(
        'CREATE INDEX IF NOT EXISTS "%s_user_id_idx"'
        ' ON "%s" (user_id, document_id)' % (REL_TABLE, REL_TABLE))
    cr.execute(
        'INSERT INTO "%s" (document_id, user_id)'
        ' SELECT id, responsible_user_id FROM supplier_document'
        ' WHERE responsible_user_id IS NOT NULL'
        ' ON CONFLICT DO NOTHING' % REL_TABLE)

    # ilişki tablosundaki olası yetim kayıtları temizle
    cr.execute(
        'DELETE FROM "%s" r WHERE NOT EXISTS ('
        ' SELECT 1 FROM res_users u WHERE u.id = r.user_id)' % REL_TABLE)
    cr.execute(
        'DELETE FROM "%s" r WHERE NOT EXISTS ('
        ' SELECT 1 FROM supplier_document d WHERE d.id = r.document_id)'
        % REL_TABLE)

    cr.execute(
        'ALTER TABLE supplier_document'
        ' DROP COLUMN responsible_user_id')
