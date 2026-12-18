# -*- coding: utf-8 -*-


def _null_orphan_refs(cr, table, column, ref_table):
    """Null a m2o column that would fail the re-added foreign key."""
    cr.execute(
        "SELECT 1 FROM information_schema.columns"
        " WHERE table_name = %s AND column_name = %s", (table, column))
    if not cr.fetchone():
        return
    cr.execute("SELECT to_regclass(%s)", (ref_table,))
    if cr.fetchone()[0] is None:
        cr.execute(
            'UPDATE "%s" SET "%s" = NULL WHERE "%s" IS NOT NULL'
            % (table, column, column))
    else:
        cr.execute(
            'UPDATE "%s" t SET "%s" = NULL WHERE "%s" IS NOT NULL'
            ' AND NOT EXISTS (SELECT 1 FROM "%s" r WHERE r.id = t."%s")'
            % (table, column, column, ref_table, column))


RESPONSIBLE_REL_TABLE = 'supplier_document_responsible_rel'


def _delete_orphan_rows(cr, table, column, ref_table):
    """Delete rows in a module-owned table that reference missing records."""
    cr.execute("SELECT to_regclass(%s)", (table,))
    if cr.fetchone()[0] is None:
        return
    cr.execute("SELECT to_regclass(%s)", (ref_table,))
    if cr.fetchone()[0] is None:
        return
    cr.execute(
        'DELETE FROM "%s" t WHERE "%s" IS NOT NULL'
        ' AND NOT EXISTS (SELECT 1 FROM "%s" r WHERE r.id = t."%s")'
        % (table, column, ref_table, column))


def _migrate_responsible_users(cr):
    """v19'daki tekil `responsible_user_id` (m2o) alanını
    `responsible_user_ids` (m2m) ilişki tablosuna taşır ve eski
    kolonu kaldırır. İlişki tablosu Odoo tarafından alan oluşturulurken
    zaten varsa yeniden yaratılmaz; yabancı anahtarlar init sonrası
    eklenir."""
    cr.execute("SELECT to_regclass(%s)", ('supplier_document',))
    if cr.fetchone()[0] is None:
        return
    cr.execute(
        "SELECT 1 FROM information_schema.columns"
        " WHERE table_name = 'supplier_document'"
        " AND column_name = 'responsible_user_id'")
    if not cr.fetchone():
        return
    _null_orphan_refs(
        cr, 'supplier_document', 'responsible_user_id', 'res_users')
    cr.execute(
        'CREATE TABLE IF NOT EXISTS "%s" ('
        ' document_id INTEGER NOT NULL,'
        ' user_id INTEGER NOT NULL,'
        ' PRIMARY KEY (document_id, user_id))' % RESPONSIBLE_REL_TABLE)
    cr.execute(
        'CREATE INDEX IF NOT EXISTS "%s_user_id_idx"'
        ' ON "%s" (user_id, document_id)'
        % (RESPONSIBLE_REL_TABLE, RESPONSIBLE_REL_TABLE))
    cr.execute(
        'INSERT INTO "%s" (document_id, user_id)'
        ' SELECT id, responsible_user_id FROM supplier_document'
        ' WHERE responsible_user_id IS NOT NULL'
        ' ON CONFLICT DO NOTHING' % RESPONSIBLE_REL_TABLE)
    _delete_orphan_rows(cr, RESPONSIBLE_REL_TABLE, 'user_id', 'res_users')
    _delete_orphan_rows(
        cr, RESPONSIBLE_REL_TABLE, 'document_id', 'supplier_document')
    cr.execute(
        'ALTER TABLE supplier_document'
        ' DROP COLUMN responsible_user_id')


def pre_init_hook(env):
    """Clean stale rows left behind while the module was absent.

    Restored staging databases may still carry the supplier_document table
    whose references point to records deleted meanwhile; the re-added
    foreign keys would fail on those orphan references.
    """
    cr = getattr(env, 'cr', env)
    _delete_orphan_rows(
        cr, 'supplier_document', 'partner_id', 'res_partner')
    _delete_orphan_rows(
        cr, 'supplier_document', 'document_type_id',
        'supplier_document_type')
    _migrate_responsible_users(cr)
